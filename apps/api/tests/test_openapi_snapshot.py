from src.openapi_snapshot import SNAPSHOT_PATH, render_openapi


def test_frontend_contract_is_current() -> None:
    assert SNAPSHOT_PATH.read_text(encoding="utf-8") == render_openapi(), (
        "The API changed. From apps/api, run `python -m src.openapi_snapshot`, "
        "then `pnpm test:ts` to see which frontend schemas need the same change."
    )
