"""Schemas da área do gestor: funções técnicas e técnicos com ativo e contagem."""

from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

FunctionName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)
]
PersonName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)
]


class FunctionCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: FunctionName


class FunctionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    active: bool


class ActiveUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    active: bool


class ManagerTechnicianCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PersonName
    function_id: int = Field(gt=0)


class ManagerTechnicianUpdate(BaseModel):
    """Campos opcionais: só o que vier é alterado."""

    model_config = ConfigDict(extra="forbid")

    name: PersonName | None = None
    function_id: int | None = Field(default=None, gt=0)


class ManagerTechnicianRead(BaseModel):
    id: int
    name: str
    function_id: int
    function_name: str
    active: bool
    maintenance_count: int


class MachineManagerRead(BaseModel):
    id: int
    name: str
    active: bool
    maintenance_count: int
    active_subset_count: int


class SubsetManagerRead(BaseModel):
    id: int
    name: str
    machine_id: int
    active: bool
    maintenance_count: int


class MachineCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PersonName


class MachineUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PersonName | None = None


class SubsetCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PersonName


class SubsetUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: PersonName | None = None
