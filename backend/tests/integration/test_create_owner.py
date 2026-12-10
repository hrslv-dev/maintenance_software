"""``app.create_owner.create``: os dados gravados são lidos depois do commit."""

import pytest

from app import create_owner
from app.models import UserModel


@pytest.fixture
def same_session(monkeypatch, session):
    """Faz o script usar a sessão do teste; ``close`` não a encerra."""
    monkeypatch.setattr(create_owner, "create_session", lambda: session)
    monkeypatch.setattr(session, "close", lambda: None)
    return session


def test_create_returns_email_and_temporary_password_after_commit(same_session):
    email, temporary = create_owner.create("Ana Silva", "Dono@X.com", None)
    assert email == "dono@x.com"
    assert temporary is not None


def test_create_with_chosen_password_returns_no_temporary(same_session):
    email, temporary = create_owner.create("Ana Silva", "dono@x.com", "Escolhida1")
    assert (email, temporary) == ("dono@x.com", None)
    assert same_session.query(UserModel).filter_by(email="dono@x.com").one().role == "owner"
