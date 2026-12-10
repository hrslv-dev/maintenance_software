"""Rotas ``/auth/*``: cookie de sessão, códigos de erro e troca de senha."""

import os
from types import SimpleNamespace
from unittest import mock

import pytest

from app.api.dependencies import get_ready_auth
from app.domain.exceptions import PasswordChangeRequiredError
from app.infrastructure.security import hash_password
from app.models import UserModel
from app.services.auth_service import AuthContext


@pytest.fixture
def accounts(session):
    manager = UserModel(name="Maria Souza", email="maria@x.com", password_hash=hash_password("Gestor2026"),
                        role="manager", must_change_password=False)
    temp = UserModel(name="Carla Mendes", email="carla@x.com", password_hash=hash_password("Temp4821"),
                     role="manager", must_change_password=True)
    inactive = UserModel(name="Paulo Reis", email="paulo@x.com", password_hash=hash_password("Gestor2026"),
                         role="manager", active=False)
    session.add_all([manager, temp, inactive])
    session.flush()
    return SimpleNamespace(manager=manager.id, temp=temp.id)


def cookie_of(response) -> str:
    """Valor do cookie ``cmms_session`` a partir do ``Set-Cookie`` da resposta."""
    assert response.set_cookies, "a resposta não gravou cookie"
    return response.set_cookies[0].split(";", 1)[0]


def login(api, email, password):
    response = api("POST", "/auth/login", {"email": email, "password": password})
    assert response.status == 200, response.body
    return response, cookie_of(response)


def test_login_sets_http_only_strict_cookie_and_returns_user_without_hash(api, accounts):
    response, _ = login(api, "maria@x.com", "Gestor2026")
    assert response.body == {"id": accounts.manager, "name": "Maria Souza", "email": "maria@x.com",
                             "role": "manager", "must_change_password": False}
    cookie = response.set_cookies[0].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/" in cookie
    assert "secure" not in cookie  # padrão local (HTTP)


def test_cookie_is_secure_when_enabled_by_environment(api, accounts):
    with mock.patch.dict(os.environ, {"SESSION_COOKIE_SECURE": "true"}):
        response = api("POST", "/auth/login", {"email": "maria@x.com", "password": "Gestor2026"})
    assert "secure" in response.set_cookies[0].lower()


def test_wrong_password_returns_401_with_error_contract(api, accounts):
    response = api("POST", "/auth/login", {"email": "maria@x.com", "password": "errada1"})
    assert response.status == 401
    assert set(response.body) == {"code", "message", "details"}
    assert response.body["code"] == "invalid_credentials"
    assert response.set_cookies == []


def test_unknown_email_gives_the_same_response_as_wrong_password(api, accounts):
    wrong = api("POST", "/auth/login", {"email": "maria@x.com", "password": "errada1"}).body
    unknown = api("POST", "/auth/login", {"email": "ninguem@x.com", "password": "errada1"}).body
    assert wrong == unknown


def test_inactive_account_gets_403(api, accounts):
    response = api("POST", "/auth/login", {"email": "paulo@x.com", "password": "Gestor2026"})
    assert (response.status, response.body["code"]) == (403, "inactive_user")


def test_login_rejects_extra_fields(api, accounts):
    response = api("POST", "/auth/login", {"email": "maria@x.com", "password": "Gestor2026", "role": "owner"})
    assert (response.status, response.body["code"]) == (422, "validation_error")


def test_me_without_cookie_is_401(api):
    response = api("GET", "/auth/me")
    assert (response.status, response.body["code"]) == (401, "unauthenticated")


def test_me_with_session_cookie_returns_current_user(api, accounts):
    _, cookie = login(api, "maria@x.com", "Gestor2026")
    response = api("GET", "/auth/me", cookie=cookie)
    assert response.status == 200 and response.body["email"] == "maria@x.com"


def test_me_works_while_password_change_is_pending(api, accounts):
    _, cookie = login(api, "carla@x.com", "Temp4821")
    response = api("GET", "/auth/me", cookie=cookie)
    assert response.status == 200 and response.body["must_change_password"] is True


def test_logout_ends_the_session(api, accounts):
    _, cookie = login(api, "maria@x.com", "Gestor2026")
    logout = api("POST", "/auth/logout", cookie=cookie)
    assert logout.status == 204
    assert "max-age=0" in logout.set_cookies[0].lower()
    assert api("GET", "/auth/me", cookie=cookie).status == 401


def test_logout_without_session_is_still_204(api):
    assert api("POST", "/auth/logout").status == 204


def test_password_change_over_http(api, accounts):
    _, cookie = login(api, "carla@x.com", "Temp4821")
    response = api("POST", "/auth/password", {"current_password": "Temp4821", "new_password": "Nova2026x"},
                   cookie=cookie)
    assert response.status == 204
    assert api("GET", "/auth/me", cookie=cookie).body["must_change_password"] is False
    assert api("POST", "/auth/login", {"email": "carla@x.com", "password": "Nova2026x"}).status == 200


@pytest.mark.parametrize(
    ("body", "code"),
    [
        ({"current_password": "errada1", "new_password": "Nova2026x"}, "wrong_current_password"),
        ({"current_password": "Temp4821", "new_password": "fraca"}, "weak_password"),
        ({"current_password": "Temp4821", "new_password": "Temp4821"}, "same_password"),
    ],
)
def test_password_change_error_codes(api, accounts, body, code):
    _, cookie = login(api, "carla@x.com", "Temp4821")
    response = api("POST", "/auth/password", body, cookie=cookie)
    assert (response.status, response.body["code"]) == (422, code)


def test_password_change_requires_session(api):
    response = api("POST", "/auth/password", {"current_password": "a", "new_password": "Nova2026x"})
    assert (response.status, response.body["code"]) == (401, "unauthenticated")


def test_ready_gate_refuses_pending_password_change(accounts, session):
    """A rota de dados usa ``get_ready_auth``; com troca pendente, responde 403 próprio."""
    from app.models import UserModel as Model

    pending = session.get(Model, accounts.temp)
    with pytest.raises(PasswordChangeRequiredError) as error:
        get_ready_auth(AuthContext(user=pending, session_id=1))
    assert error.value.code == "password_change_required"
