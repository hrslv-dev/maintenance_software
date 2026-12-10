"""Caso de uso de usuários: criação do administrador principal (e, na fase 3, gestores)."""

import sqlalchemy.orm as orm

from app.domain.exceptions import NotFoundError, ProtectedOwnerError

from app.domain.email_rules import normalize_email
from app.domain.exceptions import (
    DuplicateEmailError,
    InvalidUserNameError,
    OwnerAlreadyExistsError,
)
from app.domain.password_rules import validate_new_password
from app.domain.person_name import normalize_person_name
from app.infrastructure.security import generate_temporary_password, hash_password
from app.models.user_model import UserModel
from app.repository.session_repository import SessionRepository
from app.repository.user_repository import UserRepository
from app.services._helpers import unit_of_work


class UserService:
    def __init__(
        self,
        session: orm.Session,
        *,
        user_repository: UserRepository | None = None,
        session_repository: SessionRepository | None = None,
    ) -> None:
        self.session = session
        self.user_repository = user_repository or UserRepository(session)
        self.session_repository = session_repository or SessionRepository(session)

    def list_users(self) -> list[UserModel]:
        """Todas as contas, em ordem alfabética (só o owner acessa; ver a rota)."""
        return self.user_repository.list_ordered_by_name()

    def create_manager(self, name: str, email: str) -> tuple[UserModel, str]:
        """Cria um gestor com senha temporária gerada aqui.

        A senha temporária é devolvida uma única vez. ``must_change_password``
        fica ``true``: o gestor troca a senha no primeiro acesso.
        """
        normalized_name = normalize_person_name(
            name, subject="usuário", error=InvalidUserNameError
        )
        normalized_email = normalize_email(email)
        if self.user_repository.search_by_email(normalized_email) is not None:
            raise DuplicateEmailError("Já existe uma conta com este e-mail.")

        temporary = generate_temporary_password()
        with unit_of_work(self.session):
            user = self.user_repository.add(UserModel(
                name=normalized_name,
                email=normalized_email,
                password_hash=hash_password(temporary),
                role="manager",
                active=True,
                must_change_password=True,
            ))
        return user, temporary

    def reset_password(self, user_id: int) -> tuple[UserModel, str]:
        """Gera nova senha temporária, exige troca no próximo acesso e encerra as sessões.

        A conta do owner não pode ser redefinida por esta rota.
        """
        temporary = generate_temporary_password()
        with unit_of_work(self.session):
            user = self._get_manageable(user_id)
            user.password_hash = hash_password(temporary)
            user.must_change_password = True
            self.session_repository.delete_by_user(user.id)
            self.session.flush()
        return user, temporary

    def set_active(self, user_id: int, active: bool) -> UserModel:
        """Ativa ou desativa uma conta. Desativar encerra as sessões dela."""
        with unit_of_work(self.session):
            user = self._get_manageable(user_id)
            user.active = active
            if not active:
                self.session_repository.delete_by_user(user.id)
            self.session.flush()
        return user

    def _get_manageable(self, user_id: int) -> UserModel:
        user = self.user_repository.search_by_id(user_id)
        if user is None:
            raise NotFoundError("user", user_id)
        if user.role == "owner":
            raise ProtectedOwnerError(
                "A conta do administrador principal não pode ser desativada nem redefinida."
            )
        return user

    def create_owner(
        self, name: str, email: str, password: str | None = None
    ) -> tuple[UserModel, str | None]:
        """Cria o único administrador principal.

        Com ``password``: a senha escolhida pela pessoa, sem troca obrigatória.
        Sem ``password``: gera uma senha temporária, devolvida uma única vez, e
        marca ``must_change_password``. Recusa se já existir um ``owner``.
        """
        normalized_name = normalize_person_name(
            name, subject="usuário", error=InvalidUserNameError
        )
        normalized_email = normalize_email(email)

        if self.user_repository.list_by_role("owner"):
            raise OwnerAlreadyExistsError("Já existe um administrador principal.")
        if self.user_repository.search_by_email(normalized_email):
            raise DuplicateEmailError("Já existe uma conta com este e-mail.")

        if password is None:
            temporary = generate_temporary_password()
            must_change = True
        else:
            validate_new_password(password)
            temporary = None
            must_change = False

        with unit_of_work(self.session):
            user = self.user_repository.add(UserModel(
                name=normalized_name,
                email=normalized_email,
                password_hash=hash_password(temporary or password),
                role="owner",
                active=True,
                must_change_password=must_change,
            ))
        return user, temporary
