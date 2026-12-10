from datetime import datetime

import sqlalchemy as sq
import sqlalchemy.orm as orm

from app.infrastructure.base.base_repository import GenericRepository
from app.models.user_model import UserModel


class UserRepository(GenericRepository[UserModel]):
    """Consultas e atualizações da tabela ``users``.

    Não faz commit nem valida regras: a normalização do e-mail (minúsculas) e
    as demais regras ficam no Service. Os ``UNIQUE`` e ``CHECK`` do banco
    recusam valores inválidos na escrita.
    """

    def __init__(self, session: orm.Session) -> None:
        super().__init__(session, UserModel)

    def list_ordered_by_name(self) -> list[UserModel]:
        """Todas as contas em ordem alfabética (``id`` desempata nomes iguais)."""
        stmt = sq.select(UserModel).order_by(UserModel.name, UserModel.id)
        return list(self.session.scalars(stmt).all())

    def search_by_email(self, email: str) -> UserModel | None:
        """Busca o usuário pelo e-mail exato ou retorna ``None``.

        A comparação diferencia maiúsculas e minúsculas. ``email`` é único, então
        há no máximo um resultado.
        """
        stmt = sq.select(UserModel).where(UserModel.email == email)
        return self.session.scalars(stmt).one_or_none()

    def list_by_active(self, active: bool) -> list[UserModel]:
        """Lista os usuários com ``active`` igual ao informado, em ordem alfabética."""
        stmt = (
            sq.select(UserModel)
            .where(UserModel.active.is_(active))
            .order_by(UserModel.name, UserModel.id)
        )
        return list(self.session.scalars(stmt).all())

    def list_by_role(self, role: str) -> list[UserModel]:
        """Lista os usuários com o papel informado, em ordem alfabética."""
        stmt = (
            sq.select(UserModel)
            .where(UserModel.role == role)
            .order_by(UserModel.name, UserModel.id)
        )
        return list(self.session.scalars(stmt).all())

    def mark_login(self, user_id: int, when: datetime) -> UserModel | None:
        """Grava ``last_login_at``; retorna ``None`` se o usuário não existir."""
        return self.update_by_id(user_id, last_login_at=when)

    def set_active(self, user_id: int, active: bool) -> UserModel | None:
        """Ativa ou desativa o usuário; retorna ``None`` se não existir."""
        return self.update_by_id(user_id, active=active)

    def set_password_hash(self, user_id: int, password_hash: str) -> UserModel | None:
        """Grava o novo hash e zera ``must_change_password``.

        Retorna ``None`` se o usuário não existir.
        """
        return self.update_by_id(
            user_id, password_hash=password_hash, must_change_password=False
        )
