# Contributing to OpenCollege

Thanks for helping keep school facts accurate. Canonical data lives in cycle-versioned YAML overrides under `data/overrides/`. The ingestion pipeline turns those files, plus official connectors, into Bronze snapshots, Silver claims, and a Gold release.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r apps/api/requirements.txt -r services/kb-pipeline/requirements.txt
pnpm install
```

## How to add a new university or cycle override

1. Copy `data/overrides/universities/stanford/` to `data/overrides/universities/<slug>/`.
2. Edit `profile.yaml` with `ipeds_unitid`, bilingual `name`, `city`, `state`, `system`, and official URLs.
3. Add or update `admissions/2026-27.yaml` (or a new `YYYY-YY.yaml`) with deadlines, tuition, and `# source:` comments plus structured `sources`.
4. Update `transfer/articulation.yaml` if the campus has TAG or transfer rules.
5. Bind connectors in `sources.yaml` and write bilingual `notes.en.md` / `notes.zh-Hans.md`.
6. If the school should appear in Explore, Transfer, or My Plan, add the slug to `data/shared/order.json`.
7. Run validation and tests:

```bash
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline validate
.venv/bin/python -m pytest apps/api/tests -q
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m pytest services/kb-pipeline/tests -q
```

## How to add or fix a CA CC articulation

1. Open `data/overrides/community-colleges/<slug>/transfer/articulation.yaml`.
2. Give every course a citation with an `agreementStatus`:
   - `linked`: a person opened the agreement on assist.org and the course matches it. Copy that page's address into `sourceUrl`, name the one campus it covers in `target_school_ids`, and set `lastVerified` to the day you checked. If the row covered several campuses, make one row per campus with its own `id`.
   - `unverified`: nobody has checked it. Keep `https://assist.org/` as `sourceUrl`. Students see that the course is not checked.

   Never guess an agreement address, and never collect agreements with a script or an AI tool: the [ASSIST terms](https://assist.org/terms-of-use) prohibit both without permission. `validate` checks the form of a link, not what the page says.
3. Update `profile.yaml` if the unit system or official URL changed.
4. Run `validate` and `pytest`.

## How to write a SourceConnector plugin

1. Implement `connector_id`, `source_tier`, `discover()`, `fetch()`, `extract()`, and `emit_claims()` in `services/kb-pipeline/src/kb_pipeline/connectors/`.
2. Register the connector in `default_registry()`.
3. Keep official hosts on the allowlist and reuse the existing SSRF / redirect / path-traversal guards.
4. Add fixture-backed tests so CI does not need live network access.

## Bronze, Silver, Gold, and quality gates

- **Bronze** `source_snapshots` stores immutable, content-hashed raw payloads.
- **Silver** `institution_claims` stores field-level observations with source tier and citation URL.
- **Gold** resolves claims by precedence: `human_override > official_cds > ipeds_scorecard > assist_org > web_scraper`, then confidence, then recency.
- An imported ASSIST agreement has its own field, `agreement:<campus>:<major>`. It never replaces the curated `articulation` field, and a `human_override` claim for the same agreement still wins.
- Quality gates quarantine claims for invalid IPEDS IDs, null core fields, or acceptance-rate swings greater than 15 points without a human override.

Inspect a published release:

```bash
curl http://localhost:8000/api/v1/data-platform/releases/latest
curl http://localhost:8000/api/v1/data-platform/institutions/uc-berkeley/provenance
```

## How to add a new language in `packages/i18n`

1. Add the locale id to `Locale` in `packages/shared/src/domain.ts`.
2. Copy `packages/i18n/src/en.ts` to a new catalog file.
3. Translate every key and export the catalog from `packages/i18n/src/index.ts`.
4. Run `pnpm typecheck` and `pnpm test:ts`.

## Validate and test locally

```bash
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline validate
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline ingest --connector yaml_overrides --school stanford --dry-run
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline sync --school stanford --dry-run --fixtures services/kb-pipeline/fixtures --store /tmp/kb-store.json
.venv/bin/python -m pytest apps/api/tests -q
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m pytest services/kb-pipeline/tests -q
pnpm lint
pnpm typecheck
pnpm test:ts
```

The browser tests in `apps/web/e2e` run the built web app against the real API. Ports 3000, 8000 and 8025 must be free:

```bash
pnpm --filter @opencollege/web exec playwright install chromium   # once
pnpm build
PYTHON="$PWD/.venv/bin/python" pnpm test:e2e
```

Backend lint, type and import checks also run in CI:

```bash
.venv/bin/ruff check                           # add --fix to repair most findings
(cd apps/api && ../../.venv/bin/mypy)
(cd apps/api && ../../.venv/bin/lint-imports)
```

CI runs the API tests on SQLite and on Postgres. To run them on Postgres locally, point `TEST_POSTGRES_URL` at a server where you can create databases:

```bash
TEST_POSTGRES_URL=postgresql://postgres:postgres@localhost:5432/postgres .venv/bin/python -m pytest apps/api/tests -q
```

## Change the API contract

`packages/api-client/openapi.json` is a generated copy of the API schema. The API client tests compare the web app's Zod schemas with it.

1. Change the backend request or response.
2. From `apps/api`, run `../../.venv/bin/python -m src.openapi_snapshot` and commit the result.
3. Run `pnpm test:ts` and update `packages/api-client/src/schemas.ts` until it passes.

## Change the database schema

Alembic is the only thing that creates or changes tables. The API applies pending migrations when it starts, so deploys need no extra step. On Postgres, servers that start together take turns. Run only one server on a SQLite file.

1. Edit the ORM model.
2. From `apps/api`, run `../../.venv/bin/alembic upgrade head`, then `../../.venv/bin/alembic revision --autogenerate --rev-id 0004_short_name -m "What changed"`.
3. Read the generated file and fix it by hand. Autogenerate misses CHECK constraints and cannot fill new required columns.
4. Run `apps/api/tests/test_migrations.py` on SQLite and Postgres. It fails when the models and migrations differ.

Remove a column in two releases: first stop using it, then drop it in the next release. That keeps a rollback safe, because the previous release can still read the database.

The data pipeline writes to the same Postgres tables but does not create them. Start the API once before you run it on a new database.
