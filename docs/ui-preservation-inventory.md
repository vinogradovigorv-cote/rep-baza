# Existing UI preservation inventory

Inspected on feature/saas-v1-architecture:
- api/static/index.html
- api/static/admin.html
- api/static/style.css
- api/static/app.js
- api/static/admin.js

## Visual language to preserve
- Warm off-white background: #f5f0e8.
- Near-black text and borders: #111111.
- Deep red accent: #c41e1e.
- White cards with strong 2px black border and compact padding.
- Unbounded typography, heavy uppercase display headings.
- Large heading with outlined/transparent second line.
- Small red uppercase section tag with red top rule.
- High-contrast rectangular buttons; red primary and outlined ghost action.
- Compact pill status labels.
- Calendar grid with dashed hour separators and outlined lesson blocks.
- Mobile-first, narrow centered content column (currently max-width 760px).

## Existing workflows to retain
### Student cabinet
- Personal schedule and upcoming lesson countdown.
- Current prepaid lesson balance.
- Payment history and status.
- Telegram Mini App entry.

### Tutor panel
- Calendar with day navigation.
- Create lesson by student, date, time and subject.
- Student list with completed lessons and prepaid balance.
- Quick lesson-management actions.

## Required changes
- Remove diagnostic UID/HTTP/error details from production UI.
- Render user-controlled text with textContent/DOM node creation; no API/user values interpolated into HTML.
- Add explicit loading, empty, retry and permission-denied states.
- Improve semantic labels, keyboard navigation, focus visibility and small-screen table behavior.
- Separate view rendering from API calls and state transitions without an unnecessary framework.
- Student must never see staff controls; UI hiding is not authorization.
- Replace legacy mock balance controls with ledger-backed audited actions.
- Calendar uses workspace timezone and handles daylight-saving transitions.
- Limit phone-number visibility to roles with a legitimate need.

## Visual regression checklist
- [ ] Background, accent, ink and typography remain recognizable.
- [ ] Student cabinet retains title/tag/card hierarchy.
- [ ] Tutor panel retains calendar-first navigation and student-management section.
- [ ] Buttons, pills, calendar events and cards retain high-contrast style.
- [ ] Layout works at 320px, 375px, tablet and desktop widths.
- [ ] Long names, subjects and statuses do not overflow.
- [ ] Loading, empty, error and forbidden states use the same visual system.
