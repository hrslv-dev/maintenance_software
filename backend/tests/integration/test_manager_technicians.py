"""Fase 2: técnicos e funções técnicas (ativar/desativar, nome único, área do gestor)."""

from types import SimpleNamespace

import pytest

from app.domain.exceptions import (
    DuplicateFunctionError,
    DuplicateTechnicianError,
    InactiveItemError,
    InvalidFunctionNameError,
)
from app.infrastructure.security import hash_password
from app.models import UserModel
from app.services.technical_function_service import TechnicalFunctionService
from app.services.technician_service import TechnicianService


@pytest.fixture
def manager_accounts(session):
    ready = UserModel(name="Maria Souza", email="maria@x.com", password_hash=hash_password("Gestor2026"),
                      role="manager", must_change_password=False)
    pending = UserModel(name="Carla Mendes", email="carla@x.com", password_hash=hash_password("Temp4821"),
                        role="manager", must_change_password=True)
    session.add_all([ready, pending])
    session.flush()


def login(api, email, password):
    response = api("POST", "/auth/login", {"email": email, "password": password})
    assert response.status == 200, response.body
    return response.set_cookies[0].split(";", 1)[0]


# ---------------------------------------------------------------- serviço: técnicos

def test_duplicate_name_is_refused_ignoring_case_and_spaces(session, data):
    service = TechnicianService(session)
    created = service.create_technician("Maria Lima", data.function)
    with pytest.raises(DuplicateTechnicianError) as info:
        service.create_technician("  maria   LIMA ", data.function)
    assert info.value.existing_id == created.id
    assert info.value.code == "duplicate_technician"


def test_duplicate_check_includes_inactive_technicians(session, data):
    service = TechnicianService(session)
    created = service.create_technician("Maria Lima", data.function)
    service.set_active(created.id, False)
    with pytest.raises(DuplicateTechnicianError):
        service.create_technician("Maria Lima", data.function)


def test_rename_keeps_own_name_but_refuses_another_technicians_name(session, data):
    service = TechnicianService(session)
    # Carlos Lima já existe nos dados base; renomear para o próprio nome (outro caixa) é permitido.
    assert service.update_technician(data.technician, name="carlos LIMA").name == "carlos LIMA"
    with pytest.raises(DuplicateTechnicianError):
        service.update_technician(data.technicians[0], name="Carlos Lima")


def test_inactive_technician_can_be_edited_and_reactivated(session, data):
    service = TechnicianService(session)
    service.set_active(data.technician, False)
    renamed = service.update_technician(data.technician, name="Carlos Almeida")
    assert (renamed.name, renamed.active) == ("Carlos Almeida", False)
    assert service.set_active(data.technician, True).active is True


def test_public_list_returns_only_active_technicians(session, data):
    service = TechnicianService(session)
    service.set_active(data.technician, False)
    ids = [t.id for t in service.list_active_technicians()]
    assert data.technician not in ids
    assert ids == [data.technicians[0], data.technicians[1]]
    assert data.technician in [t.id for t in service.list_technicians()]


def test_maintenance_count_is_grouped_and_shown_per_technician(api, manager_accounts, data, payload):
    cookie = login(api, "maria@x.com", "Gestor2026")
    assert api("POST", "/maintenances", payload(technician_id=data.technician)).status == 201
    assert api("POST", "/maintenances", payload(technician_id=data.technician)).status == 201

    counts = {t["id"]: t["maintenance_count"] for t in api("GET", "/manager/technicians", cookie=cookie).body}
    assert counts[data.technician] == 2
    assert counts[data.technicians[0]] == 0


# ---------------------------------------------------------------- serviço: funções

def test_function_name_is_trimmed_and_limited(session):
    service = TechnicalFunctionService(session)
    assert service.create_function("  Soldador   TIG ").name == "Soldador TIG"
    with pytest.raises(InvalidFunctionNameError):
        service.create_function("   ")
    with pytest.raises(InvalidFunctionNameError):
        service.create_function("x" * 51)


def test_function_duplicate_ignores_case_and_includes_inactive(session, data):
    service = TechnicalFunctionService(session)
    with pytest.raises(DuplicateFunctionError):
        service.create_function("mecânica")  # já existe "Mecânica"
    with pytest.raises(DuplicateFunctionError):
        service.create_function("DESATIVADA")  # inativa, mas conta como existente


def test_function_can_be_deactivated_but_never_deleted(session, data):
    service = TechnicalFunctionService(session)
    service.set_active(data.function, False)
    names = {f.id: f.active for f in service.list_functions()}
    assert names[data.function] is False  # continua na lista do gestor


# ---------------------------------------------------------------- API da área do gestor

def test_manager_routes_require_session(api):
    assert api("GET", "/manager/technicians").status == 401
    assert api("POST", "/manager/technicians", {"name": "Ana Lima", "function_id": 1}).status == 401


def test_manager_routes_refuse_pending_password_change(api, manager_accounts):
    cookie = login(api, "carla@x.com", "Temp4821")
    response = api("GET", "/manager/technicians", cookie=cookie)
    assert response.status == 403
    assert response.body["code"] == "password_change_required"


def test_manager_creates_renames_and_deactivates_technician(api, manager_accounts, data):
    cookie = login(api, "maria@x.com", "Gestor2026")

    created = api("POST", "/manager/technicians", {"name": "Ana Lima", "function_id": data.function}, cookie=cookie)
    assert created.status == 201
    assert created.body == {"id": created.body["id"], "name": "Ana Lima", "function_id": data.function,
                            "function_name": "Mecânica", "active": True, "maintenance_count": 0}
    ana = created.body["id"]

    dup = api("POST", "/manager/technicians", {"name": "ANA  lima", "function_id": data.function}, cookie=cookie)
    assert dup.status == 409
    assert dup.body["code"] == "duplicate_technician"
    assert set(dup.body) == {"code", "message", "details"}

    off = api("PUT", f"/manager/technicians/{ana}/active", {"active": False}, cookie=cookie)
    assert off.status == 200 and off.body["active"] is False

    public = [t["id"] for t in api("GET", "/technicians").body]
    assert ana not in public
    manager_list = {t["id"]: t for t in api("GET", "/manager/technicians", cookie=cookie).body}
    assert manager_list[ana]["active"] is False


def test_inactive_technician_is_refused_in_new_maintenance(api, manager_accounts, data, payload):
    cookie = login(api, "maria@x.com", "Gestor2026")
    api("PUT", f"/manager/technicians/{data.technician}/active", {"active": False}, cookie=cookie)

    response = api("POST", "/maintenances", payload(technician_id=data.technician))
    assert response.status == 422
    assert response.body["code"] == "inactive_item"
    assert response.body["details"] == {"resource": "technician", "id": data.technician}


def test_manager_function_routes_create_and_deactivate(api, manager_accounts, data):
    cookie = login(api, "maria@x.com", "Gestor2026")
    created = api("POST", "/manager/technical-functions", {"name": "Eletricista"}, cookie=cookie)
    assert created.status == 201 and created.body["active"] is True

    assert api("POST", "/manager/technical-functions", {"name": "eletricista"}, cookie=cookie).status == 409
    assert api("POST", "/manager/technical-functions", {"name": "  "}, cookie=cookie).status == 422

    off = api("PUT", f"/manager/technical-functions/{created.body['id']}/active", {"active": False}, cookie=cookie)
    assert off.status == 200 and off.body["active"] is False
