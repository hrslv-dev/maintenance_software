"""AuthService e UserService.create_owner, contra o PostgreSQL descartável."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest
import sqlalchemy as sq

from app.domain.exceptions import (
    DuplicateEmailError,
    InactiveUserError,
    InvalidCredentialsError,
    OwnerAlreadyExistsError,
    SamePasswordError,
    UnauthenticatedError,
    WeakPasswordError,
    WrongCurrentPasswordError,
)
from app.infrastructure.security import hash_password, verify_password
from app.models import SessionModel, UserModel
from app.services.auth_service import SESSION_IDLE_TIMEOUT, AuthService
from app.services.user_service import UserService
from tests.integration.conftest import MISSING_ID

NOW = datetime(2026, 12, 10, 12, tzinfo=timezone.utc)


class Clock:
    def __init__(self, when: datetime = NOW) -> None:
        self.when = when

    def __call__(self) -> datetime:
        return self.when


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture
def accounts(session):
    """Um gestor com senha definida, um gestor com troca pendente e um desativado."""
    owner = UserModel(name="Roberto Almeida", email="admin@x.com", password_hash=hash_password("Admin2026"),
                      role="owner", must_change_password=False)
    manager = UserModel(name="Maria Souza", email="maria@x.com", password_hash=hash_password("Gestor2026"),
                        role="manager", must_change_password=False)
    temp = UserModel(name="Carla Mendes", email="carla@x.com", password_hash=hash_password("Temp4821"),
                     role="manager", must_change_password=True)
    inactive = UserModel(name="Paulo Reis", email="paulo@x.com", password_hash=hash_password("Gestor2026"),
                         role="manager", active=False)
    session.add_all([owner, manager, temp, inactive])
    session.flush()
    return SimpleNamespace(owner=owner.id, manager=manager.id, temp=temp.id, inactive=inactive.id)


def service(session, clock):
    return AuthService(session, clock=clock)


# ----------------------------------------------------------------- login


def test_login_opens_session_and_marks_last_login(session, clock, accounts):
    user, token = service(session, clock).login("  MARIA@x.com ", "Gestor2026")
    assert user.id == accounts.manager and token
    session.expire_all()
    assert session.get(UserModel, accounts.manager).last_login_at == NOW
    stored = session.scalars(sq.select(SessionModel)).all()
    assert any(s.token_hash != token for s in stored)  # só o hash é gravado


@pytest.mark.parametrize("email, password", [("maria@x.com", "errada1"), ("nao@x.com", "Gestor2026")])
def test_wrong_password_and_unknown_email_give_the_same_error(session, clock, accounts, email, password):
    with pytest.raises(InvalidCredentialsError) as error:
        service(session, clock).login(email, password)
    assert error.value.code == "invalid_credentials"


def test_login_with_malformed_email_is_invalid_credentials(session, clock, accounts):
    with pytest.raises(InvalidCredentialsError):
        service(session, clock).login("não é e-mail", "Gestor2026")


def test_inactive_account_is_refused_only_after_password_matches(session, clock, accounts):
    with pytest.raises(InvalidCredentialsError):
        service(session, clock).login("paulo@x.com", "senha-errada")
    with pytest.raises(InactiveUserError):
        service(session, clock).login("paulo@x.com", "Gestor2026")


def test_login_with_pending_password_change_is_accepted(session, clock, accounts):
    user, _ = service(session, clock).login("carla@x.com", "Temp4821")
    assert user.must_change_password is True


# ---------------------------------------------------------- authenticate


def test_authenticate_returns_user_and_renews_last_seen(session, clock, accounts):
    auth = service(session, clock)
    _, token = auth.login("maria@x.com", "Gestor2026")
    clock.when = NOW + timedelta(hours=7)
    context = auth.authenticate(token)
    assert context.user.id == accounts.manager
    session.expire_all()
    assert session.get(SessionModel, context.session_id).last_seen_at == clock.when


def test_session_expires_after_8_hours_idle(session, clock, accounts):
    auth = service(session, clock)
    _, token = auth.login("maria@x.com", "Gestor2026")
    clock.when = NOW + SESSION_IDLE_TIMEOUT + timedelta(minutes=1)
    with pytest.raises(UnauthenticatedError):
        auth.authenticate(token)


def test_session_expires_after_12_hours_even_if_active(session, clock, accounts):
    auth = service(session, clock)
    _, token = auth.login("maria@x.com", "Gestor2026")
    for hour in range(1, 12):  # uso contínuo, sem passar 8 h sem uso
        clock.when = NOW + timedelta(hours=hour)
        auth.authenticate(token)
    clock.when = NOW + timedelta(hours=12, minutes=1)
    with pytest.raises(UnauthenticatedError):
        auth.authenticate(token)


def test_missing_or_unknown_token_is_unauthenticated(session, clock, accounts):
    auth = service(session, clock)
    for token in (None, "", "token-inventado"):
        with pytest.raises(UnauthenticatedError):
            auth.authenticate(token)


def test_deactivated_user_loses_the_session(session, clock, accounts):
    auth = service(session, clock)
    _, token = auth.login("maria@x.com", "Gestor2026")
    session.get(UserModel, accounts.manager).active = False
    session.flush()
    with pytest.raises(UnauthenticatedError):
        auth.authenticate(token)


# ---------------------------------------------------------------- logout


def test_logout_ends_the_session_and_is_idempotent(session, clock, accounts):
    auth = service(session, clock)
    _, token = auth.login("maria@x.com", "Gestor2026")
    auth.logout(token)
    auth.logout(token)
    auth.logout(None)
    with pytest.raises(UnauthenticatedError):
        auth.authenticate(token)


# ------------------------------------------------------- change_password


def test_change_password_clears_flag_and_keeps_only_current_session(session, clock, accounts):
    auth = service(session, clock)
    _, token_a = auth.login("carla@x.com", "Temp4821")
    _, token_b = auth.login("carla@x.com", "Temp4821")
    context = auth.authenticate(token_a)

    auth.change_password(context, "Temp4821", "Nova2026x")

    session.expire_all()
    user = session.get(UserModel, accounts.temp)
    assert user.must_change_password is False
    assert verify_password(user.password_hash, "Nova2026x")
    assert auth.authenticate(token_a).user.id == accounts.temp
    with pytest.raises(UnauthenticatedError):
        auth.authenticate(token_b)


def test_change_password_checks_current_password_first(session, clock, accounts):
    auth = service(session, clock)
    _, token = auth.login("maria@x.com", "Gestor2026")
    with pytest.raises(WrongCurrentPasswordError):
        auth.change_password(auth.authenticate(token), "errada1", "Nova2026x")


def test_change_password_refuses_same_as_current_or_temporary(session, clock, accounts):
    auth = service(session, clock)
    _, token = auth.login("carla@x.com", "Temp4821")
    with pytest.raises(SamePasswordError):
        auth.change_password(auth.authenticate(token), "Temp4821", "Temp4821")


def test_change_password_enforces_strength(session, clock, accounts):
    auth = service(session, clock)
    _, token = auth.login("carla@x.com", "Temp4821")
    with pytest.raises(WeakPasswordError):
        auth.change_password(auth.authenticate(token), "Temp4821", "fraca")


# ------------------------------------------------------- owner creation


def test_create_owner_with_temporary_password_requires_change(session, clock):
    user, temporary = UserService(session).create_owner("Ana Silva", "Dono@X.com")
    assert user.role == "owner" and user.must_change_password is True
    assert user.email == "dono@x.com" and temporary
    assert verify_password(user.password_hash, temporary)


def test_create_owner_with_chosen_password_does_not_require_change(session, clock):
    user, temporary = UserService(session).create_owner("Ana Silva", "dono@x.com", "Escolhida1")
    assert user.must_change_password is False and temporary is None


def test_only_one_owner_can_exist(session, clock, accounts):
    with pytest.raises(OwnerAlreadyExistsError):
        UserService(session).create_owner("Outro Dono", "outro@x.com", "Escolhida1")


def test_create_owner_refuses_duplicate_email_without_owner(session, clock, accounts):
    session.get(UserModel, accounts.owner).role = "manager"
    session.flush()
    with pytest.raises(DuplicateEmailError):
        UserService(session).create_owner("Ana Silva", "MARIA@x.com", "Escolhida1")


def test_unknown_session_id_is_not_found_by_repository(session):
    from app.repository.session_repository import SessionRepository

    assert SessionRepository(session).search_by_id(MISSING_ID) is None
