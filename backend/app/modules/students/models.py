import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    ForeignKeyConstraint,
    String,
    UniqueConstraint,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from backend.app.db.base import Base


class Student(Base):
    __tablename__ = "students"

    __table_args__ = (
        CheckConstraint(
            "status IN ('active', 'archived')",
            name="ck_student_status",
        ),
        UniqueConstraint(
            "workspace_id",
            "id",
            name="uq_student_workspace_id",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    full_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    phone: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    notes: Mapped[str | None] = mapped_column(
        String(2000),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="active",
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )


class StudentUserLink(Base):
    __tablename__ = "student_user_links"

    __table_args__ = (
        # Карточка ученика может быть привязана только к одному пользователю
        UniqueConstraint(
            "workspace_id",
            "student_id",
            name="uq_student_user_link_student",
        ),

        # Один Telegram-пользователь не может быть привязан
        # к нескольким карточкам учеников в одном workspace
        UniqueConstraint(
            "workspace_id",
            "user_id",
            name="uq_student_user_link_user",
        ),

        # Карточка ученика обязательно принадлежит тому же workspace
        ForeignKeyConstraint(
            ["workspace_id", "student_id"],
            ["students.workspace_id", "students.id"],
            ondelete="CASCADE",
            name="fk_student_link_student_workspace",
        ),

        # Привязанный Telegram-пользователь должен состоять
        # в этом же workspace
        ForeignKeyConstraint(
            ["workspace_id", "user_id"],
            [
                "workspace_memberships.workspace_id",
                "workspace_memberships.user_id",
            ],
            ondelete="CASCADE",
            name="fk_student_link_membership_workspace",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    workspace_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        nullable=False,
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
