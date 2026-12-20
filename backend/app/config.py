"""Environment-driven configuration. No secrets are hard-coded for
production: SECRET_KEY / ADMIN_* / LLM_* must come from the environment
(see .env.example). The fallbacks below exist only so a fresh local
checkout boots; they are flagged in /health as ``dev_defaults``."""
from __future__ import annotations

import os
from dataclasses import dataclass


def _database_url() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        # SQLite fallback: LOCAL DEVELOPMENT AND TESTS ONLY.
        # Production must set DATABASE_URL to PostgreSQL, e.g.
        # postgresql+psycopg://user:pass@db:5432/judge
        return "sqlite:///./dev.db"
    if url.startswith("postgres://"):
        url = "postgresql+psycopg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+psycopg://" + url[len("postgresql://"):]
    return url


@dataclass(frozen=True)
class Settings:
    database_url: str
    secret_key: str
    secret_is_default: bool
    token_ttl_hours: int
    seed_demo: bool
    admin_email: str
    admin_password: str
    admin_name: str
    llm_api_url: str
    llm_api_key: str
    llm_model: str
    cors_origins: tuple[str, ...]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


def load_settings() -> Settings:
    secret = os.environ.get("SECRET_KEY", "").strip()
    origins = os.environ.get(
        "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    return Settings(
        database_url=_database_url(),
        secret_key=secret or "dev-only-insecure-secret-change-me",
        secret_is_default=not secret,
        token_ttl_hours=int(os.environ.get("TOKEN_TTL_HOURS", "12")),
        seed_demo=os.environ.get("SEED_DEMO", "").lower() in ("1", "true", "yes"),
        admin_email=os.environ.get("ADMIN_EMAIL", "admin@example.com"),
        admin_password=os.environ.get("ADMIN_PASSWORD", "change-me-admin"),
        admin_name=os.environ.get("ADMIN_NAME", "Platform Admin"),
        llm_api_url=os.environ.get("LLM_API_URL", "").strip(),
        # AI_API_KEY accepted as an alias (name used by the v1 judge).
        llm_api_key=(os.environ.get("LLM_API_KEY", "")
                     or os.environ.get("AI_API_KEY", "")).strip(),
        llm_model=os.environ.get("LLM_MODEL", "gpt-4o-mini"),
        cors_origins=tuple(o.strip() for o in origins.split(",") if o.strip()),
    )
