# Rep-Baza SaaS — engineering control plane

## Product goal
Evolve the existing tutor assistant into a secure, reliable, multi-tenant SaaS for independent tutors and small teaching teams. Preserve the current product value; do not rewrite blindly.

## Mandatory operating rules
- Read `docs/saas-roadmap.md` and `docs/quality-gates.md` before work.
- Use the six specialist subagents in `.claude/agents/`: architect, backend, frontend, qa, security, devops.
- The orchestrator owns task decomposition, sequencing, acceptance and integration. Specialists do not self-approve.
- Work on feature branches; never push directly to `main`. Keep changes small and reviewable.
- Before modifying code, inspect the current implementation and tests. Do not assume README claims match runtime behavior.
- Every change needs tests. QA must independently verify acceptance criteria and regression coverage.
- Security findings rated Critical/High block release. No secrets in code, logs, fixtures or docs.
- Avoid unnecessary dependencies, abstractions, services and features. Explain why each new mechanism is required.
- Do not run destructive migrations, deploy, rotate secrets, incur costs, or change production data without explicit owner approval.
- Never claim tests, deployment or provider integration succeeded unless actually executed and evidenced.

## Product invariants
- Tenant data is isolated server-side on every query and mutation.
- Telegram identity is derived only from validated Telegram WebApp initData or a trusted bot-side identity flow.
- Payment state is verified server-side and webhook processing is authenticated, idempotent and transactional.
- Lesson state transitions and balance ledger changes are atomic and auditable.
- Admin privileges are tenant-scoped, not a global hard-coded user ID in the SaaS product.
- All timestamps are stored in UTC; tenant timezone is explicit for display and scheduling.
- PII is minimized and never exposed through unauthenticated endpoints.

## Definition of done
A task is done only when implementation, automated tests, QA review, security review where relevant, lean review, docs and CI evidence are complete. Report files changed, commands run, results, risks and remaining work.
