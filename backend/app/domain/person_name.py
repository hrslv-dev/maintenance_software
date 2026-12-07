"""Regra pura de nome de pessoa: normaliza e valida, sem acesso a banco.

Hoje é usada pelo cadastro de operadores. Está fora do ``OperatorService``
para poder ser reutilizada (por exemplo, por técnicos, se essa regra for
aprovada para eles) e testada sem PostgreSQL.
"""

import re
import unicodedata

from app.domain.exceptions import DomainError

# Mesmo limite das colunas ``operators.name`` e ``technicians.name`` (VARCHAR(100)).
NAME_MAX_LENGTH = 100

# Únicos caracteres aceitos além de letras e do espaço. Ligam partes de uma
# mesma palavra: "Ana-Maria", "D'Ávila".
_WORD_JOINERS = "-'"
_ALLOWED_NON_LETTERS = " " + _WORD_JOINERS


def normalize_person_name(
    name: str, *, subject: str, error: type[DomainError]
) -> str:
    """Devolve o nome normalizado ou levanta ``error`` com a mensagem da regra.

    ``subject`` entra nas mensagens ("O nome do operador ..."); ``error`` é a
    exceção de domínio do caso de uso (ex.: ``InvalidOperatorNameError``).
    Regras, nessa ordem:

    1. Normalizar: tirar os espaços das pontas e reduzir espaços repetidos.
    2. Não pode ficar vazio.
    3. Mínimo de duas palavras (nome e sobrenome).
    4. Só letras, espaços, hífen e apóstrofo. Hífen e apóstrofo precisam
       ficar entre letras.
    5. No máximo 100 caracteres.
    """
    if not isinstance(name, str):
        raise error(f"O nome do {subject} deve ser texto, recebido: {name!r}.")

    # 1. Normalizar.
    # NFC junta letra + acento soltos em um só caractere: "e" + "́"
    # vira "é". Sem isso, um "José" digitado com acento decomposto (comum
    # em texto colado ou vindo do macOS) seria recusado na regra 4, pois o
    # acento solto não é letra, e não seria igual a "José" na checagem de
    # duplicidade. ``split()`` sem argumento quebra em qualquer espaço em
    # branco (espaço, tab, quebra de linha) e descarta os das pontas; o
    # ``join`` recoloca um único espaço entre as palavras.
    normalized = " ".join(unicodedata.normalize("NFC", name).split())

    # 2. Não pode ficar vazio.
    if not normalized:
        raise error(f"O nome do {subject} não pode ficar vazio.")

    # 3. Mínimo de duas palavras.
    words = normalized.split(" ")
    if len(words) < 2:
        raise error(
            f"Informe nome e sobrenome do {subject} (mínimo de duas palavras)."
        )

    # 4. Só letras, espaços, hífen e apóstrofo.
    # ``str.isalpha()`` aceita letras acentuadas (é, ç, ã) e recusa
    # dígitos e símbolos.
    invalid = sorted(
        {ch for ch in normalized if not (ch.isalpha() or ch in _ALLOWED_NON_LETTERS)}
    )
    if invalid:
        shown = ", ".join(repr(ch) for ch in invalid)
        raise error(
            f"Caracteres não permitidos no nome: {shown}. "
            "Use só letras, espaços, hífen (-) e apóstrofo (')."
        )
    # Sem esta checagem, "Ana -" ou "- -" passariam: têm duas "palavras"
    # e só caracteres permitidos. Cada pedaço entre hífens/apóstrofos
    # precisa ser letra; ``"".isalpha()`` é False, o que também recusa
    # hífen na ponta ("Ana-") ou duplicado ("Ana--Maria").
    for word in words:
        if not all(part.isalpha() for part in re.split(r"[-']", word)):
            raise error(
                "Hífen e apóstrofo devem ficar entre letras, como em "
                f"Ana-Maria ou D'Ávila. Revise {word!r}."
            )

    # 5. No máximo 100 caracteres.
    # ``len`` conta caracteres, como o ``VARCHAR(100)`` do PostgreSQL.
    if len(normalized) > NAME_MAX_LENGTH:
        raise error(
            f"O nome tem {len(normalized)} caracteres; "
            f"o máximo é {NAME_MAX_LENGTH}."
        )

    return normalized
