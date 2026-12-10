"""Nome de cadastro de máquina ou subconjunto (texto livre, com números).

Regra: depois de tirar espaços das pontas e reduzir espaços repetidos, o nome
tem de 1 a 100 caracteres (mesmo limite da coluna ``name VARCHAR(100)``).
"""

from app.domain.exceptions import DomainError

MAX_CATALOG_NAME = 100


def normalize_catalog_name(name: str, *, subject: str, error: type[DomainError]) -> str:
    normalized = " ".join(name.split())
    if not normalized or len(normalized) > MAX_CATALOG_NAME:
        raise error(f"O nome do(a) {subject} deve ter de 1 a {MAX_CATALOG_NAME} caracteres.")
    return normalized
