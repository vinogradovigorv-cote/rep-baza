import importlib
import sqlite3
import sys
import types
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[1]
API_DIR = ROOT / "api"


@pytest.fixture
def api_app(tmp_path, monkeypatch):
    monkeypatch.syspath_prepend(str(API_DIR))

    # Только тестовые значения, никаких production secrets.
    monkeypatch.setenv("BOT_TOKEN", "test-token-not-real")
    monkeypatch.setenv("ADMIN_TG_ID", "424242")

    # Не импортируем и не запускаем настоящий scheduler.
    scheduler_stub = types.ModuleType("scheduler")
    scheduler_stub.start_scheduler = lambda: None
    monkeypatch.setitem(sys.modules, "scheduler", scheduler_stub)

    # Не требуем локального /app/static.
    import fastapi.staticfiles

    class StaticFilesStub:
        def __init__(self, *args, **kwargs):
            pass

        async def __call__(self, scope, receive, send):
            from starlette.responses import Response
            await Response(status_code=404)(scope, receive, send)

    monkeypatch.setattr(
        fastapi.staticfiles, "StaticFiles", StaticFilesStub
    )

    # Загружаем модули заново для изоляции тестов.
    for name in ("main", "platega"):
        sys.modules.pop(name, None)

    api = importlib.import_module("main")

    # Отдельная временная SQLite база для каждого теста.
    db_path = tmp_path / "test.sqlite3"

    with sqlite3.connect(db_path) as conn:
        schema = (ROOT / "db" / "init.sql").read_text(
            encoding="utf-8"
        )
        conn.executescript(schema)

    def test_db():
        conn = sqlite3.connect(db_path)
        conn.row_factory = sqlite3.Row
        return conn

    monkeypatch.setattr(api, "_db", test_db)

    platega = importlib.import_module("platega")
    monkeypatch.setattr(platega, "_db", test_db)

    return api


@pytest.fixture
def client(api_app):
    # Не используем context manager: он запускает production startup hook.
    test_client = TestClient(api_app.app)
    yield test_client
    test_client.close()
