import pytest

from backend.app.db.base import Base
from backend.app.db.session import get_engine


def test_sqlalchemy_base_is_available():
    assert Base.metadata is not None


def test_database_connection_requires_configuration(monkeypatch):
    from backend.app.core import config

    monkeypatch.setattr(config.settings, "database_url", None)
    get_engine.cache_clear()

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        get_engine()

    get_engine.cache_clear()
