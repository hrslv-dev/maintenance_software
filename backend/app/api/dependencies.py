"""Dependências das rotas: sessão por requisição e Services."""

from collections.abc import Iterator
from typing import Annotated

import sqlalchemy.orm as orm
from fastapi import Depends, Request

from app.domain.exceptions import ForbiddenError, PasswordChangeRequiredError
from app.infrastructure.conf.session import create_session
from app.infrastructure.security import SESSION_COOKIE_NAME
from app.services.auth_service import AuthContext, AuthService
from app.services.machine_service import MachineService
from app.services.maintenance_service import MaintenanceService
from app.services.operator_service import OperatorService
from app.services.subset_service import SubsetService
from app.services.technical_function_service import TechnicalFunctionService
from app.services.indicator_service import IndicatorService
from app.services.user_service import UserService
from app.services.technician_service import TechnicianService


def get_session() -> Iterator[orm.Session]:
    """Abre uma sessão por requisição e a fecha no fim, mesmo com erro.

    Não faz ``commit``: o limite da transação é do Service. ``close`` desfaz o
    que não foi confirmado e devolve a conexão ao pool.
    """
    session = create_session()
    try:
        yield session
    finally:
        session.close()


SessionDep = Annotated[orm.Session, Depends(get_session)]


def get_machine_service(session: SessionDep) -> MachineService:
    return MachineService(session)


def get_subset_service(session: SessionDep) -> SubsetService:
    return SubsetService(session)


def get_technician_service(session: SessionDep) -> TechnicianService:
    return TechnicianService(session)


def get_technical_function_service(session: SessionDep) -> TechnicalFunctionService:
    return TechnicalFunctionService(session)


def get_operator_service(session: SessionDep) -> OperatorService:
    return OperatorService(session)


def get_maintenance_service(session: SessionDep) -> MaintenanceService:
    return MaintenanceService(session)


def get_indicator_service(session: SessionDep) -> IndicatorService:
    return IndicatorService(session)


def get_user_service(session: SessionDep) -> UserService:
    return UserService(session)


def get_auth_service(session: SessionDep) -> AuthService:
    return AuthService(session)


AuthDep = Annotated[AuthService, Depends(get_auth_service)]


def get_current_auth(request: Request, auth: AuthDep) -> AuthContext:
    """Exige sessão válida (cookie). Sem ela, a API responde 401."""
    return auth.authenticate(request.cookies.get(SESSION_COOKIE_NAME))


CurrentAuthDep = Annotated[AuthContext, Depends(get_current_auth)]


def get_ready_auth(context: CurrentAuthDep) -> AuthContext:
    """Sessão válida E senha já trocada. Com troca pendente, responde 403 próprio."""
    if context.user.must_change_password:
        raise PasswordChangeRequiredError("Crie sua senha antes de continuar.")
    return context


ReadyAuthDep = Annotated[AuthContext, Depends(get_ready_auth)]


def get_owner_auth(context: ReadyAuthDep) -> AuthContext:
    """Sessão válida, senha trocada e perfil ``owner``."""
    if context.user.role != "owner":
        raise ForbiddenError("Só o administrador principal pode fazer isso.")
    return context


OwnerAuthDep = Annotated[AuthContext, Depends(get_owner_auth)]
