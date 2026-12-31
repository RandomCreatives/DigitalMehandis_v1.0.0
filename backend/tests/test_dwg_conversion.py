"""DWG→DXF conversion: converter service, upload wiring, real-libredwg check.

Users upload CAD drawings as DWG. The quantity pipeline is DXF-only, so
DWG uploads must be converted to DXF server-side (GNU libredwg) and then
run through the exact same extraction → classification → metadata-aware
takeoff path as DXF files.

These tests cover:
- ``DwgConverterService`` success / failure / timeout / missing-binary
  behaviour (against a fake ``dwg2dxf`` script that mimics libredwg).
- The upload wiring: ``process_drawing_task(is_dwg=True)`` converts and
  produces quantity suggestions carrying the Dev Concepts metadata.
- Conversion reuse: a previous DXF is reused, the converter is not
  re-invoked.
- A real end-to-end test with actual libredwg binaries (skipped unless
  ``DWG2DXF_BIN``/``DXF2DWG_BIN`` are available on PATH).
"""
import contextlib
import os
import shutil
import uuid
from pathlib import Path

import ezdxf
import pytest
from sqlalchemy import select

import app.modules.drawings as drawings_module
from app.db.models import Drawing
from app.db.models_phase3 import QuantitySuggestion, DXFLayer
from app.modules.drawings import process_drawing_task
from app.services.dwg_converter_service import DwgConverterService, DwgConversionError
from app.services.extraction_service import ExtractionService

FAKE_DWG2DXF = """#!/bin/sh
# Minimal dwg2dxf stand-in: parses `dwg2dxf -y -o OUT IN`, mimics libredwg.
IN=""
OUT=""
while [ $# -gt 0 ]; do
  case "$1" in
    -y) shift ;;
    -o) OUT="$2"; shift 2 ;;
    *) IN="$1"; shift ;;
  esac
done
if grep -qa "R2021" "$IN"; then
  echo "dwg2dxf: cannot read file: DWG R2021 is not supported" >&2
  exit 1
fi
if [ -n "$OUT" ]; then
  cp "$IN" "$OUT"
else
  cp "$IN" "${IN%.dwg}.dxf"
fi
exit 0
"""

FAILING_DWG2DXF = """#!/bin/sh
echo "dwg2dxf: cannot open file" >&2
exit 1
"""

SLOW_DWG2DXF = """#!/bin/sh
sleep 5
exit 0
"""


def _write_fake(dirpath: Path, body: str, name: str = "dwg2dxf") -> str:
    p = dirpath / name
    p.write_text(body)
    p.chmod(0o755)
    return str(p)


def _make_dxf(path, *, layer="A-WALL", length=10000.0):
    """A minimal DXF with one LINE on a wall layer (length in CAD units)."""
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    msp.add_line(start=(0, 0), end=(length, 0), dxfattribs={"layer": layer})
    doc.saveas(str(path))


def _metadata(*, clear_height=3.2, level="Ground Floor", zone="Block A", units="mm"):
    return {
        "discipline": "architectural",
        "sheet_subtype": "floor_plan",
        "level": {"name": level, "zone": zone, "clear_height_m": clear_height},
        "geometry_rules": {"units": units, "scale_ratio": 100},
        "defaults": {"standard": "MOWUD_ETH", "revision": "R01"},
        "layer_map": {"walls": ["A-WALL"]},
    }


# ── Converter service unit tests (fake binary) ──────────────────────────

@pytest.mark.asyncio
async def test_convert_success(tmp_path, monkeypatch):
    binary = _write_fake(tmp_path, FAKE_DWG2DXF)
    monkeypatch.setenv("DWG2DXF_BIN", binary)
    source = tmp_path / "plan.dwg"
    source.write_bytes(b"fake dwg bytes")

    result = DwgConverterService.convert(str(source))

    assert result.dxf_path == str(tmp_path / "plan.dxf")
    assert Path(result.dxf_path).exists()
    assert Path(result.dxf_path).read_bytes() == b"fake dwg bytes"


@pytest.mark.asyncio
async def test_convert_failure_raises_actionable_error(tmp_path, monkeypatch):
    binary = _write_fake(tmp_path, FAILING_DWG2DXF)
    monkeypatch.setenv("DWG2DXF_BIN", binary)
    source = tmp_path / "plan.dwg"
    source.write_bytes(b"whatever")

    with pytest.raises(DwgConversionError) as exc:
        DwgConverterService.convert(str(source))

    msg = exc.value.message
    assert "conversion failed" in msg.lower()
    # The actionable version hint must be present for R2021-class failures.
    assert "R2018" in msg


@pytest.mark.asyncio
async def test_convert_r2021_file_mentions_version_hint(tmp_path, monkeypatch):
    binary = _write_fake(tmp_path, FAKE_DWG2DXF)
    monkeypatch.setenv("DWG2DXF_BIN", binary)
    source = tmp_path / "plan.dwg"
    source.write_bytes(b"a DWG saved with AutoCAD 2024 R2021")

    with pytest.raises(DwgConversionError) as exc:
        DwgConverterService.convert(str(source))
    assert "R2021" in exc.value.message


@pytest.mark.asyncio
async def test_convert_timeout(tmp_path, monkeypatch):
    binary = _write_fake(tmp_path, SLOW_DWG2DXF)
    monkeypatch.setenv("DWG2DXF_BIN", binary)
    monkeypatch.setenv("DWG2DXF_TIMEOUT_SECONDS", "1")
    source = tmp_path / "plan.dwg"
    source.write_bytes(b"x")

    with pytest.raises(DwgConversionError) as exc:
        DwgConverterService.convert(str(source))
    assert "timed out" in exc.value.message.lower()


@pytest.mark.asyncio
async def test_convert_missing_binary(tmp_path, monkeypatch):
    monkeypatch.setenv("DWG2DXF_BIN", str(tmp_path / "does-not-exist"))
    source = tmp_path / "plan.dwg"
    source.write_bytes(b"x")

    with pytest.raises(DwgConversionError) as exc:
        DwgConverterService.convert(str(source))
    assert "libredwg" in exc.value.message.lower()


def test_binary_path_env_var_takes_precedence(tmp_path, monkeypatch):
    """DWG2DXF_BIN always wins, even when a bundled binary exists."""
    fake = _write_fake(tmp_path, FAKE_DWG2DXF)
    monkeypatch.setenv("DWG2DXF_BIN", fake)
    assert DwgConverterService.binary_path() == fake


def test_binary_path_prefers_bundled_binary(monkeypatch):
    """Without DWG2DXF_BIN, the deployment-bundled binary is resolved.

    This is what makes DWG conversion work on serverless hosts (Vercel),
    where system packages installed at build time do not persist to the
    runtime and ``dwg2dxf`` is not on PATH.
    """
    monkeypatch.delenv("DWG2DXF_BIN", raising=False)
    bundled = Path(__file__).resolve().parents[1] / "bin" / "dwg2dxf"
    if not bundled.is_file():
        pytest.skip("bundled dwg2dxf binary not present in this checkout")
    assert DwgConverterService.binary_path() == str(bundled)
    assert DwgConverterService.is_available()


# ── Upload wiring: process_drawing_task(is_dwg=True) ─────────────────────

@pytest.mark.asyncio
async def test_dwg_upload_converts_and_generates_quantities(db_session, tmp_path, monkeypatch):
    pid = uuid.uuid4()
    drawing_id = uuid.uuid4()
    binary = _write_fake(tmp_path, FAKE_DWG2DXF)
    monkeypatch.setenv("DWG2DXF_BIN", binary)

    # A "DWG" that is actually a valid DXF — the fake converter copies it
    # to .dxf, and the real DXF pipeline parses it.
    dwg_path = tmp_path / "plan.dwg"
    _make_dxf(dwg_path, layer="A-WALL", length=10000.0)

    drawing = Drawing(
        id=drawing_id, project_id=pid,
        filename="plan.dwg", file_path=str(dwg_path),
        category="ARCHITECTURAL", upload_metadata=_metadata(clear_height=3.2),
    )
    db_session.add(drawing)
    await db_session.commit()

    @contextlib.asynccontextmanager
    async def fake_session_local():
        yield db_session

    monkeypatch.setattr(drawings_module, "get_session_local", lambda: fake_session_local)

    # The automatic upload pipeline — this is what runs after a real DWG upload.
    await process_drawing_task(pid, drawing_id, str(dwg_path), "ARCHITECTURAL", is_dxf=False, is_dwg=True)

    await db_session.refresh(drawing)
    assert drawing.conversion_status == "converted"
    assert drawing.converted_dxf_path and Path(drawing.converted_dxf_path).exists()

    # The DXF pipeline ran: layers persisted and a metadata-aware suggestion generated.
    layers = (await db_session.execute(select(DXFLayer).where(DXFLayer.drawing_id == drawing_id))).scalars().all()
    assert any(l.layer_name == "A-WALL" for l in layers)

    suggestions = (await db_session.execute(
        select(QuantitySuggestion).where(QuantitySuggestion.drawing_id == drawing_id)
    )).scalars().all()
    assert len(suggestions) == 1
    sq = suggestions[0]
    assert sq.task_key == "MASONRY"
    assert sq.boq_location == "Ground Floor / Block A"
    # 10000 CAD mm → 10 m of wall × 3.2 m clear height = 32 m²
    assert sq.final_value == pytest.approx(32.0)


@pytest.mark.asyncio
async def test_dwg_upload_conversion_failure_is_recorded(db_session, tmp_path, monkeypatch):
    pid = uuid.uuid4()
    drawing_id = uuid.uuid4()
    binary = _write_fake(tmp_path, FAILING_DWG2DXF)
    monkeypatch.setenv("DWG2DXF_BIN", binary)

    dwg_path = tmp_path / "plan.dwg"
    dwg_path.write_bytes(b"R2021 file")

    drawing = Drawing(id=drawing_id, project_id=pid, filename="plan.dwg", file_path=str(dwg_path))
    db_session.add(drawing)
    await db_session.commit()

    @contextlib.asynccontextmanager
    async def fake_session_local():
        yield db_session

    monkeypatch.setattr(drawings_module, "get_session_local", lambda: fake_session_local)

    await process_drawing_task(pid, drawing_id, str(dwg_path), "ARCHITECTURAL", is_dxf=False, is_dwg=True)

    await db_session.refresh(drawing)
    assert drawing.conversion_status == "failed"
    assert drawing.conversion_error
    # No extraction ran, so no suggestions.
    suggestions = (await db_session.execute(
        select(QuantitySuggestion).where(QuantitySuggestion.drawing_id == drawing_id)
    )).scalars().all()
    assert suggestions == []


@pytest.mark.asyncio
async def test_dwg_conversion_reused_on_reprocess(db_session, tmp_path, monkeypatch):
    pid = uuid.uuid4()
    drawing_id = uuid.uuid4()
    # Converter is broken — if it were invoked, the run would fail.
    binary = _write_fake(tmp_path, FAILING_DWG2DXF)
    monkeypatch.setenv("DWG2DXF_BIN", binary)

    dwg_path = tmp_path / "plan.dwg"
    dxf_path = tmp_path / "plan.dxf"
    _make_dxf(dxf_path, layer="A-WALL", length=10000.0)
    dwg_path.write_bytes(b"R2021 unreadable dwg")

    drawing = Drawing(
        id=drawing_id, project_id=pid, filename="plan.dwg", file_path=str(dwg_path),
        converted_dxf_path=str(dxf_path),
    )
    db_session.add(drawing)
    await db_session.commit()

    @contextlib.asynccontextmanager
    async def fake_session_local():
        yield db_session

    monkeypatch.setattr(drawings_module, "get_session_local", lambda: fake_session_local)

    await process_drawing_task(pid, drawing_id, str(dwg_path), "ARCHITECTURAL", is_dxf=False, is_dwg=True)

    # Reused the stored DXF; the broken converter was never called.
    await db_session.refresh(drawing)
    assert drawing.conversion_status == "converted"
    suggestions = (await db_session.execute(
        select(QuantitySuggestion).where(QuantitySuggestion.drawing_id == drawing_id)
    )).scalars().all()
    assert len(suggestions) == 1


# ── Real libredwg end-to-end (skipped without the binaries) ──────────────

_DWG2DXF_BIN = os.getenv("DWG2DXF_BIN", "dwg2dxf")
_DXF2DWG_BIN = os.getenv("DXF2DWG_BIN", "dxf2dwg")
_real_libredwg = shutil.which(_DWG2DXF_BIN) and shutil.which(_DXF2DWG_BIN)


@pytest.mark.skipif(not _real_libredwg, reason="real libredwg binaries not available")
@pytest.mark.asyncio
async def test_real_libredwg_dwg_roundtrip_then_extraction(db_session, tmp_path):
    """Real libredwg: DXF → (dxf2dwg) DWG → (dwg2dxf) DXF → extraction."""
    pid = uuid.uuid4()
    drawing_id = uuid.uuid4()

    src_dxf = tmp_path / "src.dxf"
    _make_dxf(src_dxf, layer="A-WALL", length=10000.0)

    # Produce a genuine DWG file with libredwg's writer.
    dwg_path = tmp_path / "src.dwg"
    import subprocess
    subprocess.run(
        [_DXF2DWG_BIN, "-y", "-o", str(dwg_path), str(src_dxf)],
        check=True, capture_output=True, text=True,
    )
    assert dwg_path.exists() and dwg_path.stat().st_size > 0

    # Convert it back to DXF with the real converter.
    result = DwgConverterService.convert(str(dwg_path), output_path=str(tmp_path / "roundtrip.dxf"))
    assert Path(result.dxf_path).exists()

    # The round-tripped DXF must still carry the wall line.
    doc = ezdxf.readfile(result.dxf_path)
    lines = [e for e in doc.modelspace() if e.dxftype() == "LINE"]
    assert len(lines) == 1
    assert pytest.approx(lines[0].dxf.start[0], abs=1.0) == 0.0
    assert pytest.approx(lines[0].dxf.end[0], abs=1000.0) == 10000.0

    # Full pipeline on the converted DXF.
    drawing = Drawing(
        id=drawing_id, project_id=pid, filename="src.dwg", file_path=str(dwg_path),
        category="ARCHITECTURAL", upload_metadata=_metadata(clear_height=3.2),
    )
    db_session.add(drawing)
    await db_session.commit()

    await ExtractionService.extract_from_drawing(
        project_id=pid, drawing_id=drawing_id,
        file_path=result.dxf_path, discipline="ARCHITECTURAL",
        is_dxf=True, db=db_session,
    )

    suggestions = (await db_session.execute(
        select(QuantitySuggestion).where(QuantitySuggestion.drawing_id == drawing_id)
    )).scalars().all()
    assert len(suggestions) == 1
    assert suggestions[0].task_key == "MASONRY"
    assert suggestions[0].final_value == pytest.approx(32.0)
