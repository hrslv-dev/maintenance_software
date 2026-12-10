"""Caso de uso de usuários: criação do administrador principal (e, na fase 3, gestores)."""

import sqlalchemy.orm as orm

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
from app.repository.user_repository import UserRepository
from app.services._helpers import unit_of_work


class UserService:
    def __init__(self, session: orm.Session, *, user_repository: UserRepository | None = None) -> None:
        self.session = session
        self.user_repository = user_repository or UserRepository(session)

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
