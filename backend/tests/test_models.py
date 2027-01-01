import pytest

from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import backend.app.db.models  # noqa: F401

from backend.app.db.base import Base
from backend.app.modules.users.models import User
from backend.app.modules.workspaces.models import Workspace
from backend.app.modules.workspaces.membership import WorkspaceMembership


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


def create_user(db, telegram_id):
    user = User(telegram_user_id=telegram_id)
    db.add(user)
    db.flush()
    return user


def create_workspace(db):
    workspace = Workspace(name="Test workspace")
    db.add(workspace)
    db.flush()
    return workspace


def test_user_telegram_id_is_unique(db):
    create_user(db, 10001)

    db.add(User(telegram_user_id=10001))

    with pytest.raises(IntegrityError):
        db.flush()


def test_user_cannot_join_workspace_twice(db):
    user = create_user(db, 10001)
    workspace = create_workspace(db)

    db.add(
        WorkspaceMembership(
            user_id=user.id,
            workspace_id=workspace.id,
            role="owner",
            status="active",
        )
    )
    db.flush()

    db.add(
        WorkspaceMembership(
            user_id=user.id,
            workspace_id=workspace.id,
            role="tutor",
            status="active",
        )
    )

    with pytest.raises(IntegrityError):
        db.flush()


def test_workspace_has_only_one_active_owner(db):
    first_user = create_user(db, 10001)
    second_user = create_user(db, 10002)
    workspace = create_workspace(db)

    db.add(
        WorkspaceMembership(
            user_id=first_user.id,
            workspace_id=workspace.id,
            role="owner",
            status="active",
        )
    )
    db.flush()

    db.add(
        WorkspaceMembership(
            user_id=second_user.id,
            workspace_id=workspace.id,
            role="owner",
            status="active",
        )
    )

    with pytest.raises(IntegrityError):
        db.flush()
