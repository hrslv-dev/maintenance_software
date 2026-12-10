"""Primitivas de segurança: hash de senha (argon2) e tokens de sessão.

Não contém regra de negócio. Quem decide quando verificar ou expirar é o
``AuthService``.
"""

import hashlib
import os
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_hasher = PasswordHasher()

# Hash de referência para equalizar o tempo quando o e-mail não existe.
# Sem ele, a resposta "e-mail inexistente" seria bem mais rápida e revelaria
# quais contas existem.
_DUMMY_HASH = _hasher.hash("referencia-sem-uso-real")

SESSION_TOKEN_BYTES = 32


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str | None, password: str) -> bool:
    """Confere a senha; ``None`` (sem usuário) gasta o mesmo tempo e devolve False."""
    target = password_hash or _DUMMY_HASH
    try:
        matches = _hasher.verify(target, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError, UnicodeEncodeError):
        return False
    return matches and password_hash is not None


def new_session_token() -> str:
    """Token aleatório para o cookie. Nunca é guardado em texto no banco."""
    return secrets.token_urlsafe(SESSION_TOKEN_BYTES)


def hash_token(token: str) -> str:
    """SHA-256 do token, em hexadecimal (64 caracteres), para o banco."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def cookie_secure() -> bool:
    """``Secure`` no cookie de sessão. Ligado com ``SESSION_COOKIE_SECURE=true``.

    Desligado por padrão, para o uso em HTTP local. Em produção, precisa ser
    ligado (HTTPS).
    """
    return os.getenv("SESSION_COOKIE_SECURE", "false").lower() in ("1", "true", "yes")


SESSION_COOKIE_NAME = "cmms_session"
SESSION_MAX_AGE_SECONDS = 12 * 60 * 60  # limite absoluto da sessão


def generate_temporary_password() -> str:
    """Senha temporária que já atende às regras (letra e número, 10 caracteres)."""
    from app.domain.password_rules import validate_new_password

    alphabet = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    while True:
        candidate = "".join(secrets.choice(alphabet) for _ in range(10))
        try:
            validate_new_password(candidate)
        except Exception:  # regra não atendida: sorteia de novo
            continue
        return candidate
