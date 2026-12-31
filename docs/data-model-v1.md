# Rep-Baza SaaS — Data model and API contracts v1

## Persistence conventions
- PostgreSQL is the target system of record.
- UUID primary keys for domain entities; BIGINT only for external identifiers.
- UTC timestamps (TIMESTAMPTZ) for instants.
- Money uses integer minor units plus ISO currency code; never floating point.
- Foreign keys, check constraints and unique indexes enforce invariants in addition to application validation.
- All tenant-owned tables include workspace_id NOT NULL.
- Every schema change uses Alembic. No runtime CREATE TABLE or destructive schema reset.

## Core entities

| Entity | Important fields / constraints | Ownership |
|---|---|---|
| users | id, telegram_user_id UNIQUE NULL, created_at, disabled_at | Global identity |
| workspaces | id, name, slug UNIQUE, timezone, status, created_at | Workspace root |
| workspace_memberships | id, workspace_id, user_id, role, status; unique workspace/user | Workspace |
| students | id, workspace_id, user_id NULL, display_name, phone NULL, email NULL, status | Workspace |
| student_tutor_assignments | workspace_id, student_id, membership_id; unique assignment | Workspace |
| lessons | id, workspace_id, student_id, tutor_membership_id, starts_at, ends_at, subject, status | Workspace |
| ledger_entries | id, workspace_id, student_id, lesson_id NULL, payment_id NULL, entry_type, quantity_delta, amount_minor NULL, currency NULL, idempotency_key | Workspace |
| payment_orders | id, workspace_id, student_id NULL, provider, provider_order_id NULL, expected_amount_minor, currency, status, idempotency_key | Workspace |
| provider_events | id, provider, provider_event_id, payload_digest, received_at, processed_at, status; unique provider/event | System/payment |
| subscriptions | id, workspace_id, provider, provider_subscription_id NULL, plan_code, status, current_period_start/end | Workspace |
| jobs | id, workspace_id NULL, kind, dedupe_key UNIQUE, payload JSONB, run_at, status, attempts, locked_at | Workspace/system |
| audit_events | id, workspace_id NULL, actor_user_id NULL, action, resource_type/id, metadata JSONB, created_at | Workspace/system |

Additional tables require a demonstrated use case. Do not add a mutable students.balance as financial source of truth. Balance is the sum of ledger quantity deltas.

## Domain invariants
- Membership links a global user to a workspace; role is never global.
- Student may exist before Telegram account linking. When linked, enforce a unique `(workspace_id, user_id)` pair for non-null user_id and map the Student role through that workspace's membership.
- Lesson student and tutor membership must belong to the same workspace.
- Lesson states: scheduled, completed, cancelled. Transitions are explicit and repeat completion/cancellation cannot repeat ledger effects.
- Ledger is append-only. A completed lesson creates at most one debit; a successful payment creates at most one credit.
- Payment expected amount/currency are immutable after checkout creation.
- Duplicate provider event IDs are no-ops.
- Job dedupe key prevents duplicate reminders.
- User deletion must not silently erase financial/audit records; use an approved retention/anonymization policy.

## API conventions
- Prefix application routes with /api/v1.
- Use explicit JSON schemas and stable error envelope: code, message, optional field_errors, request_id.
- Cursor pagination for potentially large collections.
- Mutating financial endpoints require Idempotency-Key.
- Workspace selection is resolved from verified membership; URL/header workspace ID is never authorization by itself.
- Student self-service routes resolve the student from authenticated principal, not arbitrary client student IDs.

## Initial route map

| Method / route | Purpose | Authorization |
|---|---|---|
| POST /api/v1/auth/telegram | Verify initData / establish principal | Public entry, strict validation |
| GET /api/v1/me | Current user and workspace memberships | Authenticated |
| POST /api/v1/workspaces | Create workspace and owner membership | Authenticated |
| GET /api/v1/workspaces/{workspace_id} | Workspace summary | Member |
| GET/POST /api/v1/workspaces/{workspace_id}/students | List/create students | Owner/Admin/Tutor policy |
| POST /api/v1/workspaces/{workspace_id}/students/{student_id}/invite | Issue one-time invite | Scoped staff |
| GET/PATCH /api/v1/workspaces/{workspace_id}/students/{student_id} | Student detail/update | Scoped staff; student self-read |
| GET/POST /api/v1/workspaces/{workspace_id}/lessons | List/create lessons | Scoped staff |
| PATCH /api/v1/workspaces/{workspace_id}/lessons/{lesson_id} | Reschedule/change fields | Scoped staff |
| POST /api/v1/workspaces/{workspace_id}/lessons/{lesson_id}/complete | Complete lesson + one ledger debit | Scoped staff |
| POST /api/v1/workspaces/{workspace_id}/lessons/{lesson_id}/cancel | Cancel lesson | Scoped staff |
| GET /api/v1/student/me | Student cabinet | Student |
| GET /api/v1/student/me/ledger | Own balance history | Student |
| POST /api/v1/student/me/payment-orders | Create server-priced order | Student |
| POST /api/v1/webhooks/{provider} | Provider callback | Provider signature verification |
| GET /health/live and /health/ready | Health probes | Public, no internals |

This route map is a contract baseline, not a promise every route ships in the first sprint. Keep OpenAPI synchronized.

## Required indexes and constraints
- Unique users.telegram_user_id where not null.
- Unique workspace_memberships(workspace_id,user_id).
- Index lessons(workspace_id, starts_at).
- Index ledger_entries(workspace_id, student_id, created_at).
- Unique payment order idempotency key within workspace.
- Unique provider_events(provider, provider_event_id).
- Unique jobs.dedupe_key.
- Composite foreign keys or equivalent constraints prevent cross-workspace references.
- Enforce valid role values and at most one active owner per workspace; ownership transfer is an explicit audited operation.

## Migration policy
- Initial migration creates an empty schema only.
- No migration copies old SQLite records.
- CI proves alembic upgrade head works on clean PostgreSQL.
- Production migration is a reviewed release artifact; application startup never resets schema.
