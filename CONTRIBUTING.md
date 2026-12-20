# Contributing to OpenCollege

Thanks for helping keep school facts accurate. Most contributions are a single JSON file plus a citation to an official page.

## Setup

```bash
python3 -m venv .venv
.venv/bin/pip install -r apps/api/requirements.txt -r services/kb-pipeline/requirements.txt
pnpm install
```

## How to add a new university

1. Copy an existing manifest, for example `data/universities/stanford.json`, to `data/universities/<slug>.json`.
2. Set `id` and `slug` to the filename stem (`uc-berkeley`, `sjsu`, `stanford`).
3. Fill canonical metadata: bilingual `name`, `city`, `state`, `system`, `officialUrl`, `tagParticipates`, and `deadlines`.
4. Add at least one `kbSources` entry whose `url` is the official admissions page (`.edu`, or MIT's `mitadmissions.org`).
5. Fill the surface blocks the product already uses:
   - `explore` if the school should appear in Explore
   - `applicationPlan` if the school should appear in My Plan
   - `transferTracker` if the school is a CA transfer campus
6. If a new school should show up in an existing list, add its slug to the matching array in `data/shared/order.json`.
7. Run validation and tests:

```bash
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline validate
.venv/bin/python -m pytest apps/api/tests -q
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m pytest services/kb-pipeline/tests -q
```

Open a pull request that changes only that school (and `order.json` if needed). Include the official citation URL in the PR checklist.

## How to add or fix a CA CC articulation

1. Open `data/community-colleges/<slug>.json` (`de-anza`, `foothill`, `smc`, `dvc`, `pcc`, `ivc`).
2. Keep `unitSystem` / `calendarSystem` as `semester` or `quarter`.
3. Edit `articulation.<major>` with course codes, units, and bilingual titles from the college catalog.
4. Cite `https://assist.org/` on every articulation requirement.
5. If you add a new community college, copy `data/community-colleges/de-anza.json`, update the metadata, and add the slug to `data/shared/order.json`.
6. Run `validate` and `pytest` as above.

## How to add a new language in `packages/i18n`

1. Add the locale id to `Locale` in `packages/shared/src/domain.ts`.
2. Copy `packages/i18n/src/en.ts` to a new catalog file, for example `packages/i18n/src/zh-Hant.ts`.
3. Translate every key. Keep the `Messages` type so missing keys fail typecheck.
4. Export the catalog from `packages/i18n/src/index.ts` and add it to `catalogs`.
5. Run:

```bash
pnpm typecheck
pnpm --filter @opencollege/shared test
```

## Validate and test locally

```bash
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline validate
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline sync --school stanford --dry-run --fixtures services/kb-pipeline/fixtures --store /tmp/kb-store.json
.venv/bin/python -m pytest apps/api/tests -q
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m pytest services/kb-pipeline/tests -q
pnpm typecheck
pnpm --filter @opencollege/shared test
```

`validate` checks JSON Schema, official citation hosts, ISO dates, duplicate ids, and articulation targets. `sync --school <slug>` refreshes KB snapshots for one school; `--all` refreshes every source; `--dry-run` fetches without writing the store.
