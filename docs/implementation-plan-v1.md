# Implementation plan v1

This plan is the execution sequence for the clean-slate rebuild. Each task is a small PR/commit with tests. No production deployment is part of these tasks.

## Gate 0 — Architecture sign-off
- [ ] Product scope and open decisions reviewed.
- [ ] ARCHITECT confirms domain boundaries and API contracts.
- [ ] SECURITY reviews Telegram identity, bot trust boundary, tenant isolation and payment invariants.
- [ ] QA confirms acceptance criteria are testable.
- [ ] DEVOPS confirms a no-new-cost local/CI path and documents Fly Trial constraints.

## Gate 1 — Repository foundation
- [ ] Replace legacy app bootstrap with a documented package layout while retaining UI assets unchanged initially.
- [ ] Add pinned runtime and development dependencies.
- [ ] Add environment-based settings with fail-fast validation and safe example file.
- [ ] Add Ruff configuration and pytest configuration.
- [ ] Add CI for lint, unit tests and clean-database migration tests.
- [ ] Add health/live and health/ready endpoints.
- Acceptance: clean checkout installs reproducibly; CI runs without secrets; no legacy DB is created or imported.

## Gate 2 — Persistence foundation
- [ ] Add SQLAlchemy 2.x declarative models for users, workspaces, memberships, students, assignments, lessons, ledger, payment orders, provider events, jobs and audit events.
- [ ] Add Alembic and an initial empty-schema migration.
- [ ] Add workspace-aware foreign keys, uniqueness, check constraints and indexes.
- [ ] Add transaction/session dependency and repository/service boundaries.
- Acceptance: alembic upgrade head works against a clean PostgreSQL database; rollback/upgrade behavior is documented; no SQLite migration exists.

## Gate 3 — Identity and tenancy
- [ ] Implement Telegram initData parser with duplicate-key rejection, HMAC verification, auth_date freshness and constant-time compare.
- [ ] Exchange verified initData for short-lived access token.
- [ ] Implement current-user principal and workspace membership resolution.
- [ ] Implement fixed role/capability policy for owner, admin, tutor and student.
- [ ] Implement bot service authentication and short-lived actor assertion with replay protection.
- [ ] Add cross-tenant and IDOR tests for every service.
- Acceptance: missing, malformed, tampered, expired and replayed internal bot assertions are rejected; changing workspace/resource IDs never crosses tenant boundary.

## Gate 4 — First vertical product slice
- [ ] Workspace creation and owner membership.
- [ ] Create/list/update student profiles and one-time invitation.
- [ ] Lesson create/list/reschedule/cancel/complete.
- [ ] Ledger-derived student balance and idempotent lesson debit.
- [ ] Student self-service cabinet API.
- [ ] Port existing visual style and student/tutor workflows to the new API.
- Acceptance: owner can create a student and lesson; student sees only their own cabinet; lesson completion debits exactly once; visual regression checklist passes.

## Gate 5 — Payments and background jobs
- [ ] Confirm Platega merchant API and webhook contract before live integration.
- [ ] Implement payment order creation with server-owned amount/currency and idempotency.
- [ ] Verify webhook signatures and provider event identity; transactionally update order and ledger.
- [ ] Add durable reminder jobs and worker claim/retry/deduplication.
- [ ] Confirm subscription vs lesson-package billing and meaning of 30-day renewal.
- Acceptance: duplicate/concurrent callbacks never double-credit; retries never duplicate reminders; no mock success path can be mistaken for live payment.

## Gate 6 — Release readiness
- [ ] Independent QA pass.
- [ ] Independent Security review with no Critical/High findings.
- [ ] Lean review.
- [ ] CI green, container build verified, health checks verified.
- [ ] Runtime secrets/configuration checklist and rollback plan.
- [ ] Owner approves the exact release and any infrastructure/cost changes.
- Acceptance: release candidate is reproducible and deployable without destructive startup behavior.

## Parallelism rules
- ARCHITECT owns contracts; BACKEND owns persistence/API implementation; FRONTEND owns UI; QA and SECURITY review independently; DEVOPS owns CI/runtime.
- Do not let two roles edit the same file concurrently.
- Frontend must not invent endpoints. Backend publishes the contract first.
- QA and SECURITY do not approve their own implementation.
