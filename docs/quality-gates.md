# Engineering workflow and release gates

## Roles
- Orchestrator: owns scope, dependency graph, branch strategy, decisions and final acceptance.
- Architect: requirements, domain model, API contracts, migration design and lean review.
- Backend: API, persistence, auth integration, payments, jobs and backend tests.
- Frontend: student/admin UI, accessibility, safe rendering and browser tests.
- QA: independent test design, regression, negative-path and acceptance verification.
- Security: threat model, authorization, data exposure, secrets, payment and dependency review.
- DevOps: CI, containers, environments, observability, backups and release/rollback.

## Workflow states
NEW → PLANNED → IN_PROGRESS → DEV_DONE → QA_REVIEW → SECURITY_REVIEW (when relevant) → LEAN_REVIEW → APPROVED → INTEGRATED → RELEASED.
Any failed gate returns to FIX_REQUIRED with reproducible evidence.

## Mandatory gates
1. Requirements: acceptance criteria and explicit non-goals exist.
2. Architecture: contracts, data ownership, migration and compatibility reviewed.
3. Developer tests: unit/integration tests cover changed behavior.
4. QA: independently runs tests and adds negative/regression cases; developer cannot self-assign PASS.
5. Security: auth, tenant isolation, PII, injection/XSS, secrets and payment paths reviewed.
6. Lean: remove dead code, duplicate logic, unnecessary dependencies and unneeded abstractions.
7. CI: formatting/lint, type checks where configured, tests and build pass.
8. Release: migration/backup/rollback plan, configuration checklist and owner approval.

## Severity
- Critical: unauthenticated account/data compromise, cross-tenant exposure, payment fraud, secret compromise. Blocks merge/release.
- High: privilege escalation, exploitable injection/XSS, material data loss or duplicate financial credit. Blocks merge/release.
- Medium: bounded security/availability or correctness issue. Must have owner and fix milestone.
- Low: minor defect or maintainability concern. Track and prioritize.

## Handoff format
- Task / branch / commit
- Scope and files changed
- Acceptance criteria covered
- Tests run (exact commands and results)
- Security and data-migration impact
- Known limitations / follow-up
- Recommendation: PASS or FIX_REQUIRED with evidence

## Rules
- Do not claim a test passed if it was not run.
- Do not approve your own implementation.
- No production deploy, destructive migration, billing change or secret rotation without owner approval.
- A green CI is necessary but not sufficient for release.
