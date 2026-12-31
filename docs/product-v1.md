# Rep-Baza SaaS — Product Definition v1

Status: proposed baseline. Commercial details marked for confirmation require product-owner review.

## Product goal
A Telegram-first SaaS for independent tutors and small teaching teams to manage students, lessons, schedules, prepaid lesson balances, payments and reminders in isolated workspaces. Students get a personal cabinet. A tutor can invite team members without exposing data across workspaces.

The existing application is a prototype. Its business logic and database are not compatibility constraints. Its visual language and useful workflows are the starting point for the new UI.

## Personas and roles
- Workspace owner: creates workspace; controls settings, membership and billing.
- Administrator: manages workspace operations within assigned permissions.
- Tutor: manages assigned students, lessons and attendance.
- Student: sees only their own schedule, balance and payment history.
- Platform operator: internal support role only if operationally required; no implicit tenant-data access.

The initial usable slice may expose only Owner and Student, but the model must support Tutor and Administrator from day one.

## Core workflows
1. Tutor opens the Telegram Mini App, authenticates with Telegram, and creates or enters a workspace.
2. Owner creates a student profile and sends an invitation. The student account is linked only after verified Telegram identity.
3. Tutor creates, edits, cancels and completes lessons; completion is a controlled state transition.
4. Balance changes are recorded as immutable ledger entries, not freely overwritten counters.
5. Student sees only own lessons, balance and payment history.
6. Student initiates payment; server creates and prices the order. A verified provider callback is processed once.
7. A worker sends reminders with retry and deduplication.
8. Owner manages workspace membership and billing settings.

## V1 must-have
- Telegram Mini App authentication with signature and freshness validation.
- Workspace onboarding and server-enforced membership/role checks.
- Student profiles and invitation/linking flow.
- Lesson calendar, creation, rescheduling, cancellation and completion.
- Ledger-backed prepaid lesson balance with auditable adjustments.
- Student cabinet with own lessons, balance and payment history.
- Payment adapter boundary, server-created orders and verified/idempotent webhook handling.
- Durable reminders/jobs with retry and deduplication.
- Workspace timezone and UTC storage.
- Audit events for privileged and financial mutations.
- Responsive mobile UI, loading/empty/error states and accessibility basics.
- Unit, integration, tenant-isolation and browser smoke tests.

## Defer unless validated
Native mobile apps; email/password login; multiple payment providers; microservices; Kubernetes; Redis; event streaming; AI lesson planning; video calls; marketplace; complex custom role builder; advanced analytics.

## Commercial inputs inherited from earlier project discussion
- Preferred provider: Platega.
- Currency: RUB.
- Payment methods: all methods supported and enabled for the merchant account.
- Renewal: manual and automatic were both requested.
- Period: 30 days.

These are product inputs, not verified provider capabilities. Before recurring billing implementation, confirm the Platega merchant contract, API documentation, webhook signing rules and recurring-payment capability. Never simulate a successful live payment.

## Acceptance criteria
- Changing IDs, URLs, request bodies or headers cannot expose or mutate another workspace's records.
- A student can access only their own profile, lessons, ledger and payment records.
- Invalid, expired or tampered Telegram initData is rejected.
- Lesson completion affects the ledger at most once.
- Duplicate or concurrent provider callbacks cannot create duplicate credits.
- Amount and currency are server-determined and checked against verified provider events.
- Failed notifications can retry without duplicating business actions.
- All tenant-owned rows have explicit workspace ownership and database constraints.
- UI preserves the current visual language and uses safe DOM rendering.
- CI applies migrations to clean PostgreSQL and all automated tests pass.

## Open product decisions
1. Signup: self-serve or invite-only? Proposed default: self-serve owner signup through Telegram.
2. Student onboarding: invite link, phone whitelist, or both? Proposed default: tutor-created profile plus one-time invite link.
3. Billing: workspace subscription, prepaid student lesson packages, or both? Confirm whether the prior 30-day cycle applies to SaaS subscription, lesson packages, or both.
4. Automatic renewal: confirm exact Platega support before promising it.
5. Pricing and plan limits: not specified; keep configurable.
6. Timezone: suggest creator's timezone during onboarding, but require owner confirmation.
