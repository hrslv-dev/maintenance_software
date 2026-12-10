from __future__ import annotations

from datetime import datetime

import sqlalchemy as sq
import sqlalchemy.orm as orm

from app.infrastructure.base.base_model import Base


class SessionModel(Base):
    """Tabela ``sessions``: sessões do gestor. Guarda só o hash do token.

    ``expires_at`` é o limite absoluto (12 h após a criação). A inatividade
    (8 h sem uso) é checada pelo ``AuthService`` a partir de ``last_seen_at``.
    """

    __tablename__ = "sessions"
    __table_args__ = (
        sq.UniqueConstraint("token_hash", name="uq_sessions_token_hash"),
        sq.CheckConstraint("expires_at > created_at", name="ck_sessions_expires_after_created"),
        sq.Index("idx_sessions_user", "user_id"),
    )

    user_id: orm.Mapped[int] = orm.mapped_column(
        sq.ForeignKey("users.id", name="fk_sessions_user", ondelete="CASCADE"),
        nullable=False,
    )
    token_hash: orm.Mapped[str] = orm.mapped_column(sq.String(64), nullable=False)
    created_at: orm.Mapped[datetime] = orm.mapped_column(
        sq.DateTime(timezone=True), nullable=False, server_default=sq.func.now()
    )
    last_seen_at: orm.Mapped[datetime] = orm.mapped_column(
        sq.DateTime(timezone=True), nullable=False, server_default=sq.func.now()
    )
    expires_at: orm.Mapped[datetime] = orm.mapped_column(
        sq.DateTime(timezone=True), nullable=False
    )
