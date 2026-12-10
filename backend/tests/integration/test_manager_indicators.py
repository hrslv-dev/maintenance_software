"""Fase 4: indicadores (RF22–RF30). Contagens conferidas contra dados conhecidos."""

import pytest

from app.infrastructure.security import hash_password
from app.models import UserModel


@pytest.fixture
def manager(session):
    session.add(UserModel(name="Maria Souza", email="maria@x.com", password_hash=hash_password("Gestor2026"),
                          role="manager", must_change_password=False))
    session.flush()


def login(api):
    response = api("POST", "/auth/login", {"email": "maria@x.com", "password": "Gestor2026"})
    assert response.status == 200, response.body
    return response.set_cookies[0].split(";", 1)[0]


@pytest.fixture
def registered(api, data, payload):
    """Cinco manutenções conhecidas: 3 corretivas e 2 preventivas, em out e nov/2026."""
    def post(**changes):
        response = api("POST", "/maintenances", payload(**changes))
        assert response.status == 201, response.body
        return response.body
    post(started_at="2026-11-20T08:00:00-03:00", finished_at="2026-11-20T09:00:00-03:00",
         subset_ids=[data.subsets[0]])                                       # corretiva, nov, Motor? Esteira
    post(started_at="2026-11-21T08:00:00-03:00", finished_at="2026-11-21T09:00:00-03:00",
         technician_id=data.technicians[0], operator_id=data.operator,
         subset_ids=[data.subsets[0], data.subsets[1]])                      # corretiva, nov, 2 subconjuntos
    post(started_at="2026-10-05T08:00:00-03:00", finished_at="2026-10-05T09:00:00-03:00",
         machine_id=data.other_machine, technician_id=data.technicians[0],
         problem="Mecânico")                                                  # corretiva, out, outra máquina
    post(started_at="2026-11-02T08:00:00-03:00", finished_at="2026-11-02T09:00:00-03:00",
         maintenance_type="Preventiva", problem=None)                         # preventiva, nov
    post(started_at="2026-10-10T08:00:00-03:00", finished_at="2026-10-10T09:00:00-03:00",
         maintenance_type="Preventiva", problem=None, technician_id=data.technicians[0])  # preventiva, out
    # Fora do período pedido: não pode entrar nas contagens.
    post(started_at="2026-08-03T08:00:00-03:00", finished_at="2026-08-03T09:00:00-03:00")


def test_totals_and_monthly_series_are_counted_on_server(api, manager, registered):
    cookie = login(api)
    body = api("GET", "/manager/indicators?from=2026-10&to=2026-11", cookie=cookie).body
    assert body["totals"] == {"total": 5, "corrective": 3, "preventive": 2}
    assert body["period"] == {"from": "2026-10", "to": "2026-11"}
    assert body["by_month"] == [
        {"month": "2026-10", "corrective": 1, "preventive": 1},
        {"month": "2026-11", "corrective": 2, "preventive": 1},
    ]


def test_breakdowns_by_machine_subset_technician_and_operator(api, manager, registered, data):
    cookie = login(api)
    body = api("GET", "/manager/indicators?from=2026-10&to=2026-11", cookie=cookie).body
    machines = {m["name"]: m["total"] for m in body["by_machine"]}
    assert machines == {"Nova Bloc": 4, "Máquina 2": 1}
    # Manutenção com dois subconjuntos conta nos dois (RF26 por subconjunto).
    subsets = {f'{s["machine_name"]} › {s["name"]}': s["total"] for s in body["by_subset"]}
    assert subsets == {"Nova Bloc › Esteira": 2, "Nova Bloc › Motor": 1}
    technicians = {t["name"]: t["total"] for t in body["by_technician"]}
    # Álvaro Souza fez 3 manutenções e Carlos Lima fez 2 (o fixture usa technicians[0] em 3).
    assert technicians == {"Álvaro Souza": 3, "Carlos Lima": 2}
    operators = {o["name"]: o["total"] for o in body["by_operator"]}
    assert operators == {"Ana Silva": 1, None: 4}


def test_filters_apply_to_every_breakdown(api, manager, registered, data):
    cookie = login(api)
    by_machine = api("GET", f"/manager/indicators?from=2026-10&to=2026-11&machine_id={data.machine}",
                     cookie=cookie).body
    assert by_machine["totals"]["total"] == 4
    assert by_machine["filters"]["machine_id"] == data.machine
    assert [m["name"] for m in by_machine["by_machine"]] == ["Nova Bloc"]

    preventive = api("GET", "/manager/indicators?from=2026-10&to=2026-11&type=Preventiva",
                     cookie=cookie).body
    assert preventive["totals"] == {"total": 2, "corrective": 0, "preventive": 2}
    assert preventive["by_subset"] == []


def test_period_is_inclusive_and_bounded(api, manager, registered):
    cookie = login(api)
    body = api("GET", "/manager/indicators?from=2026-11&to=2026-11", cookie=cookie).body
    assert body["totals"]["total"] == 3
    assert api("GET", "/manager/indicators?from=2026-11&to=2026-10", cookie=cookie).status == 422
    assert api("GET", "/manager/indicators?from=2024-01&to=2026-11", cookie=cookie).status == 422
    assert api("GET", "/manager/indicators?from=2026-13&to=2026-11", cookie=cookie).status == 422


def test_invalid_type_is_refused_with_error_contract(api, manager):
    cookie = login(api)
    response = api("GET", "/manager/indicators?from=2026-10&to=2026-11&type=Outra", cookie=cookie)
    assert response.status == 422
    assert response.body["code"] == "invalid_maintenance_type"


def test_indicators_require_session(api):
    assert api("GET", "/manager/indicators?from=2026-10&to=2026-11").status == 401
