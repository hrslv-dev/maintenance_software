from __future__ import annotations

from datetime import datetime

import sqlalchemy as sq
import sqlalchemy.orm as orm

from app.infrastructure.base.base_model import Base


class UserModel(Base):
    """Tabela ``users``: usuários do sistema com papel ``owner`` ou ``manager``.

    O hash da senha é guardado em ``password_hash``; o algoritmo de hash e a
    autenticação ainda não foram definidos.
    """

    __tablename__ = "users"
    __table_args__ = (
        sq.CheckConstraint("length(btrim(name)) > 0", name="ck_users_name"),
        sq.CheckConstraint("role IN ('owner', 'manager')", name="ck_users_role"),
        sq.UniqueConstraint("email", name="uq_users_email"),
    )

    name: orm.Mapped[str] = orm.mapped_column(sq.String(100), nullable=False)
    email: orm.Mapped[str] = orm.mapped_column(sq.String(255), nullable=False)
    password_hash: orm.Mapped[str] = orm.mapped_column(sq.Text, nullable=False)
    role: orm.Mapped[str] = orm.mapped_column(sq.String(20), nullable=False)
    active: orm.Mapped[bool] = orm.mapped_column(
        sq.Boolean, nullable=False, server_default=sq.true()
    )
    must_change_password: orm.Mapped[bool] = orm.mapped_column(
        sq.Boolean, nullable=False, server_default=sq.true()
    )
    last_login_at: orm.Mapped[datetime | None] = orm.mapped_column(
        sq.DateTime(timezone=True), nullable=True
    )
    created_at: orm.Mapped[datetime] = orm.mapped_column(
        sq.DateTime(timezone=True), nullable=False, server_default=sq.func.now()
    )
