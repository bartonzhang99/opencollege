# OpenCollege

OpenCollege is a bilingual US admissions workspace for international students. Version 1 covers direct undergraduate applications and California community college transfer.

## Layout

```
apps/web          Next.js web app
apps/mobile       Expo iOS scaffold
apps/api          FastAPI backend
services/kb-pipeline
packages/api-client
packages/shared
packages/i18n
```

## Run locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r apps/api/requirements.txt -r services/kb-pipeline/requirements.txt
pnpm install

# terminal 1
.venv/bin/python -m uvicorn src.main:app --app-dir apps/api --host 0.0.0.0 --port 8000

# terminal 2
pnpm --filter @opencollege/web dev
```

The API uses SQLite by default and seeds itself on boot. Set `OPENAI_API_KEY` to enable the live counselor. Without a key, the counselor answers from the knowledge base.

For the free Vercel + Render POC, follow [DEPLOY.md](./DEPLOY.md).

## Tests

```bash
.venv/bin/python -m pytest apps/api/tests -q
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m pytest services/kb-pipeline/tests -q
pnpm --filter @opencollege/shared test
pnpm typecheck
pnpm --filter @opencollege/web build
```

## Knowledge pipeline

```bash
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline --fixtures services/kb-pipeline/fixtures --store /tmp/kb-store.json --source stanford
```
