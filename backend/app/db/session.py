from functools import lru_cache
from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.config import settings


@lru_cache
def get_engine():
    if not settings.database_url:
        raise RuntimeError("REP_BAZA_DATABASE_URL is not configured")

    return create_engine(
        settings.database_url,
        pool_pre_ping=True,
    )


def get_session_factory():
    return sessionmaker(
        bind=get_engine(),
        autoflush=False,
        autocommit=False,
    )


def get_db() -> Generator[Session, None, None]:
    session = get_session_factory()()
    try:
        yield session
    finally:
        session.close()
