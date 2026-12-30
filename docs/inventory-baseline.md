# Initial technical inventory — Rep-Baza

**Inventory date:** 2026-12-31  
**Repository:** `vinogradovigorv-cote/rep-baza`  
**Default branch inspected:** `main`  
**Known live Fly.io app:** https://fly.io/apps/rep-baza  
**Scope:** static source/configuration review through GitHub. The running Fly machine, secrets, volumes and live database were not accessed.

## 1. Product and current capabilities

Current product is a single-tutor Telegram bot + Telegram Mini App/web interface:
- tutor admin calendar and student list;
- student cabinet with upcoming lessons, balance and payment history;
- whitelist-based phone onboarding through bot contact sharing;
- lesson creation, cancellation and completion;
- reminder messages via APScheduler;
- Platega payment integration scaffold.

This is not yet a multi-tenant SaaS. Authorization is based on one global `ADMIN_TG_ID`.

## 2. Current runtime topology inferred from repository

- Fly.io app configured as `rep-baza`, primary region `lhr`, one 1 GB / 1 CPU VM in `fly.toml`.
- One root container image starts bot and API in the same container via `entrypoint.sh`.
- FastAPI/Uvicorn serves API and static files on port 8000.
- SQLite database path in application code: `/app/db/tutor.db`.
- Fly volume mount: `tutor_db` → `/app/db`.
- Telegram bot uses aiogram polling.
- APScheduler is started by API startup and runs reminder checks every 30 seconds.
- No separate worker process or durable queue is present.
- The repository also contains service-specific Dockerfiles and docker-compose configuration; production build path must be confirmed from Fly deployment history/configuration.

## 3. Data model

Tables found in SQL schema:
- `whitelist(phone, added_at)`
- `users(tg_id, phone, name, balance, created_at)`
- `lessons(id, student_tg_id, dt, subject, status, created_at)`
- `payments(id, tg_id, amount, lessons_count, status, platega_order_id, created_at)`
- `reminders_sent(lesson_id, kind)`

Missing for SaaS target: workspace/tenant, membership/roles, subscription/entitlements, immutable financial ledger, audit log, provider event/idempotency record, migration version table and explicit timezone settings.

## 4. Route inventory (observed in api/main.py)

| Route | Current purpose | Initial review |
|---|---|---|
| GET /check_whitelist | Phone whitelist lookup | Public enumeration/abuse and rate limit review needed |
| POST /register | Create/replace user | Critical: accepts client-supplied Telegram ID and phone without server-side whitelist or signed identity validation |
| GET /api/me | Current student profile/lessons/payments | Validates Telegram initData; response includes full user record, review data minimization |
| POST /create_payment | Create payment | Critical: accepts client-supplied tg_id and lesson count; order amount/ownership not bound to authenticated identity |
| POST /webhook/platega | Payment callback | Critical: repeated success callback can credit balance repeatedly; transaction/idempotency missing |
| GET /admin/students | Admin student list | Protected by global admin middleware, but tenant role model absent |
| POST /admin/add_whitelist | Add phone | Admin-only global endpoint |
| POST /admin/mock_credit | Manual/mock credit | Admin-only; mock capability should not be exposed in production |
| GET /admin/lessons | List day lessons | Admin-only; date/timezone handling needs review |
| POST /admin/create_lesson | Create lesson | Admin-only; input and domain validation needed |
| POST /admin/lesson_status | Update lesson status | Admin-only; state transition and double-debit protection missing |
| POST /admin/delete-student | Delete student | Admin-only; destructive cascade and financial retention policy need review |
| GET /admin/students_full | Student PII/summary | Admin middleware applies; minimize PII and add audit |
| GET /debug/db | Debug counts | No auth; remove or protect in production |
| GET /debug/students_full | Debug PII dump | Critical exposure; remove or protect immediately |
| GET /debug/token | Token prefix/length | High-risk secret disclosure; remove immediately |

## 5. Confirmed source-level risks

### Critical / release blockers
1. `POST /register` does not validate Telegram signed initData or enforce whitelist server-side.
2. `POST /create_payment` trusts caller-supplied `tg_id` and `lessons_count`.
3. Successful Platega webhook processing updates payment and user balance without checking prior payment status; duplicate callback can credit twice.
4. `GET /debug/students_full` returns student names, phones, Telegram IDs, balances and payment totals without authentication.
5. `GET /debug/token` returns the first 12 characters of BOT_TOKEN.

### High / important
6. Lesson completion decrements balance each time status is set to completed; repeated requests can double-debit. State transitions are not validated.
7. Frontend renders user-controlled/API data through `innerHTML` and `insertAdjacentHTML`; stored/reflected XSS risk.
8. Scheduler is started inside API startup. Multiple API replicas can send duplicate reminders; reminder delivery and database marking are not atomic.
9. Payment mock mode defaults to enabled in `api/platega.py` and `.env.example`.
10. Platega live request implementation is a placeholder URL, not a verified production integration.
11. `verify_init_data` does not visibly enforce auth_date freshness or reject malformed/duplicate parameters robustly.
12. The bot calls internal API endpoints without a service authentication mechanism; endpoints must not rely on obscurity/network placement.

### Architecture / operations
13. Two copies of SQL schema exist: `db/init.sql` and `api/init.sql`.
14. README documents `/app/db/prod.db`, while code uses `/app/db/tutor.db`; actual mounted DB and deployed image must be confirmed.
15. Root Dockerfile and separate api/bot Dockerfiles coexist; actual Fly build path and process layout need verification.
16. One process/container starts bot and API together; child bot process lifecycle/health is not supervised independently.
17. No automated test suite or CI workflow was found in the reviewed repository paths.
18. No Alembic/database migration mechanism, health/readiness endpoints, structured audit log or documented restore drill was found.
19. SQLite on a mounted volume is a single-instance prototype choice; it is not the recommended multi-tenant SaaS production datastore.
20. `PLATEGA_MOCK=1` and mock credit controls must be impossible to enable accidentally in production.

## 6. Next inventory tasks

1. Confirm exact Fly build/deploy source, running image SHA, machine count, process group, secrets names (never reveal values), volume attachment and volume backup policy.
2. Confirm database file name and schema on the running app without exposing or modifying production data.
3. Establish current backup/restore procedure for the Fly volume. A Git branch is only a source-code snapshot; it does not back up SQLite data or Fly secrets.
4. Inventory all remaining API routes, bot handlers, static HTML and dependencies.
5. Establish reproducible local test environment and baseline tests before modifying runtime code.
6. Agree maintenance window and data-preservation requirements before any production change.

## 7. Safety boundary

No runtime code, Fly configuration, live machine, volume, database or secret was changed during this inventory. Do not deploy or run destructive commands as part of the next phase without explicit owner approval.
