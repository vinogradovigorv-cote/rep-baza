import pytest

from sqlalchemy import create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

import backend.app.db.models  # noqa: F401

from backend.app.db.base import Base
from backend.app.modules.users.models import User
from backend.app.modules.workspaces.models import Workspace
from backend.app.modules.workspaces.membership import WorkspaceMembership
from backend.app.modules.students.models import Student, StudentUserLink


@pytest.fixture
def db():
    engine = create_engine("sqlite:///:memory:")

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _):
        cursor = connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)

    with Session(engine) as session:
        yield session

    engine.dispose()


def create_user(db, telegram_id):
    user = User(telegram_user_id=telegram_id)
    db.add(user)
    db.flush()
    return user


def create_workspace(db, name):
    workspace = Workspace(name=name)
    db.add(workspace)
    db.flush()
    return workspace


def create_student(db, workspace):
    student = Student(
        workspace_id=workspace.id,
        full_name="Test Student",
    )
    db.add(student)
    db.flush()
    return student


def add_membership(db, workspace, user):
    membership = WorkspaceMembership(
        workspace_id=workspace.id,
        user_id=user.id,
        role="student",
        status="active",
    )
    db.add(membership)
    db.flush()
    return membership


def test_student_can_be_created(db):
    workspace = create_workspace(db, "Workspace A")

    student = create_student(db, workspace)

    assert student.id is not None
    assert student.workspace_id == workspace.id
    assert student.status == "active"


def test_student_can_be_linked_to_user_in_same_workspace(db):
    workspace = create_workspace(db, "Workspace A")
    user = create_user(db, 20001)
    student = create_student(db, workspace)
    add_membership(db, workspace, user)

    link = StudentUserLink(
        workspace_id=workspace.id,
        student_id=student.id,
        user_id=user.id,
    )
    db.add(link)
    db.flush()

    assert link.id is not None


def test_student_cannot_be_linked_to_user_from_another_workspace(db):
    workspace_a = create_workspace(db, "Workspace A")
    workspace_b = create_workspace(db, "Workspace B")

    user_b = create_user(db, 20002)
    student_a = create_student(db, workspace_a)
    add_membership(db, workspace_b, user_b)

    link = StudentUserLink(
        workspace_id=workspace_a.id,
        student_id=student_a.id,
        user_id=user_b.id,
    )
    db.add(link)

    with pytest.raises(IntegrityError):
        db.flush()


def test_user_cannot_be_linked_to_two_students_in_same_workspace(db):
    workspace = create_workspace(db, "Workspace A")
    user = create_user(db, 20003)

    student_a = create_student(db, workspace)
    student_b = create_student(db, workspace)
    add_membership(db, workspace, user)

    db.add(
        StudentUserLink(
            workspace_id=workspace.id,
            student_id=student_a.id,
            user_id=user.id,
        )
    )
    db.flush()

    db.add(
        StudentUserLink(
            workspace_id=workspace.id,
            student_id=student_b.id,
            user_id=user.id,
        )
    )

    with pytest.raises(IntegrityError):
        db.flush()


def test_student_cannot_be_linked_twice(db):
    workspace = create_workspace(db, "Workspace A")
    user_a = create_user(db, 20004)
    user_b = create_user(db, 20005)

    student = create_student(db, workspace)
    add_membership(db, workspace, user_a)
    add_membership(db, workspace, user_b)

    db.add(
        StudentUserLink(
            workspace_id=workspace.id,
            student_id=student.id,
            user_id=user_a.id,
        )
    )
    db.flush()

    db.add(
        StudentUserLink(
            workspace_id=workspace.id,
            student_id=student.id,
            user_id=user_b.id,
        )
    )

    with pytest.raises(IntegrityError):
        db.flush()
