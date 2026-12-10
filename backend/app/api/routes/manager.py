"""Rotas da área do gestor (exigem sessão e troca de senha concluída).

Os caminhos ficam em ``/manager``. As rotas públicas de leitura seguem
em seus próprios módulos.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, status

from app.api.dependencies import ReadyAuthDep, get_technical_function_service, get_technician_service
from app.schemas.manager_schema import (
    ActiveUpdate,
    FunctionCreate,
    FunctionRead,
    ManagerTechnicianCreate,
    ManagerTechnicianRead,
    ManagerTechnicianUpdate,
)
from app.services.technical_function_service import TechnicalFunctionService
from app.services.technician_service import TechnicianService

router = APIRouter(prefix="/manager", tags=["Gestor"])

FunctionServiceDep = Annotated[
    TechnicalFunctionService, Depends(get_technical_function_service)
]
TechnicianServiceDep = Annotated[TechnicianService, Depends(get_technician_service)]


def _technician_read(technician, maintenance_count: int) -> ManagerTechnicianRead:
    return ManagerTechnicianRead(
        id=technician.id,
        name=technician.name,
        function_id=technician.function_id,
        function_name=technician.function.name,
        active=technician.active,
        maintenance_count=maintenance_count,
    )


@router.get("/technical-functions", response_model=list[FunctionRead])
def list_functions(_: ReadyAuthDep, service: FunctionServiceDep):
    """Lista todas as funções (ativas e inativas), em ordem alfabética."""
    return service.list_functions()


@router.post(
    "/technical-functions",
    response_model=FunctionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_function(body: FunctionCreate, _: ReadyAuthDep, service: FunctionServiceDep):
    return service.create_function(body.name)


@router.put("/technical-functions/{function_id}/active", response_model=FunctionRead)
def set_function_active(
    function_id: int, body: ActiveUpdate, _: ReadyAuthDep, service: FunctionServiceDep
):
    return service.set_active(function_id, body.active)


@router.get("/technicians", response_model=list[ManagerTechnicianRead])
def list_technicians(_: ReadyAuthDep, service: TechnicianServiceDep):
    return [_technician_read(t, n) for t, n in service.list_manager_view()]


@router.post(
    "/technicians",
    response_model=ManagerTechnicianRead,
    status_code=status.HTTP_201_CREATED,
)
def create_technician(
    body: ManagerTechnicianCreate, _: ReadyAuthDep, service: TechnicianServiceDep
):
    technician = service.create_technician(body.name, body.function_id)
    return _technician_read(technician, 0)


@router.patch("/technicians/{technician_id}", response_model=ManagerTechnicianRead)
def update_technician(
    technician_id: int,
    body: ManagerTechnicianUpdate,
    _: ReadyAuthDep,
    service: TechnicianServiceDep,
):
    technician = service.update_technician(
        technician_id, name=body.name, function_id=body.function_id
    )
    return _technician_read(technician, service.count_maintenances(technician.id))


@router.put("/technicians/{technician_id}/active", response_model=ManagerTechnicianRead)
def set_technician_active(
    technician_id: int, body: ActiveUpdate, _: ReadyAuthDep, service: TechnicianServiceDep
):
    technician = service.set_active(technician_id, body.active)
    return _technician_read(technician, service.count_maintenances(technician.id))
