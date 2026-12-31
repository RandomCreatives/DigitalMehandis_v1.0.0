"""Server-side DWG → DXF conversion using GNU libredwg's ``dwg2dxf``.

Users in Addis Ababa send CAD drawings as DWG files (not DXF). The
quantity-extraction pipeline is DXF-only, so before a DWG can go through
the same extraction → classification → metadata-aware takeoff path that
DXF uploads use, the DWG must be converted to DXF.

GNU libredwg (https://www.gnu.org/software/libredwg/) is the canonical
open-source DWG↔DXF library. Its ``dwg2dxf`` CLI reads DWG R1.2–R2018
(~99% of files in circulation). Files saved with AutoCAD 2021+ (DWG
R2021) are *not* supported by libredwg; converting those requires
downgrading the file first (e.g. ODA File Converter or "save a copy as
R2018" in AutoCAD). That failure mode is surfaced explicitly on the
drawing row (``conversion_status`` / ``conversion_error``) so it never
looks like a silent success.

Operational notes:
- The converter binary is located, in order: the ``DWG2DXF_BIN`` env var,
  then a binary bundled with the deployment at ``backend/bin/dwg2dxf``
  (shipped so DWG conversion also works on serverless hosts such as
  Vercel, where system packages installed at build time do not persist
  to the runtime), then ``dwg2dxf`` resolved on PATH.
- Conversion runs as a short-lived subprocess with a hard timeout
  (``DWG2DXF_TIMEOUT_SECONDS``, default 180) so a stuck/corrupt file can
  never hang the background upload task.
- The produced DXF is written next to the source file (or to an explicit
  ``output_path``) and its path is persisted on the Drawing row so manual
  ``/process`` re-runs reuse it instead of converting again.
"""
from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


class DwgConversionError(Exception):
    """Raised when a DWG cannot be converted to DXF.

    ``message`` is always human-actionable: it names the likely cause and
    the remedy (DWG version, missing converter, timeout, unreadable file).
    """

    def __init__(self, message: str, *, stderr: str | None = None,
                 returncode: int | None = None):
        super().__init__(message)
        self.message = message
        self.stderr = stderr
        self.returncode = returncode


@dataclass
class DwgConversionResult:
    source_path: str
    dxf_path: str


class DwgConverterService:
    """Thin, testable wrapper around the ``dwg2dxf`` binary."""

    @staticmethod
    def binary_path() -> str:
        """Resolve the ``dwg2dxf`` executable.

        Order: ``DWG2DXF_BIN`` env var → bundled binary
        (``backend/bin/dwg2dxf``, shipped with the deployment so DWG
        conversion works on serverless hosts where system packages do
        not persist) → ``dwg2dxf`` resolved on PATH.
        """
        env_path = os.getenv("DWG2DXF_BIN")
        if env_path:
            return env_path
        bundled = Path(__file__).resolve().parents[2] / "bin" / "dwg2dxf"
        if bundled.is_file() and os.access(bundled, os.X_OK):
            return str(bundled)
        return "dwg2dxf"

    @staticmethod
    def is_available() -> bool:
        binary = DwgConverterService.binary_path()
        if os.path.isabs(binary):
            return os.path.isfile(binary) and os.access(binary, os.X_OK)
        return shutil.which(binary) is not None

    @staticmethod
    def timeout_seconds() -> float:
        try:
            return float(os.getenv("DWG2DXF_TIMEOUT_SECONDS", "180"))
        except (TypeError, ValueError):
            return 180.0

    @staticmethod
    def default_output_path(source_path: str) -> str:
        return str(Path(source_path).with_suffix(".dxf"))

    @staticmethod
    def convert(source_path: str, output_path: str | None = None) -> DwgConversionResult:
        """Convert one DWG file to DXF.

        Returns a ``DwgConversionResult`` on success; raises
        ``DwgConversionError`` with an actionable message on any failure.
        """
        source = Path(source_path)
        if not source.exists():
            raise DwgConversionError(
                f"DWG file is not available on disk: {source.name}. "
                "The upload may be on an ephemeral filesystem; re-upload the file."
            )

        out = Path(output_path) if output_path else source.with_suffix(".dxf")
        if out.exists():
            out.unlink()  # dwg2dxf won't overwrite without -y; start clean

        binary = DwgConverterService.binary_path()
        cmd = [binary, "-y", "-o", str(out), str(source)]

        try:
            proc = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                # libredwg can emit non-UTF8 bytes on stderr (binary
                # payloads, locale-specific output); never crash on them.
                errors="replace",
                timeout=DwgConverterService.timeout_seconds(),
            )
        except FileNotFoundError:
            raise DwgConversionError(
                f"DWG→DXF converter not found: '{binary}'. Install GNU libredwg "
                "on the server (Debian/Ubuntu: apt-get install libredwg-tools) or "
                "point DWG2DXF_BIN at the dwg2dxf executable."
            ) from None
        except subprocess.TimeoutExpired:
            raise DwgConversionError(
                f"DWG→DXF conversion timed out after {DwgConverterService.timeout_seconds():.0f}s "
                f"for {source.name}. The file may be very large or corrupt; try again or "
                "increase DWG2DXF_TIMEOUT_SECONDS."
            ) from None

        if proc.returncode != 0 or not out.exists() or out.stat().st_size == 0:
            stderr_tail = (proc.stderr or "").strip().splitlines()[-4:]
            raise DwgConversionError(
                DwgConverterService._failure_message(source.name, proc.returncode, stderr_tail),
                stderr=proc.stderr,
                returncode=proc.returncode,
            )

        return DwgConversionResult(source_path=str(source), dxf_path=str(out))

    @staticmethod
    def _failure_message(name: str, returncode: int | None, stderr_tail: list[str]) -> str:
        libredwg_said = " | ".join(stderr_tail) if stderr_tail else "no output"
        return (
            f"DWG→DXF conversion failed for '{name}' (dwg2dxf exit code {returncode}). "
            "GNU libredwg reads DWG R1.2–R2018; files saved with AutoCAD 2021+ (DWG R2021) "
            "are not supported — save/convert a copy to R2018 first (e.g. ODA File Converter "
            "or 'Save a Copy As → R2018' in AutoCAD). libredwg said: "
            f"{libredwg_said}"
        )
