import os, time, sqlite3
from fastapi import FastAPI, Request, HTTPException, Body
from fastapi.responses import JSONResponse
import hmac, hashlib, urllib.parse, json, os
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from platega import create_payment, verify_signature
from scheduler import start_scheduler

app = FastAPI()
DB = "/app/db/tutor.db"

def _db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row; return c

BOT_TOKEN = os.getenv("BOT_TOKEN","")
ADMIN_TG_ID = int(os.getenv("ADMIN_TG_ID","0"))

def verify_init_data(init_data: str) -> int:
    if not init_data: raise HTTPException(403,"no init data")
    pairs = dict(urllib.parse.parse_qsl(init_data, keep_blank_values=True))
    h = pairs.pop("hash", None)
    if not h: raise HTTPException(403,"no hash")
    data_check = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
    secret = hmac.new(BOT_TOKEN.encode(), "WebAppData".encode(), hashlib.sha256).digest()
    calc = hmac.new(secret, data_check.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calc, h): raise HTTPException(403,"bad sign")
    return int(json.loads(pairs["user"])["id"])

@app.middleware("http")
async def admin_guard(request: Request, call_next):
    if request.url.path.startswith("/admin/"):
        try:
            uid = verify_init_data(request.headers.get("X-Telegram-Init-Data",""))
        except HTTPException:
            return JSONResponse({"detail":"no access"}, status_code=403)
        if uid != ADMIN_TG_ID:
            return JSONResponse({"detail":"not admin"}, status_code=403)
    return await call_next(request)

@app.on_event("startup")
async def startup():
    c = _db()
    with open("/app/init.sql") as f: c.executescript(f.read())
    c.close()
    start_scheduler()

@app.get("/check_whitelist")

def normalize_phone(raw):
    digits = ''.join(c for c in str(raw) if c.isdigit())
    if len(digits) == 11 and digits[0] == '8':
        digits = '7' + digits[1:]
    elif len(digits) == 10:
        digits = '7' + digits
    return digits if len(digits) == 11 and digits[0] == '7' else None

async def check_whitelist(phone: str):
    c = _db(); r = c.execute("SELECT 1 FROM whitelist WHERE phone=?", (normalize_phone(phone),)).fetchone(); c.close()
    return {"allowed": r is not None}

class Reg(BaseModel):
    tg_id: int; phone: str; name: str
@app.post("/register")
async def register(d: Reg):
    c = _db()
    c.execute("INSERT OR REPLACE INTO users (tg_id,phone,name,created_at) VALUES (?,?,?,?)",
              (d.tg_id, normalize_phone(d.phone), d.name, int(time.time())))
    c.commit(); c.close(); return {"ok": True}

@app.get("/api/me")
async def me(request: Request):
    tg_id = verify_init_data(request.headers.get("X-Telegram-Init-Data",""))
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
    c = _db(); c.execute("INSERT OR IGNORE INTO whitelist VALUES (?,?)", (normalize_phone(d.phone), int(time.time())))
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


@app.post("/admin/delete-student")
async def delete_student(d: dict = Body(...)):
    c = _db()
    lesson_ids = [r[0] for r in c.execute("SELECT id FROM lessons WHERE student_tg_id=?", (d["tg_id"],)).fetchall()]
    if lesson_ids:
        c.execute("DELETE FROM reminders_sent WHERE lesson_id IN (" + ",".join("?"*len(lesson_ids)) + ")", lesson_ids)
    c.execute("DELETE FROM lessons WHERE student_tg_id=?", (d["tg_id"],))
    phone = c.execute("SELECT phone FROM users WHERE tg_id=?", (d["tg_id"],)).fetchone()
    c.execute("DELETE FROM users WHERE tg_id=?", (d["tg_id"],))
    if phone:
        c.execute("DELETE FROM whitelist WHERE phone=?", (phone[0],))
    c.commit(); c.close()
    return {"ok": True}


@app.get("/admin/students_full")
async def students_full():
    c = _db()
    rows = c.execute("""
      SELECT u.tg_id, u.name, u.phone, u.balance,
        (SELECT COUNT(*) FROM lessons l WHERE l.student_tg_id=u.tg_id AND l.status='completed') AS done,
        (SELECT COALESCE(SUM(amount),0) FROM payments p WHERE p.tg_id=u.tg_id) AS paid_sum
      FROM users u ORDER BY u.name
    """).fetchall()
    c.close()
    return [dict(r) for r in rows]


@app.get("/debug/db")
async def debug_db():
    c = _db()
    users = c.execute("SELECT COUNT(*) FROM users").fetchone()[0]
    whitelist = c.execute("SELECT COUNT(*) FROM whitelist").fetchone()[0]
    lessons = c.execute("SELECT COUNT(*) FROM lessons").fetchone()[0]
    c.close()
    return {"users": users, "whitelist": whitelist, "lessons": lessons}


@app.get("/debug/students_full")
async def debug_students_full():
    c = _db()
    try:
        rows = c.execute("""
          SELECT u.tg_id, u.name, u.phone, u.balance,
            (SELECT COUNT(*) FROM lessons l WHERE l.student_tg_id=u.tg_id AND l.status='completed') AS done,
            (SELECT COALESCE(SUM(amount),0) FROM payments p WHERE p.tg_id=u.tg_id) AS paid_sum
          FROM users u ORDER BY u.name
        """).fetchall()
        c.close()
        return {"count": len(rows), "rows": [dict(r) for r in rows]}
    except Exception as e:
        c.close()
        return {"error": str(e)}


class AddStudent(BaseModel):
    name: str; phone: str

@app.post("/admin/add_student")
async def add_student(d: AddStudent):
    c = _db()
    ph = normalize_phone(d.phone)
    c.execute("INSERT OR IGNORE INTO whitelist VALUES (?,?)", (ph, int(time.time())))
    u = c.execute("SELECT tg_id FROM users WHERE phone=?", (ph,)).fetchone()
    if u:
        c.execute("UPDATE users SET name=? WHERE tg_id=?", (d.name, u["tg_id"]))
        c.commit(); c.close()
        return {"ok": True, "tg_id": u["tg_id"], "note": "имя обновлено"}
    c.commit(); c.close()
    return {"ok": True, "tg_id": None, "note": "добавлен в whitelist, появится после первого /start"}


@app.get("/debug/token")
async def debug_token():
    import os
    t=os.getenv("BOT_TOKEN","")
    return {"len":len(t),"prefix":t[:12]}

# static mounted LAST so API routes match first
app.mount("/", StaticFiles(directory="/app/static", html=True), name="static")
