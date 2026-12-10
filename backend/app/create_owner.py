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


def create(name: str, email: str, password: str | None) -> tuple[str, str | None]:
    """Grava o owner e devolve (e-mail, senha temporária ou None).

    Os valores são lidos ANTES de fechar a sessão: o commit expira os objetos,
    e um objeto expirado sem sessão aberta lança DetachedInstanceError.
    """
    session = create_session()
    try:
        user, temporary = UserService(session).create_owner(name, email, password)
        return user.email, temporary
    finally:
        session.close()


def main() -> int:
    name = input("Nome completo: ")
    email = input("E-mail: ")
    password = getpass.getpass("Senha (vazio = gerar senha temporária): ")
    if password and getpass.getpass("Repita a senha: ") != password:
        print("As senhas não conferem. Nada foi gravado.", file=sys.stderr)
        return 1

    try:
        saved_email, temporary = create(name, email, password or None)
    except DomainError as error:
        print(f"Não foi possível criar: {error}", file=sys.stderr)
        return 1

    print(f"Administrador principal criado: {saved_email}")
    if temporary:
        print(f"Senha temporária (mostrada uma vez): {temporary}")
        print("Ela será trocada no primeiro acesso.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
