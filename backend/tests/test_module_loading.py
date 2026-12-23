"""Regression tests for module discovery and API router ownership."""

from collections import Counter
from uuid import uuid4

from fastapi import FastAPI
from fastapi.routing import APIRoute

from app.core.modules.loader import load_modules
from app.main import app


def _api_routes() -> list[APIRoute]:
    return [route for route in app.routes if isinstance(route, APIRoute)]


def _get_route(path: str, method: str) -> APIRoute:
    matches = [
        route
        for route in _api_routes()
        if route.path == path and method in route.methods
    ]
    assert len(matches) == 1, (path, method, len(matches))
    return matches[0]


def test_registered_api_routes_are_unique():
    route_keys = [
        (route.path, method)
        for route in _api_routes()
        for method in route.methods
    ]
    duplicates = [
        key for key, count in Counter(route_keys).items() if count > 1
    ]
    assert duplicates == []


def test_consolidated_routes_have_one_owner():
    for method, path in (
        ("GET", "/api/v1/projects/{project_id}/rates"),
        ("POST", "/api/v1/projects/{project_id}/rates"),
        ("DELETE", "/api/v1/projects/{project_id}/rates/{rate_id}"),
    ):
        assert _get_route(path, method).endpoint.__module__ == "app.modules.rates"

    sync_route = _get_route(
        "/api/v1/projects/{project_id}/bbs/sync-to-boq", "POST"
    )
    assert sync_route.endpoint.__module__ == "app.modules.bbs"

    upload_route = _get_route(
        "/api/v1/projects/{project_id}/drawings/upload", "POST"
    )
    assert upload_route.endpoint.__module__ == "app.modules.drawings"


def test_loader_does_not_register_nested_routers_twice(tmp_path, monkeypatch):
    package_name = f"loader_nested_{uuid4().hex}"
    package = tmp_path / package_name
    nested = package / "nested"
    nested.mkdir(parents=True)
    (package / "__init__.py").write_text("")
    (nested / "__init__.py").write_text("")
    (package / "top.py").write_text(
        "from fastapi import APIRouter\n"
        "router = APIRouter()\n"
        "@router.get('/top')\n"
        "def top():\n"
        "    return {'ok': True}\n"
    )
    (nested / "child.py").write_text(
        "from fastapi import APIRouter\n"
        "router = APIRouter()\n"
        "@router.get('/child')\n"
        "def child():\n"
        "    return {'ok': True}\n"
    )
    monkeypatch.syspath_prepend(str(tmp_path))

    test_app = FastAPI()
    load_modules(test_app, package_name, prefix="/api")

    paths = [
        route.path
        for route in test_app.routes
        if isinstance(route, APIRoute)
    ]
    assert paths == ["/api/top"]


def test_loader_records_module_import_failures_without_raising(tmp_path, monkeypatch):
    """A broken optional module must not abort app startup.

    In the serverless deployment one feature module failing to import
    (e.g. a pruned dependency) previously crashed every invocation,
    including /health and sign-in. The loader now records the failure
    on app.state.failed_modules and keeps serving the healthy modules.
    """
    package_name = f"loader_broken_{uuid4().hex}"
    package = tmp_path / package_name
    package.mkdir()
    (package / "__init__.py").write_text("")
    (package / "broken.py").write_text(
        "raise ImportError('intentional loader test failure')\n"
    )
    monkeypatch.syspath_prepend(str(tmp_path))

    test_app = FastAPI()
    failed = load_modules(test_app, package_name)

    assert failed == [f"{package_name}.broken"]
    assert test_app.state.failed_modules == failed
    assert test_app.state.failed_module_errors == {
        f"{package_name}.broken": "ImportError"
    }


def test_error_detail_names_missing_module_without_leaking_message():
    from app.core.modules.loader import _error_detail

    try:
        try:
            raise ModuleNotFoundError("No module named 'asyncpg'", name="asyncpg")
        except ModuleNotFoundError as err:
            raise RuntimeError(
                "Can't load plugin: sqlalchemy.dialects:postgresql+asyncpg"
            ) from err
    except RuntimeError as exc:
        detail = _error_detail(exc)

    assert detail == "RuntimeError caused by ModuleNotFoundError(missing:asyncpg)"
    # Exception messages (which may embed connection details) never leak.
    assert "sqlalchemy.dialects" not in detail


def test_error_detail_names_top_level_missing_module():
    from app.core.modules.loader import _error_detail

    exc = ModuleNotFoundError("No module named 'greenlet'", name="greenlet")
    assert _error_detail(exc) == "ModuleNotFoundError(missing:greenlet)"


def test_error_detail_includes_ssl_verify_message():
    import ssl

    from app.core.modules.loader import _error_detail

    exc = ssl.SSLCertVerificationError(1, "unable to get local issuer certificate")
    detail = _error_detail(exc)
    assert detail.startswith("SSLCertVerificationError verify=")
    assert "unable to get local issuer certificate" in detail


def test_error_detail_includes_sqlstate_and_server_message():
    from app.core.modules.loader import _error_detail

    class _FakeDbError(Exception):
        sqlstate = "XX000"
        message = "Tenant abc not found"

    detail = _error_detail(_FakeDbError("boom"))
    assert "sqlstate=XX000" in detail
    assert "Tenant abc not found" in detail


def test_error_detail_includes_oserror_errno_and_message():
    from app.core.modules.loader import _error_detail

    detail = _error_detail(OSError(101, "Network is unreachable"))
    assert detail == "OSError errno=101 strerror='Network is unreachable'"
