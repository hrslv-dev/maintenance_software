"""Regras puras de autenticação: senha, e-mail e primitivas de segurança (sem banco)."""

import os
from unittest import mock

import pytest

from app.domain.email_rules import normalize_email
from app.domain.exceptions import InvalidEmailError, WeakPasswordError
from app.domain.password_rules import validate_new_password
from app.infrastructure.security import (
    cookie_secure,
    generate_temporary_password,
    hash_password,
    hash_token,
    new_session_token,
    verify_password,
)


@pytest.mark.parametrize("password", ["abcdefg1", "Senha@2026", "12345678a"])
def test_password_accepts_letter_and_digit_with_8_chars(password):
    validate_new_password(password)


@pytest.mark.parametrize(
    "password",
    ["abc123", "abcdefgh", "12345678", "a" * 129],
)
def test_password_refuses_weak_or_too_long(password):
    with pytest.raises(WeakPasswordError):
        validate_new_password(password)


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("  Ana@Unistein.COM.br ", "ana@unistein.com.br"), ("x@y.co", "x@y.co")],
)
def test_email_is_normalized(raw, expected):
    assert normalize_email(raw) == expected


@pytest.mark.parametrize("raw", ["", "sem-arroba", "a@b", "a b@c.com", None, "a" * 250 + "@x.com"])
def test_email_refuses_invalid_format(raw):
    with pytest.raises(InvalidEmailError):
        normalize_email(raw)


def test_password_hash_verifies_and_never_stores_plain_text():
    stored = hash_password("Senha@2026")
    assert "Senha@2026" not in stored
    assert verify_password(stored, "Senha@2026") is True
    assert verify_password(stored, "outra-senha1") is False


def test_verify_without_hash_is_false_and_does_not_raise():
    assert verify_password(None, "qualquer1") is False
    assert verify_password("não-é-um-hash", "qualquer1") is False


def test_session_token_is_random_and_hash_is_sha256_hex():
    first, second = new_session_token(), new_session_token()
    assert first != second and len(first) >= 40
    digest = hash_token(first)
    assert len(digest) == 64 and digest != first
    assert hash_token(first) == digest


def test_generated_temporary_password_meets_the_rules():
    for _ in range(20):
        validate_new_password(generate_temporary_password())


@pytest.mark.parametrize(("value", "expected"), [("true", True), ("0", False), (None, False)])
def test_cookie_secure_reads_environment(value, expected):
    env = {} if value is None else {"SESSION_COOKIE_SECURE": value}
    with mock.patch.dict(os.environ, env, clear=True):
        assert cookie_secure() is expected
