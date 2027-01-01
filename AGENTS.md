# OpenCollege agent standards

Follow these rules on every change. `apps/api/src/modules/auth/` is the backend reference implementation.

## Backend layering

Use unidirectional flow only:

`Controller -> Orchestrator -> Service -> Repository`

- Controllers parse HTTP, extract auth dependencies, call orchestrators, map domain errors to status codes, and return `*Response` schemas.
- Orchestrators own cross-service workflows and transaction boundaries (`commit` / `rollback`). They never call repositories directly.
- Services own single-domain business rules and operate on DTOs.
- Repositories own single-entity persistence and mapper translation.

CI enforces these import directions with import-linter (`apps/api/pyproject.toml`). The exceptions listed there are old code: remove them as you fix them, and do not add new ones.

## Per-module layout

New backend work lives in `apps/api/src/modules/<module>/`:

- `models/` — SQLAlchemy ORM entities only. Never import these above repositories.
- `dtos/` — internal typed objects passed between repository, service, orchestrator, and controller.
- `requests/` — inbound HTTP Pydantic `*Request` schemas.
- `responses/` — outbound HTTP Pydantic `*Response` schemas.
- `mappers/` — pure `to_dto`, `to_dtos`, `to_entity`, and `to_response` converters.
- `controller.py` (or `router.py`), `orchestrator.py`, `service.py`, `repository.py`.

Older v1 modules (`kb`, `roadmap`, `institutions`, `counselor`, `billing`) still use the original layout and will move in a follow-up refactor.

## Repository and entity boundary

- Repositories are the only layer allowed to import ORM `models/` or build SQLAlchemy queries. The helpers they share, such as the history hook, live in `src/shared/`.
- Repositories must map query results through `mappers/` before returning.
- Never return raw ORM entities from repositories.
- Never import ORM entities in controllers, orchestrators, or services.
- Auth dependencies return `UserDto`, not the `User` ORM entity.

## Shared code

- Look in `apps/api/src/shared/` before you write a helper. When a second place needs the same code, move it there. `tests/test_no_duplicates.py` fails on a copied function or class.
- `shared/` never imports a feature module. A helper that needs one belongs to that module's service.
- Raise a subclass of `DomainError` for an expected failure. `main.py` turns it into the HTTP answer, so controllers do not catch it.
- Wrap an orchestrator's write in `async with unit_of_work(self._session):`. It commits at the end, and rolls back on any error. `tests/test_unit_of_work.py` fails on any other commit in a request.
- A repository for one table extends `EntityRepository`, which provides `find_by_id`, `insert`, `insert_many` and `update`.
- Bilingual text and citations use the types in `shared/localized.py` and `shared/citation.py`.

## Entities

`apps/api/tests/test_model_rules.py` checks the first three rules.

- Every table extends `BaseEntity`, or `AppendOnlyEntity` when its rows are never edited (`src/shared/entity.py`). Never declare `id`, `created_at` or `updated_at` by hand, and never set `updated_at` in a repository.
- Every `*_id` column that points at one of our tables has a foreign key with an explicit `ondelete`.
- Every column with a fixed set of values has one `Literal` type in `dtos/`, and a matching `one_of(...)` check on the model.
- If a duplicate row would be a bug, add a unique constraint. A check in Python is not enough.

## History

- Tables that hold work a student could lose extend `HistoryTracked` (`src/shared/history.py`). A change or delete then saves the old values in `<table>_history`, in the same transaction.
- Change tracked rows through loaded objects, and delete them with `delete_tracked(...)`. A bulk `update()` or `delete()` raises an error. Pass `SKIP_HISTORY` only when the update touches no tracked column. The guard cannot see raw SQL or `on_conflict_do_update`, so do not use them to change tracked columns.
- Never add secrets such as password hashes to a history table. Limit the columns with `__history_columns__`.
- History is erased with the account, and after `HISTORY_RETENTION_DAYS`.

## Schema changes

- Only Alembic migrations in `apps/api/alembic` create or change tables. Never add DDL to application or pipeline code.
- Every model change ships with its migration. See "Change the database schema" in `CONTRIBUTING.md`.
- Drop a column one release after the code stops using it.

## Naming

- Controllers: HTTP actions such as `register_user`, `login_user`, `refresh_session`, `logout_user`, `get_current_user`.
- Orchestrators: use-case verbs such as `register_user_and_claim_profile`, `authenticate_user_session`, `rotate_user_session`, `generate_student_roadmap`.
- Services: domain verbs such as `create_user_account`, `verify_user_credentials`, `issue_token_pair`, `consume_counselor_quota`.
- Repositories: persistence verbs such as `find_by_id`, `find_by_email`, `list_by_state`, `insert`, `update`, `revoke_by_id`, `delete_by_id`, `exists_by_email`.
- Mappers: `to_dto`, `to_dtos`, `to_entity`, `to_response`.

## External integrations — wrapper pattern

Every third-party integration (OpenAI, Stripe, ASSIST.org scrapers, OAuth or email providers) lives behind a dedicated wrapper:

`apps/api/src/integrations/<provider>/wrapper.py`

or `client.py` + `mappers.py` + `dtos.py`.

- Each wrapper exposes a narrow, provider-agnostic Protocol or ABC.
- Wrappers accept and return internal DTOs and raise internal domain exceptions.
- Never leak vendor SDK objects, raw HTTP responses, or vendor error classes into services, orchestrators, or controllers.
- Name wrappers after the provider and role, for example `OpenAICounselorWrapper`, `StripeBillingWrapper`, `AssistOrgWrapper`, so tests can swap or mock them.

## Frontend

- Keep TypeScript `strict`, `noUncheckedIndexedAccess`, and `exactOptionalPropertyTypes`.
- Use zero `any` and zero `@ts-ignore`.
- Validate boundaries with Zod and derive TypeScript types via `z.infer`. Do not hand-duplicate schema types.
- Keep effects minimal.
- `apps/web/components/ui` holds the shared buttons, cards, fields, dialogs and messages. Extend one of these instead of copying its classes.
- Load API data through the hooks in a feature's `queries.ts`, not in an effect. The key of data that belongs to one person starts with `PERSONAL_KEY` and their id, so that signing out removes it. Check `currentOwner()` before storing an answer in the browser.
- Interactive modals must be accessible: labelled dialog, Escape to close, initial focus, and `role="alert"` for errors.

## Frontend checks

CI enforces these on `apps/web`, `apps/mobile` and `packages`:

- `pnpm lint` limits function and file size, and rejects text written directly in components. Put text in `packages/i18n`.
- `eslint-suppressions.json` lists the old problems. Do not add to it. After fixing one, run `pnpm lint:prune`.
- Every translation is used, and has the same `{placeholders}` in each language.
- The Zod schemas in `packages/api-client` match the API. See "Change the API contract" in `CONTRIBUTING.md`.
- Browser tests in `apps/web/e2e` cover saving, sign-in, onboarding, deletion, outages and accessibility.
