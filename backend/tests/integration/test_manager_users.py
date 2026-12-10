"""Fase 3: tela Usuários (só o owner). Senha temporária, redefinição e desativação."""

import pytest

from app.infrastructure.security import hash_password
from app.models import UserModel


@pytest.fixture
def accounts(session):
    owner = UserModel(name="Ana Owner", email="owner@x.com", password_hash=hash_password("Dono2026"),
                      role="owner", must_change_password=False)
    manager = UserModel(name="Maria Souza", email="maria@x.com", password_hash=hash_password("Gestor2026"),
                        role="manager", must_change_password=False)
    session.add_all([owner, manager])
    session.flush()
    return {"owner": owner.id, "manager": manager.id}


def login(api, email, password):
    response = api("POST", "/auth/login", {"email": email, "password": password})
    assert response.status == 200, response.body
    return response.set_cookies[0].split(";", 1)[0]


def test_only_owner_reaches_user_routes(api, accounts):
    assert api("GET", "/manager/users").status == 401
    manager_cookie = login(api, "maria@x.com", "Gestor2026")
    response = api("GET", "/manager/users", cookie=manager_cookie)
    assert response.status == 403
    assert response.body["code"] == "forbidden"


def test_owner_creates_manager_with_temporary_password_once(api, accounts):
    owner_cookie = login(api, "owner@x.com", "Dono2026")
    response = api("POST", "/manager/users", {"name": "Carla Mendes", "email": "Carla@X.com "}, cookie=owner_cookie)
    assert response.status == 201
    user = response.body["user"]
    assert (user["role"], user["must_change_password"], user["active"]) == ("manager", True, True)
    assert user["email"] == "carla@x.com"
    assert "password_hash" not in str(response.body)

    temporary = response.body["temporary_password"]
    assert len(temporary) >= 8
    # A senha temporária entra e obriga a troca.
    cookie = login(api, "carla@x.com", temporary)
    assert api("GET", "/manager/technicians", cookie=cookie).body["code"] == "password_change_required"


def test_duplicate_email_and_invalid_input_are_refused(api, accounts):
    owner_cookie = login(api, "owner@x.com", "Dono2026")
    assert api("POST", "/manager/users", {"name": "Outra Pessoa", "email": "maria@x.com"}, cookie=owner_cookie).status == 409
    assert api("POST", "/manager/users", {"name": "X", "email": "nao-e-email"}, cookie=owner_cookie).status == 422


def test_reset_password_changes_password_and_ends_sessions(api, accounts):
    owner_cookie = login(api, "owner@x.com", "Dono2026")
    manager_cookie = login(api, "maria@x.com", "Gestor2026")

    response = api("POST", f"/manager/users/{accounts['manager']}/reset-password", cookie=owner_cookie)
    assert response.status == 200
    assert response.body["user"]["must_change_password"] is True
    temporary = response.body["temporary_password"]

    # Sessão antiga do gestor deixou de valer.
    assert api("GET", "/auth/me", cookie=manager_cookie).status == 401
    assert api("POST", "/auth/login", {"email": "maria@x.com", "password": "Gestor2026"}).status == 401
    assert login(api, "maria@x.com", temporary)


def test_deactivating_manager_blocks_login_and_session(api, accounts):
    owner_cookie = login(api, "owner@x.com", "Dono2026")
    manager_cookie = login(api, "maria@x.com", "Gestor2026")

    off = api("PUT", f"/manager/users/{accounts['manager']}/active", {"active": False}, cookie=owner_cookie)
    assert off.status == 200 and off.body["active"] is False
    assert api("GET", "/auth/me", cookie=manager_cookie).status == 401
    response = api("POST", "/auth/login", {"email": "maria@x.com", "password": "Gestor2026"})
    assert response.status == 403 and response.body["code"] == "inactive_user"

    on = api("PUT", f"/manager/users/{accounts['manager']}/active", {"active": True}, cookie=owner_cookie)
    assert on.body["active"] is True
    assert login(api, "maria@x.com", "Gestor2026")


def test_owner_account_cannot_be_deactivated_or_reset(api, accounts):
    owner_cookie = login(api, "owner@x.com", "Dono2026")
    off = api("PUT", f"/manager/users/{accounts['owner']}/active", {"active": False}, cookie=owner_cookie)
    assert off.status == 403 and off.body["code"] == "protected_owner"
    reset = api("POST", f"/manager/users/{accounts['owner']}/reset-password", cookie=owner_cookie)
    assert reset.status == 403 and reset.body["code"] == "protected_owner"


def test_user_list_shows_all_accounts_without_hash(api, accounts):
    owner_cookie = login(api, "owner@x.com", "Dono2026")
    body = api("GET", "/manager/users", cookie=owner_cookie).body
    assert {u["email"] for u in body} == {"owner@x.com", "maria@x.com"}
    assert all("password_hash" not in u for u in body)
