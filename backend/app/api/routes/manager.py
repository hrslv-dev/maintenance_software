"""Rotas da área do gestor (exigem sessão e troca de senha concluída).

Os caminhos ficam em ``/manager``. As rotas públicas de leitura seguem
em seus próprios módulos.
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import (
    ReadyAuthDep,
    OwnerAuthDep,
    get_indicator_service,
    get_machine_service,
    get_user_service,
    get_subset_service,
    get_technical_function_service,
    get_technician_service,
)
from app.schemas.manager_schema import (
    ActiveUpdate,
    FunctionCreate,
    FunctionRead,
    MachineCreate,
    MachineManagerRead,
    MachineUpdate,
    ManagerTechnicianCreate,
    ManagerTechnicianRead,
    ManagerTechnicianUpdate,
    SubsetCreate,
    SubsetManagerRead,
    SubsetUpdate,
)
from app.schemas.user_manager_schema import (
    ManagerUserCreate,
    UserManagerRead,
    UserWithTemporaryPassword,
)
from app.schemas.indicator_schema import IndicatorsRead
from app.services.indicator_service import IndicatorService
from app.services.machine_service import MachineService
from app.services.user_service import UserService
from app.services.subset_service import SubsetService
from app.services.technical_function_service import TechnicalFunctionService
from app.services.technician_service import TechnicianService

router = APIRouter(prefix="/manager", tags=["Gestor"])

FunctionServiceDep = Annotated[
    TechnicalFunctionService, Depends(get_technical_function_service)
]
TechnicianServiceDep = Annotated[TechnicianService, Depends(get_technician_service)]
MachineServiceDep = Annotated[MachineService, Depends(get_machine_service)]
SubsetServiceDep = Annotated[SubsetService, Depends(get_subset_service)]
UserServiceDep = Annotated[UserService, Depends(get_user_service)]
IndicatorServiceDep = Annotated[IndicatorService, Depends(get_indicator_service)]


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


def _machine_read(machine, maintenance_count: int, active_subset_count: int) -> MachineManagerRead:
    return MachineManagerRead(
        id=machine.id, name=machine.name, active=machine.active,
        maintenance_count=maintenance_count, active_subset_count=active_subset_count,
    )


def _subset_read(subset, maintenance_count: int) -> SubsetManagerRead:
    return SubsetManagerRead(
        id=subset.id, name=subset.name, machine_id=subset.machine_id,
        active=subset.active, maintenance_count=maintenance_count,
    )


@router.get("/machines", response_model=list[MachineManagerRead])
def list_machines(_: ReadyAuthDep, service: MachineServiceDep):
    return [_machine_read(m, n, a) for m, n, a in service.list_manager_view()]


@router.post("/machines", response_model=MachineManagerRead, status_code=status.HTTP_201_CREATED)
def create_machine(body: MachineCreate, _: ReadyAuthDep, service: MachineServiceDep):
    machine = service.create_machine(body.name)
    return _machine_read(machine, 0, 0)


@router.patch("/machines/{machine_id}", response_model=MachineManagerRead)
def update_machine(machine_id: int, body: MachineUpdate, _: ReadyAuthDep, service: MachineServiceDep):
    machine = service.update_machine(machine_id, name=body.name)
    return _machine_read(machine, *service.machine_counts(machine.id))


@router.put("/machines/{machine_id}/active", response_model=MachineManagerRead)
def set_machine_active(machine_id: int, body: ActiveUpdate, _: ReadyAuthDep, service: MachineServiceDep):
    machine = service.set_active(machine_id, body.active)
    return _machine_read(machine, *service.machine_counts(machine.id))


@router.get("/machines/{machine_id}/subsets", response_model=list[SubsetManagerRead])
def list_subsets(machine_id: int, _: ReadyAuthDep, service: SubsetServiceDep):
    return [_subset_read(s, n) for s, n in service.list_manager_by_machine(machine_id)]


@router.post(
    "/machines/{machine_id}/subsets",
    response_model=SubsetManagerRead,
    status_code=status.HTTP_201_CREATED,
)
def create_subset(machine_id: int, body: SubsetCreate, _: ReadyAuthDep, service: SubsetServiceDep):
    subset = service.create_subset(machine_id, body.name)
    return _subset_read(subset, 0)


@router.patch("/subsets/{subset_id}", response_model=SubsetManagerRead)
def update_subset(subset_id: int, body: SubsetUpdate, _: ReadyAuthDep, service: SubsetServiceDep):
    subset = service.update_subset(subset_id, name=body.name)
    return _subset_read(subset, service.count_maintenances(subset.id))


@router.put("/subsets/{subset_id}/active", response_model=SubsetManagerRead)
def set_subset_active(subset_id: int, body: ActiveUpdate, _: ReadyAuthDep, service: SubsetServiceDep):
    subset = service.set_active(subset_id, body.active)
    return _subset_read(subset, service.count_maintenances(subset.id))


# ---------------------------------------------------------------- usuários (só owner)

@router.get("/users", response_model=list[UserManagerRead])
def list_users(_: OwnerAuthDep, service: UserServiceDep):
    return service.list_users()


@router.post(
    "/users",
    response_model=UserWithTemporaryPassword,
    status_code=status.HTTP_201_CREATED,
)
def create_manager(body: ManagerUserCreate, _: OwnerAuthDep, service: UserServiceDep):
    user, temporary = service.create_manager(body.name, body.email)
    return {"user": user, "temporary_password": temporary}


@router.post("/users/{user_id}/reset-password", response_model=UserWithTemporaryPassword)
def reset_password(user_id: int, _: OwnerAuthDep, service: UserServiceDep):
    user, temporary = service.reset_password(user_id)
    return {"user": user, "temporary_password": temporary}


@router.put("/users/{user_id}/active", response_model=UserManagerRead)
def set_user_active(user_id: int, body: ActiveUpdate, _: OwnerAuthDep, service: UserServiceDep):
    return service.set_active(user_id, body.active)


# ---------------------------------------------------------------- indicadores

@router.get("/indicators", response_model=IndicatorsRead)
def indicators(
    _: ReadyAuthDep,
    service: IndicatorServiceDep,
    from_month: Annotated[str, Query(alias="from", description="Mês inicial, AAAA-MM")],
    to_month: Annotated[str, Query(alias="to", description="Mês final, AAAA-MM")],
    machine_id: Annotated[int | None, Query(gt=0)] = None,
    maintenance_type: Annotated[str | None, Query(alias="type", description="Corretiva ou Preventiva")] = None,
):
    """Totais e agrupamentos do período, contados no banco. Owner e gestor."""
    return service.summary(from_month, to_month, machine_id, maintenance_type)
