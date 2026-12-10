"""Bloco 2: máquinas e subconjuntos (ativar/desativar, nomes únicos, lista pública)."""

import pytest

from app.domain.exceptions import DuplicateMachineError, DuplicateSubsetError
from app.infrastructure.security import hash_password
from app.models import UserModel
from app.services.machine_service import MachineService
from app.services.subset_service import SubsetService


@pytest.fixture
def manager(session):
    session.add(UserModel(name="Maria Souza", email="maria@x.com", password_hash=hash_password("Gestor2026"),
                          role="manager", must_change_password=False))
    session.flush()


def login(api):
    response = api("POST", "/auth/login", {"email": "maria@x.com", "password": "Gestor2026"})
    assert response.status == 200, response.body
    return response.set_cookies[0].split(";", 1)[0]


def test_machine_name_is_normalized_and_unique_ignoring_case(session, data):
    service = MachineService(session)
    assert service.create_machine("  Prensa   Hidráulica 2 ").name == "Prensa Hidráulica 2"
    with pytest.raises(DuplicateMachineError):
        service.create_machine("prensa HIDRÁULICA 2")
    with pytest.raises(DuplicateMachineError):
        service.update_machine(data.other_machine, name="nova bloc")


def test_subset_name_unique_only_inside_its_machine(session, data):
    service = SubsetService(session)
    assert service.create_subset(data.other_machine, "Motor").machine_id == data.other_machine  # Motor existe em Nova Bloc
    with pytest.raises(DuplicateSubsetError):
        service.create_subset(data.machine, "motor")  # Motor já existe nesta máquina


def test_public_machine_list_and_subsets_show_only_active(api, session, data, manager):
    MachineService(session).set_active(data.other_machine, False)
    SubsetService(session).set_active(data.subsets[0], False)  # Esteira

    machine_ids = [m["id"] for m in api("GET", "/machines").body]
    assert data.other_machine not in machine_ids and data.machine in machine_ids
    names = [s["name"] for s in api("GET", f"/machines/{data.machine}/subsets").body]
    assert names == ["Motor"]
    assert api("GET", f"/machines/{data.other_machine}/subsets").body == []


def test_deactivating_machine_keeps_subset_flags_and_counts(api, session, data, manager):
    cookie = login(api)
    api("PUT", f"/manager/machines/{data.machine}/active", {"active": False}, cookie=cookie)
    row = {m["id"]: m for m in api("GET", "/manager/machines", cookie=cookie).body}[data.machine]
    assert row["active"] is False
    assert row["active_subset_count"] == 2  # os subconjuntos continuam ativos


def test_inactive_machine_refused_in_new_maintenance(api, session, data, manager, payload):
    cookie = login(api)
    api("PUT", f"/manager/machines/{data.machine}/active", {"active": False}, cookie=cookie)
    response = api("POST", "/maintenances", payload())
    assert response.status == 422
    assert response.body["code"] == "inactive_item"
    assert response.body["details"] == {"resource": "machine", "id": data.machine}


def test_inactive_subset_refused_in_new_maintenance(api, session, data, manager, payload):
    cookie = login(api)
    api("PUT", f"/manager/subsets/{data.subsets[0]}/active", {"active": False}, cookie=cookie)
    response = api("POST", "/maintenances", payload(subset_ids=[data.subsets[0]]))
    assert response.status == 422
    assert response.body["details"] == {"resource": "subset", "id": data.subsets[0]}


def test_manager_counts_maintenances_per_machine_and_subset(api, session, data, manager, payload):
    assert api("POST", "/maintenances", payload(subset_ids=[data.subsets[1]])).status == 201
    cookie = login(api)
    machines = {m["id"]: m for m in api("GET", "/manager/machines", cookie=cookie).body}
    assert machines[data.machine]["maintenance_count"] == 1
    assert machines[data.machine]["active_subset_count"] == 2
    subsets = {s["id"]: s for s in api("GET", f"/manager/machines/{data.machine}/subsets", cookie=cookie).body}
    assert subsets[data.subsets[1]]["maintenance_count"] == 1
    assert subsets[data.subsets[0]]["maintenance_count"] == 0


def test_manager_routes_require_session(api):
    assert api("GET", "/manager/machines").status == 401
    assert api("POST", "/manager/machines/1/subsets", {"name": "X"}).status == 401
