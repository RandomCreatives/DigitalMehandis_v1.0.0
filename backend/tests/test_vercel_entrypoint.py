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
