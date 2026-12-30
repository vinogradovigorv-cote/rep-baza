# rep-baza
# rep-baza — бот и панель для репетитора

Telegram Mini App + бот: учёт учеников, календарь занятий, баланс, платежи.
Деплой: Fly.io (одна машина). БД: SQLite.

## Стек

| Слой | Что |
|------|-----|
| Backend | FastAPI + Uvicorn (`api/main.py`) |
| БД | SQLite (`/app/db/prod.db`), схема в `db/init.sql` |
| Бот | aiogram 3 (`bot/main.py`, `bot/keyboards.py`) |
| Админка (веб) | `api/static/admin.html` + `admin.js` |
| Кабинет ученика (веб) | `api/static/index.html` + `app.js` |
| Платежи | platega (`/webhook/platega`, `/create_payment`) |
| Хостинг | Fly.io, app `rep-baza`, домен `rep-baza.fly.dev` |

## Схема БД

- `whitelist(phone PK, added_at)` — номера, которым разрешён вход.
- `users(tg_id PK, phone, name, balance, created_at)` — ученики; `balance` = оплаченные занятия в запасе.
- `lessons(id PK, student_tg_id, dt, subject, status, created_at)` — занятия; `status`: `scheduled` / `completed` / `cancelled`.
- `payments(id PK, tg_id, amount, lessons_count, status, platega_order_id, created_at)` — платежи.
- `reminders_sent(lesson_id, kind PK)` — отметки об отправленных напоминаниях.

## Как работает авторегистрация ученика

1. Ученик пишет боту `/start`.
2. Бот показывает кнопку **«📱 Поделиться контактом»** (`request_contact`).
3. Бот нормализует номер (`normalize_phone`) и сверяет с `whitelist`.
4. Если номер в `whitelist` → создаётся запись в `users`, открывается доступ, в меню появляется **«🎓 Личный кабинет»**.
5. Если номера нет → доступ закрыт.

То есть ученик попадает в систему **только если репетитор заранее внёс его телефон в whitelist**.

## Разделение ролей (забор)

- **Репетитор** = `ADMIN_TG_ID` (в секретах Fly). Видит **«📅 Календарь (веб)»** → `/admin.html`.
- **Ученик** = любой, прошедший whitelist. Видит **«🎓 Личный кабинет»** → корень сайта.
- Защита: каждый запрос из Mini App несёт подписанный Telegram `initData`. На бэкенде `verify_init_data()` проверяет HMAC-подпись по `BOT_TOKEN` и достаёт реальный `tg_id`. Middleware `admin_guard` на всех `/admin/*` пропускает только `tg_id == ADMIN_TG_ID`, иначе **403**.
- `tg_id` берётся **только из подписанного initData**, не из URL/параметров — подставить чужой id нельзя.

## Меню бота

**Ученик:** 🎓 Личный кабинет (web_app) · 💳 Оплатить занятие.
**Репетитор:** 📅 Календарь (веб) (web_app → `/admin.html`) · 👥 Ученики · ➕ Добавить номер в whitelist · 💰 Симулировать оплату (mock).

## Админка: что умеет

- Календарь занятий по дням, создание/отмена/закрытие занятия.
- Таблица учеников с колонками: **Проведено** (`completed`-занятия), **Оплачено** (текущий `balance`), **Сумма** (`SUM(payments.amount)`).
- Кнопки в строке ученика: **+занятие** (открывает форму с выбранным учеником), **+1** (начислить занятие), **🗑** (удалить ученика и его занятия; **платежи остаются**).

## Деплой

```bash
git add -A && git commit -m "..." && git push
fly deploy --depot=false        # удалённый билдер
# если удалённый билдер завис: fly deploy --local-only --depot=false (нужен Docker)
