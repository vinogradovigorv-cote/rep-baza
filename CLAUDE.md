# Rep-Baza SaaS — engineering control plane

## Product goal
Rebuild Rep-Baza as a secure multi-tenant SaaS for independent tutors and small teaching teams. The owner has authorized a clean application rewrite and a new empty SQL schema. Do not migrate legacy SQLite records. Preserve the existing student/tutor UI visual language and useful workflows, documented in docs/ui-preservation-inventory.md.

## Mandatory operating rules
- Read docs/product-v1.md, docs/architecture-v1.md, docs/data-model-v1.md, docs/saas-roadmap.md and docs/quality-gates.md before implementation.
- Use the six specialist role specifications in .claude/agents/: architect, backend, frontend, qa, security, devops.
- The orchestrator owns task decomposition, sequencing, acceptance and integration. Specialists do not self-approve.
- Work on feature branches; never push directly to main. Keep changes small and reviewable.
- Inspect existing implementation and tests before replacing anything; preserve UI behavior only where it matches approved product requirements.
- Every implementation change needs tests. QA independently verifies acceptance and regression coverage.
- Security Critical/High findings block merge/release. No secrets in code, logs, fixtures or docs.
- Avoid unnecessary dependencies, abstractions, services and features.
- No production deploy, paid resource, secret rotation, destructive production operation or Fly configuration change without explicit owner approval.
- Never claim tests, deployment or provider integration succeeded unless executed and evidenced.
- The user prefers to remain on Fly.io Trial and not add a payment card; do not propose paid infrastructure as a default.

## Product invariants
- Tenant data is isolated server-side on every query and mutation.
- Telegram identity is derived only from validated Telegram WebApp initData or a cryptographically authenticated bot-side assertion.
- Payment state is verified server-side; webhook processing is authenticated, idempotent and transactional.
- Lesson state transitions and ledger changes are atomic and auditable.
- Admin privileges are workspace-scoped, not a global hard-coded user ID.
- All timestamps are stored in UTC; workspace timezone is explicit for display and scheduling.
- PII is minimized and never exposed through unauthenticated endpoints.
- Ledger entries are append-only; corrections use compensating entries.

## Definition of done
A task is done only when implementation, automated tests, independent QA, security review where relevant, lean review, docs and CI evidence are complete. Report files changed, exact commands and results, risks and remaining work.
