from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    DATABASE_URL: str
    SECRET_KEY: str
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    FRONTEND_URL: str = "http://localhost:3000"
    UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 100

    model_config = {"env_file": ".env", "extra": "ignore"}

    def allowed_cors_origins(self) -> list[str]:
        """Return a de-duplicated, slash-normalised CORS origin list.

        ``FRONTEND_URL`` may contain one origin or a comma-separated list.
        The production frontend and local development origins are always
        included so a missing/placeholder env value cannot silently break
        browser sign-in after deployment.
        """
        origins: list[str] = []
        candidates = [
            self.FRONTEND_URL or "",
            "https://digitalmehandis.vercel.app",
            "http://localhost:3000",
            "http://127.0.0.1:3000",
        ]
        for raw_origin in ",".join(candidates).split(","):
            origin = raw_origin.strip().rstrip("/")
            if origin and origin != "*" and origin not in origins:
                origins.append(origin)
        return origins

    def cors_origin_regex(self) -> str:
        """Regex for this project's own Vercel domains.

        Covers the production domain plus team/git/deployment aliases such
        as ``digitalmehandis-emerkato.vercel.app`` and
        ``digitalmehandis-git-main-emerkato.vercel.app``, without opening
        CORS to unrelated Vercel deployments.
        """
        return r"^https://digitalmehandis(-[-\w]+)?\.vercel\.app$"


@lru_cache
def get_settings() -> Settings:
    return Settings()
