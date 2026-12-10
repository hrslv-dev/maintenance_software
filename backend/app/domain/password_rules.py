"""Regras puras de senha: sem banco, sem HTTP, sem hash.

Os requisitos são os mesmos mostrados ao gestor na tela de criação de senha.
"""

import re

from app.domain.exceptions import WeakPasswordError

PASSWORD_MIN_LENGTH = 8
# Limite superior: evita que uma senha enorme consuma CPU no hash.
PASSWORD_MAX_LENGTH = 128

_HAS_LETTER = re.compile(r"[A-Za-z]")
_HAS_DIGIT = re.compile(r"\d")


def validate_new_password(password: str) -> None:
    """Levanta ``WeakPasswordError`` se a senha não atende aos requisitos.

    Regras: 8 caracteres ou mais, pelo menos uma letra e pelo menos um número.
    """
    if len(password) < PASSWORD_MIN_LENGTH:
        raise WeakPasswordError(
            f"A senha deve ter pelo menos {PASSWORD_MIN_LENGTH} caracteres."
        )
    if len(password) > PASSWORD_MAX_LENGTH:
        raise WeakPasswordError(
            f"A senha deve ter no máximo {PASSWORD_MAX_LENGTH} caracteres."
        )
    if not (_HAS_LETTER.search(password) and _HAS_DIGIT.search(password)):
        raise WeakPasswordError("A senha deve ter pelo menos uma letra e um número.")
