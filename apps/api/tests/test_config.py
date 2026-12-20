from src.config import Settings, normalize_database_url, parse_cors_origins


def test_sqlite_fallback_when_database_url_missing() -> None:
    assert normalize_database_url(None) == "sqlite+aiosqlite:///./opencollege.db"
    assert normalize_database_url("") == "sqlite+aiosqlite:///./opencollege.db"
    assert normalize_database_url("   ") == "sqlite+aiosqlite:///./opencollege.db"


def test_neon_postgres_url_uses_asyncpg_and_ssl() -> None:
    url = normalize_database_url(
        "postgresql://opencollege:secret@ep-demo.us-east-2.aws.neon.tech/neondb?sslmode=require&channel_binding=require"
    )
    assert url.startswith("postgresql+asyncpg://")
    assert "ssl=require" in url
    assert "sslmode=" not in url
    assert "channel_binding=" not in url


def test_postgres_scheme_alias_is_accepted() -> None:
    url = normalize_database_url("postgres://opencollege:secret@localhost:5432/opencollege")
    assert url.startswith("postgresql+asyncpg://")


def test_render_postgres_url_uses_asyncpg() -> None:
    url = normalize_database_url(
        "postgres://opencollege:secret@dpg-example-a/opencollege"
    )
    assert url == "postgresql+asyncpg://opencollege:secret@dpg-example-a/opencollege"


def test_cors_origins_split_on_commas() -> None:
    origins = parse_cors_origins(
        "http://localhost:3000, https://your-app.vercel.app/,https://your-app.vercel.app"
    )
    assert origins == ["http://localhost:3000", "https://your-app.vercel.app"]


def test_settings_read_cors_origins_and_empty_database_url(monkeypatch) -> None:
    monkeypatch.setenv("CORS_ORIGINS", "http://localhost:3000,https://opencollege.vercel.app")
    monkeypatch.setenv("DATABASE_URL", "")
    loaded = Settings()
    assert loaded.cors_origins == ["http://localhost:3000", "https://opencollege.vercel.app"]
    assert loaded.sqlalchemy_database_url.startswith("sqlite")


def test_settings_read_jwt_configuration(monkeypatch) -> None:
    monkeypatch.setenv("JWT_SECRET", "unit-test-secret")
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "15")
    monkeypatch.setenv("JWT_REFRESH_TOKEN_EXPIRE_DAYS", "7")
    loaded = Settings()
    assert loaded.jwt_secret == "unit-test-secret"
    assert loaded.jwt_access_token_expire_minutes == 15
    assert loaded.jwt_refresh_token_expire_days == 7
