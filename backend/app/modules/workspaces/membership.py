import uuid
from datetime import datetime

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
    Uuid,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from backend.app.db.base import Base


class WorkspaceMembership(Base):
    __tablename__ = "workspace_memberships"

    __table_args__ = (
        # Разрешённые роли участников
        CheckConstraint(
            "role IN ('owner', 'admin', 'tutor', 'student')",
            name="ck_membership_role",
        ),

        # Разрешённые статусы участников
        CheckConstraint(
            "status IN ('active', 'suspended')",
            name="ck_membership_status",
        ),

        # В одном workspace может быть только один активный владелец
        Index(
            "uq_workspace_active_owner",
            "workspace_id",
            unique=True,
            postgresql_where=text(
                "role = 'owner' AND status = 'active'"
            ),
            sqlite_where=text(
                "role = 'owner' AND status = 'active'"
            ),
        ),

        # Один пользователь не может дважды состоять в одном workspace
        UniqueConstraint(
            "workspace_id",
            "user_id",
            name="uq_workspace_membership_user",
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

    user_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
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

    workspace: Mapped["Workspace"] = relationship(
        back_populates="memberships",
    )

    user: Mapped["User"] = relationship(
        back_populates="memberships",
    )
