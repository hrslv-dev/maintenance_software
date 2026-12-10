from datetime import datetime

import sqlalchemy as sq
import sqlalchemy.orm as orm

from app.infrastructure.base.base_repository import GenericRepository
from app.models.session_model import SessionModel


class SessionRepository(GenericRepository[SessionModel]):
    """Consultas da tabela ``sessions``. Sem regra de expiração: ela fica no Service."""

    def __init__(self, session: orm.Session) -> None:
        super().__init__(session, SessionModel)

    def search_by_token_hash(self, token_hash: str) -> SessionModel | None:
        stmt = sq.select(SessionModel).where(SessionModel.token_hash == token_hash)
        return self.session.scalars(stmt).one_or_none()

    def delete_by_user(self, user_id: int, keep_session_id: int | None = None) -> int:
        """Apaga as sessões do usuário, exceto ``keep_session_id``. Devolve quantas."""
        stmt = sq.delete(SessionModel).where(SessionModel.user_id == user_id)
        if keep_session_id is not None:
            stmt = stmt.where(SessionModel.id != keep_session_id)
        result = self.session.execute(stmt)
        self.session.flush()
        return result.rowcount or 0

    def delete_expired(self, now: datetime) -> int:
        stmt = sq.delete(SessionModel).where(SessionModel.expires_at <= now)
        result = self.session.execute(stmt)
        self.session.flush()
        return result.rowcount or 0
