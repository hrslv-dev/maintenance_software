"""Cria o administrador principal (``owner``) pelo terminal.

Uso, a partir de ``backend/``::

    venv/bin/python -m app.create_owner

Pede nome, e-mail e senha (sem eco). Se a senha for deixada em branco, gera
uma senha temporária, mostrada uma única vez, e a conta precisará trocá-la no
primeiro acesso. Recusa se já existir um administrador principal.
"""

import getpass
import sys

from app.domain.exceptions import DomainError
from app.infrastructure.conf.session import create_session
from app.services.user_service import UserService


def main() -> int:
    name = input("Nome completo: ")
    email = input("E-mail: ")
    password = getpass.getpass("Senha (vazio = gerar senha temporária): ")
    if password and getpass.getpass("Repita a senha: ") != password:
        print("As senhas não conferem. Nada foi gravado.", file=sys.stderr)
        return 1

    session = create_session()
    try:
        user, temporary = UserService(session).create_owner(name, email, password or None)
    except DomainError as error:
        print(f"Não foi possível criar: {error}", file=sys.stderr)
        return 1
    finally:
        session.close()

    print(f"Administrador principal criado: {user.email}")
    if temporary:
        print(f"Senha temporária (mostrada uma vez): {temporary}")
        print("Ela será trocada no primeiro acesso.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
