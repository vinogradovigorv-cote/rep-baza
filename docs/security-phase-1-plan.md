# Phase 1 — security remediation plan

**Branch:** `feature/security-phase-1`  
**Status:** PLANNED — implementation is not yet approved.

## Scope

Close the source-confirmed Critical findings and the two directly related High findings without changing production or introducing new infrastructure.

## Role handoffs

### ARCHITECT — contracts and constraints
- Preserve the existing Telegram bot onboarding flow.
- Treat the bot as a trusted service only after authenticating its API requests with a dedicated shared service credential.
- Derive the Telegram user ID from the trusted bot request for registration/payment; never accept an unauthenticated caller-supplied identity.
- Keep the current SQLite deployment compatible for this remediation; do not introduce a database migration unless tests demonstrate it is required.
- Do not invent Platega request or webhook contracts. The live payment integration remains blocked pending verified provider documentation.

### BACKEND — implementation scope
1. Remove public debug routes that expose PII or token metadata; remove the debug database route unless there is a documented protected operational need.
2. Require service authentication for bot-to-API operations. Update every bot call site in the same change set. Fail closed when the service credential is absent; do not add a fallback to unauthenticated access.
3. Enforce whitelist membership and normalized phone validity inside registration, not only in the bot.
4. Bind payment creation to the authenticated bot caller; validate lesson count and compute price server-side from an explicit server-owned price rule.
5. Process a successful payment callback in one SQLite transaction. Credit balance only when the payment transitions from a non-success state to success. Duplicate success callbacks must be no-ops.
6. Make lesson completion a guarded state transition. Debit balance only on the first transition to completed; repeated completion must not debit again.
7. Make mock payment mode opt-in (default off) and ensure mock success cannot be treated as a production provider signature.

### SECURITY — independent threat review
- Review service credential handling, endpoint coverage, identity binding, whitelist bypasses, webhook replay/idempotency, amount/order binding, secret leakage and debug-route removal.
- Treat Critical/High findings as release blockers.
- Do not infer Platega's real signature algorithm or checkout API without authoritative provider documentation.

### QA — independent verification
- Build tests for unauthenticated access, invalid service credential, non-whitelisted registration, identity spoofing, payment amount/owner spoofing, duplicate webhook callbacks, duplicate lesson completion, and regression of legitimate bot flows.
- Run the exact test commands and report reproducible evidence. No PASS without executed tests.

### DEVOPS — test/release controls
- Add a repeatable test command and CI gate only after the test environment is established.
- Do not change Fly secrets, deployment configuration, production data or deploy from this branch.
- Ensure pushes to this feature branch cannot trigger the existing main/master Fly deploy workflow.

### FRONTEND — out of initial critical scope
- Follow-up review of unsafe `innerHTML` / `insertAdjacentHTML` usage after backend critical fixes; do not mix unrelated UI refactors into the first security patch.

## Acceptance criteria

- No public route returns student PII, bot-token fragments or internal database diagnostics.
- Bot-originated privileged API calls are authenticated; missing/invalid credentials are rejected.
- Registration cannot create or replace a user unless the trusted bot identity is authenticated and the normalized phone is whitelisted.
- Payment creation cannot be used to charge another Telegram user or choose an arbitrary amount/lesson count.
- A payment can credit a user's balance at most once, including under duplicate/concurrent callback delivery.
- A lesson can debit balance at most once when marked completed.
- Tests cover positive, negative, duplicate and concurrency-sensitive cases.
- QA and Security independently review the final diff. Critical/High findings block approval.

## Explicit non-goals / release blockers

- No production deploy, Fly secret mutation, database restore/migration, billing activation or merge to `main` without owner approval.
- No claim that Platega live payments are production-ready; current live checkout URL is a placeholder and must remain disabled until verified.
- No PostgreSQL migration, multi-tenant conversion, scheduler redesign or broad refactor in this patch.
- Do not expose secrets in logs, test output, commits or chat.

## Current evidence and unresolved inputs

- Current bot calls `/register`, `/create_payment`, `/admin/students`, `/admin/add_whitelist` and `/admin/mock_credit` without a service credential.
- Fly currently has no confirmed `API_INTERNAL_TOKEN` secret. The owner must add a newly generated credential only at the later, explicitly approved deployment stage.
- Existing repo does not yet have a confirmed pytest/httpx test baseline. Establish this before implementation.
- Production SQLite backup was verified separately by the owner; this branch must not modify it.
