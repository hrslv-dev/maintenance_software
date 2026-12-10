"""Schemas da tela Usuários (só o owner). Nunca expõem o hash da senha."""

from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints

from app.schemas.manager_schema import PersonName

EmailText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=255)]


class UserManagerRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    email: str
    role: str
    active: bool
    must_change_password: bool
    last_login_at: datetime | None


class ManagerUserCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PersonName
    email: EmailText


class UserWithTemporaryPassword(BaseModel):
    """Devolvida uma única vez, ao criar ou redefinir senha."""

    user: UserManagerRead
    temporary_password: str
