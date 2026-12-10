"""Caso de uso de autenticação: login, sessão, logout e troca de senha.

Regras:
- Credenciais são conferidas ANTES de ``active``: uma conta desativada só
  revela essa situação a quem já sabe a senha.
- A sessão expira em 12 h (limite absoluto) ou após 8 h sem uso.
- Conta desativada perde a sessão: a próxima requisição recebe 401.
- Troca de senha exige a senha atual, rejeita a nova igual à atual (inclusive
  à temporária) e encerra as outras sessões do usuário.

Transação: escritas usam ``unit_of_work``; leituras não fazem commit.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import sqlalchemy.orm as orm

from app.domain.email_rules import normalize_email
from app.domain.exceptions import (
    InactiveUserError,
    InvalidCredentialsError,
    InvalidEmailError,
    SamePasswordError,
    UnauthenticatedError,
    WrongCurrentPasswordError,
)
from app.domain.password_rules import validate_new_password
from app.infrastructure.security import (
    hash_password,
    hash_token,
    new_session_token,
    verify_password,
)
from app.models.session_model import SessionModel
from app.models.user_model import UserModel
from app.repository.session_repository import SessionRepository
from app.repository.user_repository import UserRepository
from app.services._helpers import unit_of_work

SESSION_ABSOLUTE_TIMEOUT = timedelta(hours=12)
SESSION_IDLE_TIMEOUT = timedelta(hours=8)


@dataclass(frozen=True)
class AuthContext:
    """Usuário e sessão de uma requisição já autenticada."""

    user: UserModel
    session_id: int


class AuthService:
    def __init__(
        self,
        session: orm.Session,
        *,
        user_repository: UserRepository | None = None,
        session_repository: SessionRepository | None = None,
        clock: Callable[[], datetime] | None = None,
    ) -> None:
        self.session = session
        self.user_repository = user_repository or UserRepository(session)
        self.session_repository = session_repository or SessionRepository(session)
        self._clock = clock or (lambda: datetime.now(timezone.utc))

    def login(self, email: str, password: str) -> tuple[UserModel, str]:
        """Confere as credenciais e abre uma sessão. Devolve (usuário, token)."""
        try:
            normalized = normalize_email(email)
        except InvalidEmailError:
            # Mesma resposta de senha errada: não revela o formato aceito.
            verify_password(None, password)
            raise InvalidCredentialsError("E-mail ou senha incorretos.") from None

        user = self.user_repository.search_by_email(normalized)
        if not verify_password(user.password_hash if user else None, password):
            raise InvalidCredentialsError("E-mail ou senha incorretos.")
        if not user.active:
            raise InactiveUserError("Sua conta está desativada. Fale com o administrador principal.")

        token = new_session_token()
        now = self._clock()
        with unit_of_work(self.session):
            self.session_repository.add(SessionModel(
                user_id=user.id,
                token_hash=hash_token(token),
                created_at=now,
                last_seen_at=now,
                expires_at=now + SESSION_ABSOLUTE_TIMEOUT,
            ))
            self.user_repository.mark_login(user.id, now)
        return user, token

    def authenticate(self, token: str | None) -> AuthContext:
        """Valida o token do cookie e renova ``last_seen_at``. Sem sessão válida: 401."""
        if not token:
            raise UnauthenticatedError("Entre com sua conta para continuar.")

        row = self.session_repository.search_by_token_hash(hash_token(token))
        if row is None:
            raise UnauthenticatedError("Sua sessão expirou. Entre novamente.")

        now = self._clock()
        expired = row.expires_at <= now or now - row.last_seen_at > SESSION_IDLE_TIMEOUT
        user = self.user_repository.search_by_id(row.user_id)
        if expired or user is None or not user.active:
            with unit_of_work(self.session):
                self.session_repository.delete(row)
            raise UnauthenticatedError("Sua sessão expirou. Entre novamente.")

        with unit_of_work(self.session):
            row.last_seen_at = now
        return AuthContext(user=user, session_id=row.id)

    def logout(self, token: str | None) -> None:
        """Encerra a sessão do token. Sem token ou sessão conhecida, não faz nada."""
        if not token:
            return
        row = self.session_repository.search_by_token_hash(hash_token(token))
        if row is not None:
            with unit_of_work(self.session):
                self.session_repository.delete(row)

    def change_password(
        self, context: AuthContext, current_password: str, new_password: str
    ) -> None:
        """Troca a senha do usuário autenticado e encerra as outras sessões dele."""
        user = context.user
        if not verify_password(user.password_hash, current_password):
            raise WrongCurrentPasswordError("A senha atual não confere.")
        validate_new_password(new_password)
        if verify_password(user.password_hash, new_password):
            raise SamePasswordError("A nova senha não pode ser igual à senha atual.")

        with unit_of_work(self.session):
            self.user_repository.set_password_hash(user.id, hash_password(new_password))
            self.session_repository.delete_by_user(user.id, keep_session_id=context.session_id)
