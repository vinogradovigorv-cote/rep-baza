#!/usr/bin/env bash
set -e
ROOT="$(pwd)"
echo "Создаю проект в $ROOT"

mkdir -p bot/handlers api db

# ============ .env.example ============
cat > .env.example <<'EOF'
BOT_TOKEN=ВСТАВЬ_ТОКЕН_ОТ_BotFather
ADMIN_TG_ID=ТВОЙ_TELEGRAM_ID
WEBAPP_URL=https://ТВОЙ_NGROK_или_домен
PLATEGA_PROJECT_ID=
PLATEGA_SECRET_KEY=
PLATEGA_MOCK=1
NGROK_AUTHTOKEN=
EOF
cp .env.example .env

# ============ .gitignore ============
cat > .gitignore <<'EOF'
.env
db/*.db
__pycache__/
*.pyc
EOF

# ============ docker-compose.yml ============
cat > docker-compose.yml <<'EOF'
version: '3.8'
services:
  api:
    build: ./api
    env_file: .env
    ports:
      - "8000:8000"
    volumes:
      - ./db:/app/db
    restart: unless-stopped

  bot:
    build: ./bot
    env_file: .env
    volumes:
      - ./db:/app/db
    depends_on:
      - api
    restart: unless-stopped

  ngrok:
    image: ngrok/ngrok:latest
    command: ["http", "api:8000"]
    environment:
      - NGROK_AUTHTOKEN=${NGROK_AUTHTOKEN}
    ports:
      - "4040:4040"
    depends_on:
      - api
EOF

# ============ db/init.sql ============
cat > db/init.sql <<'EOF'
CREATE TABLE IF NOT EXISTS whitelist (
    phone TEXT PRIMARY KEY,
    added_at INTEGER
);
CREATE TABLE IF NOT EXISTS users (
    tg_id INTEGER PRIMARY KEY,
    phone TEXT,
    name TEXT,
    balance INTEGER DEFAULT 0,
    created_at INTEGER
);
CREATE TABLE IF NOT EXISTS lessons (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    student_tg_id INTEGER,
    dt INTEGER,
    subject TEXT,
    status TEXT DEFAULT 'scheduled',
    created_at INTEGER
);
CREATE TABLE IF NOT EXISTS payments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tg_id INTEGER,
    amount INTEGER,
    lessons_count INTEGER,
    status TEXT,
    platega_order_id TEXT,
    created_at INTEGER
);
CREATE TABLE IF NOT EXISTS reminders_sent (
    lesson_id INTEGER,
    kind TEXT,
    PRIMARY KEY (lesson_id, kind)
);
EOF

# ============ bot/requirements.txt ============
cat > bot/requirements.txt <<'EOF'
aiogram==3.4.1
aiohttp==3.9.3
EOF

# ============ bot/Dockerfile ============
cat > bot/Dockerfile <<'EOF'
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["python", "main.py"]
EOF

# ============ bot/keyboards.py ============
cat > bot/keyboards.py <<'EOF'
import os
from aiogram.types import WebAppInfo
from aiogram.utils.keyboard import InlineKeyboardBuilder

def contact_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="📱 Поделиться контактом", request_contact=True)
    return kb.as_markup()

def cabinet_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="🎓 Личный кабинет", web_app=WebAppInfo(url=os.getenv("WEBAPP_URL")))
    kb.button(text="💳 Оплатить занятие", callback_data="pay_lesson")
    return kb.as_markup()

def admin_kb():
    kb = InlineKeyboardBuilder()
    kb.button(text="📅 Календарь (веб)", web_app=WebAppInfo(url=os.getenv("WEBAPP_URL") + "/admin.html"))
    kb.button(text="👥 Ученики", callback_data="admin_students")
    kb.button(text="➕ Добавить номер в whitelist", callback_data="admin_add_phone")
    kb.button(text="💰 Симулировать оплату (mock)", callback_data="admin_mock_pay")
    return kb.as_markup()
EOF

# ============ bot/handlers/__init__.py ============
cat > bot/handlers/__init__.py <<'EOF'
EOF

# ============ bot/handlers/student.py ============
cat > bot/handlers/student.py <<'EOF'
import os, aiohttp
from aiogram import Router, F
from aiogram.types import CallbackQuery
from keyboards import cabinet_kb
router = Router()

@router.callback_query(F.data == "pay_lesson")
async def pay_lesson(cb: CallbackQuery):
    async with aiohttp.ClientSession() as s:
        async with s.post(f"{os.getenv('API_URL')}/create_payment",
                          json={"tg_id": cb.from_user.id, "lessons_count": 1}) as r:
            d = await r.json()
    if d.get("url"):
        await cb.message.answer(f"Оплата 1 занятия (1500₽):\n{d['url']}")
    else:
        await cb.message.answer("Не удалось создать платёж.")

@router.message(F.text == "🎓 Кабинет")
async def cabinet_btn(msg):
    await msg.answer("Ваш кабинет:", reply_markup=cabinet_kb())
EOF

# ============ bot/handlers/admin.py ============
cat > bot/handlers/admin.py <<'EOF'
import os, aiohttp
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.filters import Command
from keyboards import admin_kb
router = Router()
ADMIN_ID = int(os.getenv("ADMIN_TG_ID"))
API = os.getenv("API_URL")

@router.message(Command("admin"))
async def admin_cmd(msg: Message):
    if msg.from_user.id != ADMIN_ID:
        return
    await msg.answer("Админ-панель:", reply_markup=admin_kb())

@router.callback_query(F.data == "admin_students")
async def admin_students(cb: CallbackQuery):
    if cb.from_user.id != ADMIN_ID: return
    async with aiohttp.ClientSession() as s:
        async with s.get(f"{API}/admin/students") as r:
            st = await r.json()
    if not st:
        await cb.message.answer("Пока нет учеников."); return
    lines = [f"• {x['name']} | тел {x['phone']} | баланс {x['balance']}" for x in st]
    await cb.message.answer("Ученики:\n" + "\n".join(lines))

@router.callback_query(F.data == "admin_add_phone")
async def ask_phone(cb: CallbackQuery):
    if cb.from_user.id != ADMIN_ID: return
    cb.from_user.id  # noqa
    await cb.message.answer("Отправьте номер в формате +79991234567")
    # ждём ответ следующим сообщением
    await router.message.filter(F.text.regexp(r"^\+?\d{10,15}$"))  # placeholder

@router.message(F.text.regexp(r"^\+?\d{10,15}$"))
async def add_phone(msg: Message):
    if msg.from_user.id != ADMIN_ID: return
    phone = msg.text.replace(" ", "").replace("+", "")
    async with aiohttp.ClientSession() as s:
        async with s.post(f"{API}/admin/add_whitelist", json={"phone": phone}) as r:
            d = await r.json()
    await msg.answer("✅ Добавлен в whitelist" if d.get("ok") else "Ошибка")

@router.callback_query(F.data == "admin_mock_pay")
async def mock_pay(cb: CallbackQuery):
    if cb.from_user.id != ADMIN_ID: return
    await cb.message.answer("Отправьте tg_id ученика, которому начислить 1 занятие:")

@router.message(F.text.regexp(r"^\d{5,}$"))
async def mock_pay_target(msg: Message):
    if msg.from_user.id != ADMIN_ID: return
    async with aiohttp.ClientSession() as s:
        async with s.post(f"{API}/admin/mock_credit", json={"tg_id": int(msg.text)}) as r:
            d = await r.json()
    await msg.answer("Начислено 1 занятие ✅" if d.get("ok") else "Не найдено")
EOF

# ============ bot/main.py ============
cat > bot/main.py <<'EOF'
import asyncio, os, aiohttp
from aiogram import Bot, Dispatcher, F
from aiogram.types import Message
from aiogram.filters import CommandStart
from keyboards import contact_kb, cabinet_kb, admin_kb
from handlers import student, admin

ADMIN_ID = int(os.getenv("ADMIN_TG_ID"))
API = os.getenv("API_URL")
bot = Bot(os.getenv("BOT_TOKEN"))
dp = Dispatcher()

@dp.message(CommandStart())
async def start(msg: Message):
    if msg.from_user.id == ADMIN_ID:
        await msg.answer("Вы — репетитор. Админ-панель:", reply_markup=admin_kb())
    else:
        await msg.answer(
            "Привет! Я кабинет репетитора.\n"
            "Чтобы получить доступ, поделитесь номером телефона — "
            "он должен быть в списке у репетитора.",
            reply_markup=contact_kb()
        )

@dp.message(F.contact)
async def contact(msg: Message):
    phone = msg.contact.phone_number.replace("+", "")
    async with aiohttp.ClientSession() as s:
        async with s.get(f"{API}/check_whitelist?phone={phone}") as r:
            ok = (await r.json()).get("allowed")
        if ok:
            async with s.post(f"{API}/register", json={
                "tg_id": msg.from_user.id, "phone": phone,
                "name": msg.from_user.first_name}) as r:
                await r.json()
            await msg.answer("Доступ открыт 👇", reply_markup=cabinet_kb())
        else:
            await msg.answer("Номер не в списке. Попросите репетитора добавить вас.")

dp.include_router(student.router)
dp.include_router(admin.router)

async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
EOF

# ============ api/requirements.txt ============
cat > api/requirements.txt <<'EOF'
fastapi==0.110.0
uvicorn==0.28.0
apscheduler==3.10.4
aiohttp==3.9.3
python-multipart==0.0.9
aiogram==3.4.1
EOF

# ============ api/Dockerfile ============
cat > api/Dockerfile <<'EOF'
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
COPY static /app/static
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
EOF

# ============ api/platega.py ============
cat > api/platega.py <<'EOF'
import os, time, hmac, hashlib, sqlite3
MOCK = os.getenv("PLATEGA_MOCK", "1") == "1"

def _db():
    c = sqlite3.connect("/app/db/tutor.db"); c.row_factory = sqlite3.Row; return c

async def create_payment(tg_id, amount, lessons_count):
    c = _db()
    order = f"{'mock' if MOCK else 'p'}_{tg_id}_{int(time.time())}"
    c.execute("INSERT INTO payments (tg_id,amount,lessons_count,status,platega_order_id,created_at)"
              " VALUES (?,?,?,?,?,?)", (tg_id, amount, lessons_count, "pending", order, int(time.time())))
    c.commit(); c.close()
    if MOCK:
        return f"https://mock.platega.local/pay?order={order}"
    # боевой вызов (заполнить по докам Platega, payment_system=sbp)
    return f"https://platega.ru/checkout/{order}"

def verify_signature(data: dict) -> bool:
    if MOCK: return True
    secret = os.getenv("PLATEGA_SECRET_KEY", "")
    sign = data.get("sign", "")
    base = "".join(f"{data.get(k,'')}" for k in ["project_id","order_id","amount","status"])
    return hmac.new(secret.encode(), base.encode(), hashlib.sha256).hexdigest() == sign
EOF

# ============ api/scheduler.py ============
cat > api/scheduler.py <<'EOF'
import os, time, sqlite3, asyncio
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from aiogram import Bot

BOT = Bot(os.getenv("BOT_TOKEN"))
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
EOF

# ============ api/main.py ============
cat > api/main.py <<'EOF'
import os, time, sqlite3
from fastapi import FastAPI, Request, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from platega import create_payment, verify_signature
from scheduler import start_scheduler

app = FastAPI()
DB = "/app/db/tutor.db"

def _db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c

@app.on_event("startup")
async def startup():
    c = _db()
    with open("/app/db/init.sql") as f: c.executescript(f.read())
    c.close()
    start_scheduler()

@app.get("/check_whitelist")
async def check_whitelist(phone: str):
    c = _db(); r = c.execute("SELECT 1 FROM whitelist WHERE phone=?", (phone,)).fetchone(); c.close()
    return {"allowed": r is not None}

class Reg(BaseModel):
    tg_id: int; phone: str; name: str
@app.post("/register")
async def register(d: Reg):
    c = _db()
    c.execute("INSERT OR REPLACE INTO users (tg_id,phone,name,created_at) VALUES (?,?,?,?)",
              (d.tg_id, d.phone, d.name, int(time.time())))
    c.commit(); c.close(); return {"ok": True}

@app.get("/api/me")
async def me(tg_id: int):
    c = _db()
    u = c.execute("SELECT * FROM users WHERE tg_id=?", (tg_id,)).fetchone()
    if not u: c.close(); raise HTTPException(403, "no access")
    lessons = c.execute("SELECT * FROM lessons WHERE student_tg_id=? AND dt>? ORDER BY dt",
                        (tg_id, int(time.time()))).fetchall()
    pays = c.execute("SELECT * FROM payments WHERE tg_id=? ORDER BY created_at DESC", (tg_id,)).fetchall()
    c.close()
    return {"user": dict(u), "lessons": [dict(x) for x in lessons], "payments": [dict(x) for x in pays]}

class Pay(BaseModel):
    tg_id: int; lessons_count: int
@app.post("/create_payment")
async def pay(d: Pay):
    url = await create_payment(d.tg_id, d.lessons_count * 1500, d.lessons_count)
    return {"url": url}

@app.post("/webhook/platega")
async def hook(req: Request):
    data = dict(await req.form())
    if not verify_signature(data): raise HTTPException(400, "bad sign")
    c = _db()
    p = c.execute("SELECT * FROM payments WHERE platega_order_id=?", (data.get("order_id"),)).fetchone()
    if not p: c.close(); raise HTTPException(404, "no order")
    if data.get("status") == "success":
        c.execute("UPDATE payments SET status='success' WHERE id=?", (p["id"],))
        c.execute("UPDATE users SET balance=balance+? WHERE tg_id=?", (p["lessons_count"], p["tg_id"]))
        c.commit()
    c.close(); return {"ok": True}

# ---- админ ----
@app.get("/admin/students")
async def students():
    c = _db(); r = c.execute("SELECT * FROM users ORDER BY name").fetchall(); c.close()
    return [dict(x) for x in r]

class Phone(BaseModel):
    phone: str
@app.post("/admin/add_whitelist")
async def add_wl(d: Phone):
    c = _db(); c.execute("INSERT OR IGNORE INTO whitelist VALUES (?,?)", (d.phone, int(time.time())))
    c.commit(); c.close(); return {"ok": True}

class Credit(BaseModel):
    tg_id: int
@app.post("/admin/mock_credit")
async def credit(d: Credit):
    c = _db(); u = c.execute("SELECT 1 FROM users WHERE tg_id=?", (d.tg_id,)).fetchone()
    if u:
        c.execute("UPDATE users SET balance=balance+1 WHERE tg_id=?", (d.tg_id,)); c.commit()
    c.close(); return {"ok": bool(u)}

@app.get("/admin/lessons")
async def admin_lessons(day: str):
    # day = YYYY-MM-DD (локально сервера)
    from datetime import datetime
    d0 = int(datetime.strptime(day, "%Y-%m-%d").timestamp())
    c = _db()
    rows = c.execute(
        "SELECT l.*, u.name FROM lessons l JOIN users u ON l.student_tg_id=u.tg_id "
        "WHERE l.dt>=? AND l.dt<?+86400 ORDER BY l.dt", (d0, d0)).fetchall()
    c.close(); return [dict(x) for x in rows]

class Lesson(BaseModel):
    student_tg_id: int; dt: int; subject: str
@app.post("/admin/create_lesson")
async def mk_lesson(d: Lesson):
    c = _db()
    c.execute("INSERT INTO lessons (student_tg_id,dt,subject,status,created_at) VALUES (?,?,?,'scheduled',?)",
              (d.student_tg_id, d.dt, d.subject, int(time.time())))
    c.commit(); c.close(); return {"ok": True}

@app.post("/admin/lesson_status")
async def set_status(req: Request):
    b = await req.json(); lid = b["id"]; status = b["status"]
    c = _db()
    if status == "completed":
        c.execute("UPDATE users SET balance=MAX(balance-1,0) WHERE tg_id=(SELECT student_tg_id FROM lessons WHERE id=?)", (lid,))
    c.execute("UPDATE lessons SET status=? WHERE id=?", (status, lid))
    c.commit(); c.close(); return {"ok": True}

app.mount("/", StaticFiles(directory="/app/static", html=True), name="static")
EOF

# ============ api/static/style.css ============
cat > api/static/style.css <<'EOF'
:root{--bg:#f5f0e8;--ink:#111;--red:#c41e1e;--line:#111;--card:#fff;}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font-family:'Unbounded',system-ui,sans-serif;padding:18px;max-width:760px;margin:0 auto}
h1{font-weight:900;font-size:34px;line-height:1;letter-spacing:-1px;text-transform:uppercase}
h1 .outline{display:block;-webkit-text-stroke:2px var(--ink);color:transparent}
.tag{color:var(--red);font-weight:700;letter-spacing:2px;font-size:12px;text-transform:uppercase;border-top:3px solid var(--red);padding-top:8px;display:inline-block}
hr{border:0;border-top:2px solid var(--line);margin:18px 0}
.card{border:2px solid var(--line);background:var(--card);padding:14px;margin:10px 0}
.card .big{font-size:22px;font-weight:800}
.btn{display:inline-block;border:2px solid var(--line);background:var(--red);color:#fff;font-weight:800;padding:12px 16px;cursor:pointer;text-decoration:none;font-family:inherit;font-size:14px;text-transform:uppercase}
.btn.ghost{background:transparent;color:var(--ink)}
.btn:hover{filter:brightness(1.1)}
.timer{display:flex;gap:8px;justify-content:center;margin:14px 0}
.timer .u{border:2px solid var(--line);background:var(--ink);color:#fff;min-width:64px;padding:10px 4px;text-align:center;font-variant-numeric:tabular-nums}
.timer .u b{font-size:28px;display:block}
.timer .u span{font-size:10px;letter-spacing:1px}
.row{display:flex;justify-content:space-between;align-items:center;gap:10px}
.muted{color:#7a7268;font-size:13px}
.pill{border:2px solid var(--line);padding:2px 8px;font-size:11px;font-weight:800;text-transform:uppercase}
.scheduled{background:#e9f7d8}.completed{background:#ddd}.cancelled{background:#f7d8d8}
label{display:block;font-size:12px;font-weight:700;text-transform:uppercase;margin:8px 0 4px}
input,select{width:100%;border:2px solid var(--line);background:#fff;padding:10px;font-family:inherit;font-size:14px}
table{width:100%;border-collapse:collapse}
th,td{border:2px solid var(--line);padding:8px;text-align:left;font-size:13px}
th{background:var(--ink);color:#fff;text-transform:uppercase;font-size:11px}
.cal{position:relative;border:2px solid var(--line);background:var(--card);margin-top:10px}
.hour{border-top:1px dashed #c9c2b6;height:60px;position:relative}
.hour .h{position:absolute;left:6px;top:-8px;font-size:11px;color:#7a7268;background:var(--card);padding:0 4px}
.ev{position:absolute;left:60px;right:8px;border:2px solid var(--line);background:#fff;padding:4px 8px;font-size:12px;overflow:hidden}
.ev b{display:block}.ev .x{color:var(--red);cursor:pointer;float:right}
.nav{display:flex;gap:8px;align-items:center;justify-content:space-between;margin:10px 0}
EOF

# ============ api/static/index.html (ученик) ============
cat > api/static/index.html <<'EOF'
<!DOCTYPE html><html><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@400;700;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
</head><body>
<span class="tag">кабинет ученика</span>
<h1>МОИ<span class="outline">ЗАНЯТИЯ</span></h1>
<hr>
<div id="status" class="card"></div>
<div id="timerBlock" style="display:none">
  <p class="muted" style="text-align:center">до ближайшего занятия</p>
  <div class="timer" id="timer"></div>
</div>
<h1 style="font-size:20px;margin-top:18px">РАСПИСАНИЕ</h1>
<div id="lessons"></div>
<h1 style="font-size:20px;margin-top:18px">ПЛАТЕЖИ</h1>
<div id="pays"></div>
<script src="/app.js"></script>
</body></html>
EOF

# ============ api/static/app.js ============
cat > api/static/app.js <<'EOF'
const tg = window.Telegram.WebApp; tg.expand();
const uid = tg.initDataUnsafe?.user?.id;
let nextDt = null, tickId = null;

function fmt(ts){return new Date(ts*1000).toLocaleString('ru-RU',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});}

function renderTimer(){
  const el = document.getElementById('timer');
  const d = new Date(nextDt*1000) - Date.now();
  if(d<=0){el.innerHTML='Занятие сейчас!';clearInterval(tickId);return;}
  const dd=Math.floor(d/86400000),hh=Math.floor(d/3600000)%24,mm=Math.floor(d/60000)%60,ss=Math.floor(d/1000)%60;
  el.innerHTML=[[dd,'дней'],[hh,'часов'],[mm,'мин'],[ss,'сек']]
    .map(([v,l])=>`<div class="u"><b>${String(v).padStart(2,'0')}</b><span>${l}</span></div>`).join('');
}

fetch(`/api/me?tg_id=${uid}`).then(r=>r.json()).then(d=>{
  document.getElementById('status').innerHTML =
    `<div class="row"><span class="big">${d.user.name}</span><span class="pill">баланс: ${d.user.balance}</span></div>`;
  const L=d.lessons;
  document.getElementById('lessons').innerHTML = L.length ? L.map(l=>{
    if(l===L[0] && l.dt*1000>Date.now()) nextDt=l.dt;
    return `<div class="card"><div class="row"><b>${l.subject}</b><span class="pill ${l.status}">${l.status}</span></div>
      <div class="muted">${fmt(l.dt)}</div></div>`;
  }).join('') : '<p class="muted">Нет запланированных занятий.</p>';
  document.getElementById('pays').innerHTML = d.payments.length ? d.payments.map(p=>
    `<div class="card"><div class="row"><span>${p.amount}₽ · ${p.lessons_count} зан.</span><span class="pill ${p.status}">${p.status}</span></div>
     <div class="muted">${fmt(p.created_at)}</div></div>`).join('') : '<p class="muted">Нет платежей.</p>';
  if(nextDt){document.getElementById('timerBlock').style.display='block';renderTimer();tickId=setInterval(renderTimer,1000);}
});
EOF

# ============ api/static/admin.html (репетитор) ============
cat > api/static/admin.html <<'EOF'
<!DOCTYPE html><html><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link href="https://fonts.googleapis.com/css2?family=Unbounded:wght@400;700;900&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/style.css">
<script src="https://telegram.org/js/telegram-web-app.js"></script>
</head><body>
<span class="tag">панель репетитора</span>
<h1>КАЛЕНДАРЬ<span class="outline">ЗАНЯТИЙ</span></h1>
<hr>
<div class="nav">
  <button class="btn ghost" id="prev">←</button>
  <b id="dayLabel"></b>
  <button class="btn ghost" id="next">→</button>
</div>
<div class="cal" id="cal"></div>

<h1 style="font-size:20px;margin-top:24px">НОВОЕ ЗАНЯТИЕ</h1>
<div class="card">
  <label>Ученик</label><select id="stSelect"></select>
  <label>Дата</label><input type="date" id="dDate">
  <label>Время</label><input type="time" id="dTime" value="18:00">
  <label>Предмет</label><input type="text" id="dSub" placeholder="Математика" value="Математика">
  <button class="btn" id="addBtn" style="margin-top:10px">Создать</button>
</div>

<h1 style="font-size:20px;margin-top:24px">УЧЕНИКИ</h1>
<div class="card"><table id="stTable"></table></div>
<script src="/admin.js"></script>
</body></html>
EOF

# ============ api/static/admin.js ============
cat > api/static/admin.js <<'EOF'
const tg = window.Telegram.WebApp; tg.expand();
let day = new Date(); day.setHours(0,0,0,0);
let students = [];

const iso = d => d.toISOString().slice(0,10);
const label = d => d.toLocaleDateString('ru-RU',{weekday:'long',day:'2-digit',month:'long'});

async function loadStudents(){
  students = await (await fetch('/admin/students')).json();
  document.getElementById('stSelect').innerHTML = students.map(s=>`<option value="${s.tg_id}">${s.name} (${s.phone})</option>`).join('');
  document.getElementById('stTable').innerHTML =
    '<tr><th>Имя</th><th>Тел</th><th>Баланс</th><th></th></tr>' +
    students.map(s=>`<tr><td>${s.name}</td><td>${s.phone}</td><td>${s.balance}</td>
      <td><button class="btn ghost" onclick="credit(${s.tg_id})">+1</button></td></tr>`).join('');
}
async function credit(id){await fetch('/admin/mock_credit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({tg_id:id})});loadStudents();}

async function loadCal(){
  document.getElementById('dayLabel').textContent = label(day);
  const rows = await (await fetch('/admin/lessons?day='+iso(day))).json();
  const cal = document.getElementById('cal'); cal.innerHTML='';
  for(let h=8;h<=20;h++){cal.insertAdjacentHTML('beforeend',`<div class="hour"><span class="h">${String(h).padStart(2,'0')}:00</span></div>`);}
  rows.forEach(l=>{
    const d = new Date(l.dt*1000);
    const top = (d.getHours()-8)*60 + d.getMinutes();
    cal.insertAdjacentHTML('beforeend',
      `<div class="ev" style="top:${top}px"><span class="x" onclick="cancel(${l.id})">✕</span>
       <b>${d.toLocaleTimeString('ru-RU',{hour:'2-digit',minute:'2-digit'})} ${l.name}</b>
       ${l.subject} <span class="pill ${l.status}">${l.status}</span>
       ${l.status==='scheduled'?`<button class="btn ghost" onclick="done(${l.id})">✓</button>`:''}</div>`);
  });
}
async function done(id){await post('/admin/lesson_status',{id,status:'completed'});loadCal();loadStudents();}
async function cancel(id){await post('/admin/lesson_status',{id,status:'cancelled'});loadCal();}
async function post(u,b){await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b)});}

document.getElementById('addBtn').onclick = async ()=>{
  const dt = new Date(document.getElementById('dDate').value+'T'+document.getElementById('dTime').value).getTime()/1000;
  await post('/admin/create_lesson',{student_tg_id:+document.getElementById('stSelect').value,dt,subject:document.getElementById('dSub').value});
  loadCal();
};
document.getElementById('prev').onclick=()=>{day.setDate(day.getDate()-1);loadCal();};
document.getElementById('next').onclick=()=>{day.setDate(day.getDate()+1);loadCal();};
document.getElementById('dDate').value = iso(day);

loadStudents(); loadCal();
EOF

# ============ deploy.sh (для VPS) ============
cat > deploy.sh <<'EOF'
#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"
git pull origin main
cp -n .env.example .env || true
echo "Проверь .env (BOT_TOKEN, ADMIN_TG_ID, WEBAPP_URL)"
docker compose up -d --build
docker compose logs -f --tail=50 api bot
EOF
chmod +x deploy.sh init_project.sh 2>/dev/null || true

echo "Готово. Структура:"
find . -type f -not -path './.git/*' | sort