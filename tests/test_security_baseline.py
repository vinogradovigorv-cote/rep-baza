def test_api_me_rejects_missing_telegram_auth(client):
    response = client.get("/api/me")

    assert response.status_code == 403


def test_admin_api_rejects_missing_telegram_auth(client):
    response = client.get("/admin/students")

    assert response.status_code == 403
