# Rep-Baza SaaS — Architecture v1

Status: proposed architecture baseline. This document does not authorize production deployment or infrastructure changes.

## Decision
Build a modular monolith: one FastAPI application, PostgreSQL system of record, Telegram bot adapter, and separately runnable worker for durable jobs. Keep student and tutor experiences as lightweight HTML/CSS/JavaScript served by the application for the first release.

Do not introduce microservices, Kubernetes, Redis or a message broker at this stage. PostgreSQL-backed job/outbox tables are sufficient until measured throughput proves otherwise.

## Logical components
- Web/API: FastAPI, versioned /api/v1 routes, typed schemas and centralized error handling.
- Identity: Telegram WebApp initData verifier and internal bot service identity.
- Authorization: workspace membership and role/capability policy, applied in services and scoped repositories.
- Domain modules: identity/workspaces; students/invitations; scheduling/lessons; balances/ledger; payments/billing; notifications/jobs; audit.
- Persistence: PostgreSQL, SQLAlchemy 2.x, Alembic; explicit transactions for business writes.
- Bot adapter: aiogram receives Telegram updates and invokes application services through authenticated internal interfaces; no duplicated business rules or direct table access.
- Worker: separate process claims due jobs safely from PostgreSQL, sends reminders and records outcomes. API replicas do not run schedulers.
- Frontend: retain vanilla JS initially; no frontend framework until justified.

## Deployment shape
One repository and one Fly.io application may run separate process groups after owner-approved configuration:
- web: FastAPI and static UI.
- bot: Telegram polling adapter.
- worker: background job runner.

For local/CI, web and worker run independently. Production process-group changes require a separate release plan. Do not add a paid database or service without explicit approval; first confirm Fly.io Trial capabilities and limits.

## Technology baseline
Python 3.11+; FastAPI + Uvicorn; PostgreSQL; SQLAlchemy 2.x + Alembic; Pydantic compatible with selected FastAPI version; aiogram 3; pytest + HTTPX; PostgreSQL integration tests; Ruff. Add Playwright only if browser tests prove useful and CI can run them reliably. Pin compatible dependencies before implementation.

## Identity and trust boundaries

### Telegram Mini App
- Client sends raw Telegram initData. Never trust initDataUnsafe, client user IDs, roles, workspace IDs or student IDs.
- Verify Telegram HMAC signature with the bot token using constant-time comparison.
- Reject missing/duplicate critical parameters, malformed user payloads, stale auth_date and timestamps outside explicit future-skew allowance.
- On successful verification, issue a short-lived application access token (initial target: 10–15 minutes) with the verified user subject. Keep it in memory in the Mini App; do not persist it in localStorage. Re-authenticate using fresh initData when it expires. Validate disabled-user and workspace membership state on protected requests.
- Set a configurable initData maximum age (initial target: 5 minutes) and small future clock-skew allowance. Do not log raw initData or application tokens.
- A workspace ID in a URL/header is only a selector and must be checked against membership.

### Telegram bot
- Bot is a trusted adapter, not an authority for arbitrary API calls.
- Bot-to-API requests use a separate service credential and short-lived signed actor assertion containing actor Telegram ID, audience, issued-at, expiry and nonce.
- API validates service identity and actor assertion. Actor assertion includes a unique nonce; consumed nonces are stored with a short TTL or otherwise rejected on replay. Never trust arbitrary tg_id in a body.
- Bot token and internal signing secret remain runtime secrets.

## Authorization
Roles are workspace-scoped:
- owner: workspace settings, membership, billing and operational resources.
- admin: operational resources and members, excluding ownership/billing transfer unless explicitly allowed.
- tutor: assigned students and lessons; no billing or membership administration.
- student: own profile, lessons, balance and payments only.

The first release may use a fixed permission matrix. Avoid a configurable permission engine until needed. Enforce authorization in application services, not merely UI visibility or route middleware.

## Tenant ownership
- Every tenant-owned row has non-null workspace_id.
- Foreign keys and unique constraints include workspace scope where applicable.
- Service methods accept authenticated principal and derive workspace context from verified membership.
- Never trust client-supplied workspace_id, owner_id, student_id, tg_id, amount, balance or role.
- Cross-tenant tests are mandatory for every resource family.

## Financial correctness
- Payment order is server-created with immutable expected amount and currency.
- Provider event signature follows documented provider contract.
- Verify order reference, merchant/account, amount, currency and allowed state transition.
- Provider event ID and payment order ID are unique/idempotent.
- Successful payment and ledger credit occur in one transaction.
- Ledger entries are append-only; corrections use compensating entries.
- Duplicate/concurrent webhook deliveries cannot create duplicate credits.
- Recurring payments remain disabled until exact provider contract is verified.

## Scheduling and jobs
- Store instants in UTC; store IANA timezone on workspace for display and calendar calculations.
- Job rows include due time, status, attempts, claim metadata and deduplication key.
- Worker claims jobs transactionally (for example PostgreSQL FOR UPDATE SKIP LOCKED), retries with bounds and records outcome.
- API startup never starts an in-process scheduler.
- Reminder deduplication key ties lesson, reminder type and scheduled occurrence.

## Security and privacy
- No public debug endpoints or raw PII dumps.
- Use textContent/DOM node creation for untrusted UI values; no dynamic HTML interpolation.
- Strict CORS allowlist based on verified Telegram/WebApp deployment requirements.
- Rate-limit onboarding, invitation and payment-initiation endpoints.
- Secrets are environment-injected and never logged or committed.
- Audit privileged changes, membership changes and financial mutations without unnecessary PII.
- Define retention/export/deletion before broad public onboarding.

## Operations
- /health/live is liveness; /health/ready verifies dependencies without leaking internals.
- Structured logs include request ID, route, outcome and safe actor/workspace identifiers; never log tokens, initData, full phone numbers or secret payment payloads.
- Migrations are explicit release steps, not destructive startup behavior.
- CI creates clean PostgreSQL, applies Alembic migrations and runs tests.
- A restore drill is required before treating production data as durable.
- Rollback to prior image is allowed only if schema remains backward compatible; otherwise use a forward fix.

## Decisions still open
- Fly.io database option compatible with Trial/no-card constraint.
- Whether web/bot/worker share one Fly app and process-group resource limits.
- Platega API, webhook and recurring-payment contract.
- Exact invitation mechanism and SaaS billing model.
