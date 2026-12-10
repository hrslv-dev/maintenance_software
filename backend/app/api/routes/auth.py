"""Rotas de autenticação: login, sessão, logout e troca de senha."""

from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from app.api.dependencies import AuthDep, CurrentAuthDep
from app.infrastructure.security import (
    SESSION_COOKIE_NAME,
    SESSION_MAX_AGE_SECONDS,
    cookie_secure,
)
from app.schemas.auth_schema import LoginRequest, PasswordChangeRequest, SessionUserRead
from app.schemas.error_schema import ErrorResponse

router = APIRouter(prefix="/auth", tags=["Autenticação"])

_ERRORS = {
    401: {"model": ErrorResponse},
    403: {"model": ErrorResponse},
    422: {"model": ErrorResponse},
}


@router.post("/login", response_model=SessionUserRead, responses=_ERRORS)
def login(body: LoginRequest, response: Response, auth: AuthDep):
    """Confere as credenciais e grava a sessão em cookie HttpOnly.

    Com ``must_change_password`` verdadeiro, o login é aceito; as demais rotas
    respondem 403 ``password_change_required`` até a troca.
    """
    user, token = auth.login(body.email, body.password)
    response.set_cookie(
        SESSION_COOKIE_NAME,
        token,
        max_age=SESSION_MAX_AGE_SECONDS,
        httponly=True,
        secure=cookie_secure(),
        samesite="strict",
        path="/",
    )
    return user


@router.post("/logout", status_code=204)
def logout(request: Request, response: Response, auth: AuthDep):
    """Encerra a sessão atual. Idempotente: sem sessão, só limpa o cookie."""
    auth.logout(request.cookies.get(SESSION_COOKIE_NAME))
    response.delete_cookie(SESSION_COOKIE_NAME, path="/", samesite="strict")


@router.get("/me", response_model=SessionUserRead, responses=_ERRORS)
def me(context: CurrentAuthDep):
    """Usuário da sessão atual. Funciona mesmo com troca de senha pendente."""
    return context.user


@router.post("/password", status_code=204, responses=_ERRORS)
def change_password(
    body: PasswordChangeRequest,
    context: CurrentAuthDep,
    auth: AuthDep,
):
    """Troca a senha. Permitida com troca pendente; encerra as outras sessões."""
    auth.change_password(context, body.current_password, body.new_password)
