cat > api/scheduler.py <<'PYEOF'
import os, time, socket, aiohttp, sqlite3
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot
from aiogram.client.session.aiohttp import AiohttpSession

BOT = Bot(
    os.getenv("BOT_TOKEN"),
    session=AiohttpSession(connector=aiohttp.TCPConnector(family=socket.AF_INET))
)
ADMIN_ID = int(os.getenv("ADMIN_TG_ID"))

def _db():
    c = sqlite3.connect("/app/db/tutor.db"); c.row_factory = sqlite3.Row; return c

async def _send(tg_id, text):
    try: await BOT.send_message(tg_id, text)
    except Exception: pass

async def tick():
    now = int(time.time()); c = _db()
    for kind, lo, hi in [("1h", 3540, 3660), ("15m", 840, 960)]:
        rows = c.execute(
            "SELECT l.*, u.name FROM lessons l JOIN users u ON l.student_tg_id=u.tg_id "
            "WHERE l.status='scheduled' AND l.dt-? BETWEEN ? AND ?", (now, lo, hi)).fetchall()
        for l in rows:
            if c.execute("SELECT 1 FROM reminders_sent WHERE lesson_id=? AND kind=?",
                         (l["id"], kind)).fetchone(): continue
            when = "через час" if kind == "1h" else "через 15 минут"
            await _send(l["student_tg_id"], f"⏰ Занятие «{l['subject']}» {when}.")
            await _send(ADMIN_ID, f"⏰ {when}: занятие «{l['subject']}» с {l['name']}.")
            c.execute("INSERT OR IGNORE INTO reminders_sent VALUES (?,?)", (l["id"], kind))
    c.commit(); c.close()

def start_scheduler():
    sch = AsyncIOScheduler()
    sch.add_job(tick, "interval", seconds=30)
    sch.start()
PYEOF