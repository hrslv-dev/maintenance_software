"""Regra pura de e-mail: normaliza (minúsculas, sem espaços) e valida o formato."""

import re

from app.domain.exceptions import InvalidEmailError

EMAIL_MAX_LENGTH = 255
_EMAIL_FORMAT = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def normalize_email(raw: str) -> str:
    """Devolve o e-mail em minúsculas; levanta ``InvalidEmailError`` se inválido."""
    value = raw.strip().lower() if isinstance(raw, str) else ""
    if not value or len(value) > EMAIL_MAX_LENGTH or not _EMAIL_FORMAT.match(value):
        raise InvalidEmailError("Informe um e-mail válido, como nome@unistein.com.br.")
    return value
