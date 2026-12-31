# SaaS transformation roadmap

## Product direction
Rep-Baza is being rebuilt as a multi-tenant SaaS for independent tutors and small teaching teams. The existing app is a prototype. The owner has approved replacing application code and starting with an empty SQL database; the existing student/tutor visual language and useful workflows should be retained. No legacy SQLite data migration is planned.

## Target architecture
- Modular monolith: FastAPI application with versioned API and explicit domain modules.
- PostgreSQL as system of record; SQLAlchemy 2.x and Alembic migrations.
- Telegram Mini App identity validation, workspace membership and workspace-scoped roles.
- aiogram bot as an authenticated adapter to application services.
- Separate PostgreSQL-backed worker for durable reminders/jobs; no in-process scheduler in API replicas.
- Payment provider adapter, server-created orders, verified/idempotent webhooks and immutable ledger.
- Lightweight HTML/CSS/JavaScript frontend retaining existing visual language.
- CI, health/readiness, structured logs, controlled migrations and restore/rollback procedure.

## Delivery phases and gates

### Phase A — Product and architecture baseline
- Complete product requirements, acceptance criteria, architecture and data model.
- Inventory existing UI and record visual regression requirements.
- Confirm open product decisions: student invitation, SaaS billing vs lesson packages, recurring billing and Platega contract.
- Review architecture against security, operational constraints and Fly.io Trial/no-card constraint.
- Do not change production code or infrastructure during this phase.

### Phase B — Foundation
- Create clean Python project structure and pinned dependency set.
- Add PostgreSQL configuration, SQLAlchemy models and Alembic initial migration.
- Add CI with lint, unit tests, clean-database migration test and integration tests.
- Implement Telegram identity verification and workspace/membership authorization.
- Add health/readiness endpoints and safe configuration validation.

### Phase C — Core tutor/student workflows
- Workspace onboarding and owner membership.
- Student profiles and one-time invitation/linking.
- Tutor calendar and lesson lifecycle.
- Ledger-backed lesson balance and auditable adjustments.
- Student cabinet for own lessons, balance and payment history.
- Preserve the existing visual style; add responsive/accessibility/error states.

### Phase D — Payments and notifications
- Confirm Platega API, webhook and merchant contract before implementing live integration.
- Implement server-priced payment orders, signature verification, idempotency and transactional ledger credit.
- Confirm whether the prior 30-day renewal settings apply to workspace SaaS subscriptions, lesson packages, or both.
- Add PostgreSQL-backed job/outbox processing and reminder retries/deduplication.
- Do not enable automatic recurring payments until provider capability and consent flow are verified.

### Phase E — Independent verification and release readiness
- QA independently tests acceptance, negative paths, tenant isolation, concurrency and UI regression.
- Security independently reviews auth, IDOR, XSS, PII, payments, secrets and abuse controls.
- Critical/High findings block release.
- Lean review removes unused code, unnecessary dependencies and unneeded infrastructure.
- DevOps verifies build, migrations, runtime configuration, health checks and rollback plan.
- Only after all gates pass, prepare a release proposal for owner approval.

### Phase F — Deployment and commercial launch
- Confirm Fly.io Trial compatibility and actual cost/resource constraints before selecting database/runtime topology.
- Owner explicitly approves any production deploy, paid resource, secret change or destructive database operation.
- Deploy controlled version; smoke-test Telegram bot, student cabinet, tutor panel and payment test flow.
- Production payment activation requires verified provider credentials and end-to-end acceptance.

## Non-goals until validated
No microservices, Kubernetes, Redis, event streaming, custom permission builder, AI features or multiple payment providers without measured need. Prefer the smallest reliable operational footprint.
