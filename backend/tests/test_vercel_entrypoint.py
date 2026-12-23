"""The Vercel serverless entrypoint (backend/api/index.py) must expose the
same FastAPI app and serve /health, exactly like a directly-run uvicorn.
"""
import importlib.util
import json
from pathlib import Path


def _load_entrypoint():
    backend_dir = Path(__file__).resolve().parents[1]
    entry = backend_dir / "api" / "index.py"
    spec = importlib.util.spec_from_file_location("vercel_entrypoint", entry)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_vercel_entrypoint_serves_health():
    from fastapi.testclient import TestClient

    module = _load_entrypoint()
    client = TestClient(module.app, raise_server_exceptions=False)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["status"] == "ok"


def test_health_reports_no_failed_modules():
    from fastapi.testclient import TestClient

    module = _load_entrypoint()
    client = TestClient(module.app, raise_server_exceptions=False)
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json()["failed_modules"] == []
    database = resp.json()["database"]
    assert database["engine_ok"] is True
    assert database["connect_ok"] is True
    assert database["url"]["normalized_scheme"] == "sqlite+aiosqlite"
    assert database["ssl"]["arg_type"] == "NoneType"


def test_database_url_shape_reports_scheme_without_credentials(monkeypatch):
    import app.main as main_module

    monkeypatch.setattr(
        main_module,
        "get_settings",
        lambda: type(
            "S",
            (),
            {"DATABASE_URL": "https://gjjlqilmsuzmuwdwdjcn.supabase.co"},
        )(),
    )
    shape = main_module._database_url_shape()
    assert shape["scheme"] == "https"
    assert shape["normalized_scheme"] == "https"
    assert shape["host_class"] == "supabase-direct"
    assert shape["has_credentials"] is False
    assert shape["user_format"] is None


def test_runtime_requirements_exclude_dev_and_heavy_deps():
    """requirements.txt is bundled into the Vercel function (250 MB limit).

    Regression guard: dev/test/migration-only packages must stay in
    requirements-dev.txt, or the deployed bundle again exceeds the
    serverless size limit and every invocation fails.
    """
    backend_dir = Path(__file__).resolve().parents[1]
    lines = [
        line.strip().lower()
        for line in (backend_dir / "requirements.txt").read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    for banned in ("pytest", "shapely", "psycopg2", "alembic", "aiosqlite", "httpx", "uvicorn[standard]", "pdfplumber", "reportlab"):
        assert not any(line.startswith(banned) for line in lines), banned
    dev_text = (backend_dir / "requirements-dev.txt").read_text(encoding="utf-8")
    assert "-r requirements.txt" in dev_text


def test_vercel_config_uses_managed_python_runtime():
    backend_dir = Path(__file__).resolve().parents[1]
    config = json.loads((backend_dir / "vercel.json").read_text(encoding="utf-8"))

    function_config = config["functions"]["api/index.py"]
    # Do not pin an obsolete explicit Python runtime: Vercel rejects
    # unsupported runtime identifiers before the application can start.
    assert "runtime" not in function_config
    assert (backend_dir / ".python-version").read_text(encoding="utf-8").strip() == "3.12"
    assert function_config["maxDuration"] == 60
    assert config["rewrites"] == [
        {"source": "/(.*)", "destination": "/api/index.py"}
    ]
