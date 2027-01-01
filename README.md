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

Set `JWT_SECRET` in production. Local development generates an ephemeral secret if it is unset. Optional: `JWT_ACCESS_TOKEN_EXPIRE_MINUTES` (default `30`) and `JWT_REFRESH_TOKEN_EXPIRE_DAYS` (default `14`).

Set `GOOGLE_CLIENT_ID` on the API and `NEXT_PUBLIC_GOOGLE_CLIENT_ID` on the web app to the same Google OAuth Web client ID to enable Continue with Google. Leave both unset to keep email/password only.

Email confirmation and password reset send an 8-digit code with Resend. Locally, start the API with `EMAIL_LOG_WITHOUT_KEY=true` and copy the code from its log. To send real email, set `RESEND_API_KEY` and `EMAIL_FROM` as described in [DEPLOY.md](./DEPLOY.md).

For the free Vercel + Render POC, follow [DEPLOY.md](./DEPLOY.md).

## Auth API

Anonymous browsing stays open. Accounts are optional and used to save a profile across devices.

## My Plan API

| Method | Path | Auth | Result |
| --- | --- | --- | --- |
| `GET` | `/api/plan` | optional Bearer | Loads the current plan for the signed-in user or `profile_id`, including readiness, next-up tasks, school cards, and timeline groups. Returns setup options when no plan exists. |
| `POST` | `/api/plan/setup` | optional Bearer | Creates or regenerates a plan from pathway, entry term, major, 1–5 target schools, and optional community college. |
| `PATCH` | `/api/plan/tasks/{task_id}` | optional Bearer | Updates status (`todo`, `in_progress`, `done`) and optional title, due date, or notes. |
| `POST` | `/api/plan/tasks` | optional Bearer | Adds a custom task. |
| `DELETE` | `/api/plan/tasks/{task_id}` | optional Bearer | Deletes a task. |

| Method | Path | Auth | Result |
| --- | --- | --- | --- |
| `POST` | `/api/auth/register` | none | `201` with `user`, `access_token`, `refresh_token`, `token_type: "bearer"`. `409` on duplicate email. Emails a code to confirm the address, unless the visitor is past the limit below. Optional `claim_profile_id` attaches an unclaimed profile. |
| `POST` | `/api/auth/login` | none | `200` with the same session payload. `401` on invalid credentials. Optional `claim_profile_id`, ignored when the account already has a profile. |
| `POST` | `/api/auth/google` | none | `200` with the same session payload from a Google ID token (`id_token`). Creates or links a user by verified email / `google_sub`. If the account has a password but its email was never confirmed, linking removes the password and ends its earlier sessions, because someone else may have set it. Optional `claim_profile_id` and `preferred_locale`. `401` on an invalid or unverified token. `503` if `GOOGLE_CLIENT_ID` is unset. |
| `POST` | `/api/auth/refresh` | refresh token body | Rotates the refresh token and returns a new pair. Each refresh token works once. |
| `POST` | `/api/auth/logout` | refresh token body | Revokes the refresh token. `204`. |
| `POST` | `/api/auth/email/send-code` | Bearer access token | Emails a new code. `204`, also when the email is already confirmed. `429` with `Retry-After` past 1 a minute, 5 an hour or 10 a day. `503` if the email could not be sent. |
| `POST` | `/api/auth/email/verify` | Bearer access token | Confirms the email with `code` and returns the user. `400` on a wrong, used or expired code. A code lasts 15 minutes and allows 5 attempts. |
| `POST` | `/api/auth/password/forgot` | none | Emails a reset code. Always `204`, so it does not reveal whether the account exists. Same limits as above, applied silently, except `429` for the visitor limit. |
| `POST` | `/api/auth/password/reset` | none | Sets `new_password` with `email` and `code`, ends every earlier session, and returns a new session. Also confirms the email. `400` on a wrong, used or expired code. |
| `GET` | `/api/auth/me` | Bearer access token | Current user, `email_verified`, `plan_tier`, counselor quota, and linked `profile_id`. |

One visitor can trigger 20 emails an hour and 40 a day, across all accounts. Change this with `EMAIL_VISITOR_HOURLY_LIMIT` and `EMAIL_VISITOR_DAILY_LIMIT`. Behind a proxy, set `CLIENT_IP_HEADER`, or all visitors share one limit. The counts are kept in memory, so a restart clears them.

## Architecture & Coding Standards

`apps/api/src/modules/auth/` is the reference backend module. Future agents should also follow [`AGENTS.md`](./AGENTS.md).

### Per-module folder organization

Each backend module owns focused subfolders under `apps/api/src/modules/<module>/`:

- `models/` — SQLAlchemy ORM entities only. Never import these above repositories.
- `dtos/` — internal typed data transfer objects passed between Repository, Service, Orchestrator, and Controller.
- `requests/` — inbound HTTP Pydantic request schemas (`*Request`).
- `responses/` — outbound HTTP Pydantic response schemas (`*Response`).
- `mappers/` — pure converters: `to_dto`, `to_dtos`, `to_entity`, `to_response`.
- `controller.py` (or `router.py`), `orchestrator.py`, `service.py`, `repository.py`.

Older v1 modules (`kb`, `roadmap`, `institutions`, `counselor`, `billing`) still use the original layout. They will be migrated to this per-module structure in a follow-up refactor PR.

### Strict repository and entity boundary

- Repositories are the only layer allowed to import ORM `models/` or build SQLAlchemy queries.
- Repositories must map query results through `mappers/` before returning.
- Never return raw ORM entities from repositories.
- Never import ORM entities in controllers, orchestrators, or services.
- `get_current_user` and `get_optional_user` return `UserDto`.

### Unidirectional layering

`Controller -> Orchestrator -> Service -> Repository`

- Controllers handle HTTP parsing, auth dependency extraction, orchestrator calls, domain-error to HTTP mapping, and `*Response` returns.
- Orchestrators handle cross-service workflows and transaction boundaries (`commit` / `rollback`). They never call repositories directly.
- Services handle single-domain business rules and operate on DTOs.
- Repositories handle single-entity persistence and mapper translation.

### Readable method naming

- Controllers: HTTP endpoint actions such as `register_user`, `login_user`, `refresh_session`, `logout_user`, `get_current_user`.
- Orchestrators: workflow verbs such as `register_user_and_claim_profile`, `authenticate_user_session`, `rotate_user_session`, `generate_student_roadmap`.
- Services: domain action verbs such as `create_user_account`, `verify_user_credentials`, `issue_token_pair`, `consume_counselor_quota`.
- Repositories: persistence verbs such as `find_by_id`, `find_by_email`, `list_by_state`, `insert`, `update`, `revoke_by_id`, `delete_by_id`, `exists_by_email`.
- Mappers: `to_dto`, `to_dtos`, `to_entity`, `to_response`.

### External integrations — wrapper pattern

Every third-party integration (OpenAI, Stripe, ASSIST.org scrapers, OAuth or email providers) must live behind a dedicated wrapper:

- `apps/api/src/integrations/<provider>/wrapper.py`, or `client.py` + `mappers.py` + `dtos.py`.
- Each wrapper exposes a narrow, provider-agnostic internal interface (`Protocol` / ABC) that accepts and returns internal DTOs and raises internal domain exceptions.
- Never leak vendor SDK objects, raw HTTP responses, or vendor-specific error classes into Services, Orchestrators, or Controllers.
- Name wrappers after the provider and role, for example `OpenAICounselorWrapper`, `StripeBillingWrapper`, and `AssistOrgWrapper`, so swapping or mocking a provider in tests is trivial.

### Frontend (`pstack` / TypeScript and React)

- Keep `strict`, `noUncheckedIndexedAccess`, and `exactOptionalPropertyTypes`.
- Use zero `any` and zero `@ts-ignore`.
- Validate boundaries with Zod and derive TypeScript types via `z.infer`. Do not hand-duplicate schema types.
- Keep effects minimal.
- Interactive modals must be accessible.

## Tests

```bash
.venv/bin/python -m pytest apps/api/tests -q
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m pytest services/kb-pipeline/tests -q
pnpm --filter @opencollege/shared test
pnpm typecheck
pnpm --filter @opencollege/web build
```

## School data

University and California community college facts live in cycle-versioned YAML under [`data/overrides/`](./data/README.md). JSON Schema and Pydantic validators live in `data/schemas/`.

```bash
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline validate
```

See [CONTRIBUTING.md](./CONTRIBUTING.md) to add a school, a cycle override, a connector plugin, or a language.

## Knowledge pipeline

```bash
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline --fixtures services/kb-pipeline/fixtures --store /tmp/kb-store.json --source stanford
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline ingest --connector yaml_overrides --school stanford --dry-run
PYTHONPATH=services/kb-pipeline/src .venv/bin/python -m kb_pipeline sync --school stanford --dry-run --fixtures services/kb-pipeline/fixtures --store /tmp/kb-store.json
```

Read-only provenance APIs: `GET /api/v1/data-platform/releases/latest` and `GET /api/v1/data-platform/institutions/{slug}/provenance`.
