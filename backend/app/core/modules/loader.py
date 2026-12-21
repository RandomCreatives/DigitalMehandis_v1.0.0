import importlib
import pkgutil
from fastapi import FastAPI, APIRouter
from loguru import logger


def load_modules(app: FastAPI, modules_package: str, prefix: str = "/api/v1"):
    """
    Discover and register top-level feature modules.

    Nested routers must be included by their parent module. Loading them again
    here would register duplicate routes. Module import failures are collected
    and raised after discovery so a partially initialized API cannot appear
    healthy while feature routes are missing.
    """
    package = importlib.import_module(modules_package)
    failures: list[tuple[str, Exception]] = []

    for _, module_name, _ in pkgutil.iter_modules(
        package.__path__, package.__name__ + "."
    ):
        try:
            mod = importlib.import_module(module_name)
            router = getattr(mod, "router", None)

            if isinstance(router, APIRouter):
                app.include_router(router, prefix=prefix)
                logger.info(f"Successfully loaded module: {module_name}")
        except Exception as exc:
            logger.exception(f"Failed to load module {module_name}")
            failures.append((module_name, exc))

    if failures:
        module_names = ", ".join(name for name, _ in failures)
        raise RuntimeError(
            f"Failed to load required API module(s): {module_names}"
        ) from failures[0][1]
