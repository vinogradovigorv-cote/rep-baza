import sqlite3


def test_create_payment_accepts_arbitrary_user(client, api_app, monkeypatch):
    captured = {}

    async def fake_create_payment(tg_id, amount, lessons_count):
        captured["tg_id"] = tg_id
        captured["amount"] = amount
        captured["lessons_count"] = lessons_count
        return "https://example.test/payment"

    monkeypatch.setattr(api_app, "create_payment", fake_create_payment)

    response = client.post(
        "/create_payment",
        json={"tg_id": 999999999, "lessons_count": 2},
    )

    assert response.status_code == 200
    assert captured["tg_id"] == 999999999
    assert captured["amount"] == 3000
    assert captured["lessons_count"] == 2


def test_repeated_success_webhook_credits_balance_twice(
    client, api_app, tmp_path, monkeypatch
):
    db_path = tmp_path / "test.sqlite3"

    def test_db():
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        return conn

    monkeypatch.setattr(api_app, "_db", test_db)

    import platega
    monkeypatch.setattr(platega, "verify_signature", lambda data: True)

    with test_db() as conn:
        conn.execute(
            "INSERT INTO users (tg_id, phone, name, balance, created_at) "
            "VALUES (12345, '79990000000', 'Test', 0, 1)"
        )
        conn.execute(
            "INSERT INTO payments "
            "(tg_id, amount, lessons_count, status, platega_order_id, created_at) "
            "VALUES (12345, 3000, 2, 'pending', 'test-order', 1)"
        )

    payload = {
        "order_id": "test-order",
        "status": "success",
    }

    first = client.post("/webhook/platega", data=payload)
    second = client.post("/webhook/platega", data=payload)

    assert first.status_code == 200
    assert second.status_code == 200

    with test_db() as conn:
        balance = conn.execute(
            "SELECT balance FROM users WHERE tg_id=12345"
        ).fetchone()["balance"]

    assert balance == 4
