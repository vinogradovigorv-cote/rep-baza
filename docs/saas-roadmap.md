# SaaS transformation roadmap

## Product direction
Rep-Baza becomes a multi-tenant SaaS platform for tutors: each tutor/workspace manages students, lessons, schedules, packages, payments and communications in an isolated workspace. The current single-tutor application is a prototype, not a production SaaS baseline.

## Target architecture (incremental)
- API: FastAPI with versioned routes, typed request/response schemas and centralized auth/authorization.
- Data: PostgreSQL as the production system of record; migrations (Alembic); explicit tenant/workspace foreign keys and constraints.
- Identity: Telegram Mini App validation with freshness/replay controls; workspace membership and role-based authorization. Plan for email/OAuth identity only if product requirements justify it.
- Payments: provider adapter, server-created orders, verified webhooks, idempotency keys, immutable payment/credit ledger and reconciliation.
- Background work: separately deployable worker, durable job/notification state and retry policy; no scheduler duplicated in every API replica.
- Web: accessible responsive student and tutor experiences; safe DOM rendering; API client with consistent error handling.
- Operations: containerized services, health/readiness endpoints, structured logs, metrics, backups, restore drills, migrations and CI/CD.
- Tenancy: workspace-scoped records and queries, tenant-aware authorization, isolation tests, no reliance on client-supplied tenant IDs.

## Delivery phases and gates

### Phase 0 — Baseline and safety (current)
- Establish specialist agent workflow and quality gates.
- Inventory actual routes, data model, deployment and secrets.
- Add reproducible tests and CI before risky refactors.
- Close exposed endpoints, auth bypasses, debug/PII leaks and unsafe mock payment paths.
- Decide production data preservation and migration strategy.

### Phase 1 — Reliable single-workspace core
- Formalize domain models: workspace, membership, student, lesson, package, payment, ledger entry, reminder.
- Fix auth, authorization, input validation and state transitions.
- Make payment/webhook and balance updates atomic and idempotent.
- Add migration framework, indexes, constraints and backup/restore procedure.
- Add API, unit, integration and browser smoke tests.

### Phase 2 — Multi-tenancy
- Introduce workspaces and memberships with owner/admin/tutor roles.
- Add tenant_id/workspace_id to all tenant-owned records and enforce scoped access.
- Migrate the current tutor into a default workspace without losing records.
- Add cross-tenant access tests for every resource family.
- Keep tenant identifiers out of trust decisions unless resolved from authenticated membership.

### Phase 3 — Commercial product
- Subscription plans, entitlements, usage limits and billing lifecycle.
- Onboarding, workspace settings, timezone, branding and support workflows.
- Payment provider production integration with verified provider contract and reconciliation.
- Audit log, export/deletion workflows and data retention policy.
- Terms, privacy notice, cookie/analytics review where applicable, support and incident process.

### Phase 4 — Production operations and scale
- PostgreSQL managed deployment, isolated worker, queues only if needed.
- CI gates, staging, controlled migrations, rollback strategy and release notes.
- Monitoring/alerting, SLOs, backup verification, restore drills and security review.
- Load tests and capacity planning based on observed demand.

## Non-goals until validated
Do not add microservices, Kubernetes, event streaming, complex permissions, AI features or multiple payment providers without a measured requirement. Prefer a modular monolith and the smallest reliable operational footprint.
