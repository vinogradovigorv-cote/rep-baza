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
