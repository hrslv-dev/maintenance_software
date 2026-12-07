"""Regras puras de ``app.domain`` e peças de ``app.services._helpers``, sem banco."""

import sys
from datetime import datetime, timedelta, timezone

import pytest

from app.domain import maintenance_rules as rules
from app.domain.enums import MaintenanceType
from app.domain.exceptions import (
    InvalidDescriptionError,
    InvalidMaintenancePeriodError,
    InvalidMaintenanceTypeError,
    InvalidOperatorNameError,
    InvalidProblemError,
    InvalidServiceError,
    NotFoundError,
)
from app.domain.person_name import NAME_MAX_LENGTH, normalize_person_name
from app.services._helpers import get_or_404, unit_of_work

BRT = timezone(timedelta(hours=-3))
NOW = datetime(2026, 11, 20, 12, 0, tzinfo=timezone.utc)
START = datetime(2026, 11, 20, 8, 0, tzinfo=BRT)


# ------------------------------------------------------------ período


def test_period_valid_crossing_midnight():
    rules.validate_period(START, START + timedelta(hours=20), now=NOW + timedelta(days=1))


@pytest.mark.parametrize(
    "started_at, finished_at",
    [
        (START, START - timedelta(minutes=1)),                       # fim antes do início
        (START.replace(tzinfo=None), START + timedelta(hours=1)),   # sem fuso
        (START, None),                                              # fim ausente
        ("2026-11-20T08:00-03:00", START),                           # texto, não datetime
        (rules.EARLIEST_START - timedelta(seconds=1), START),         # antes do piso
        (START, NOW + rules.CLOCK_TOLERANCE + timedelta(seconds=1)),  # no futuro
    ],
)
def test_period_rejected(started_at, finished_at):
    with pytest.raises(InvalidMaintenancePeriodError):
        rules.validate_period(started_at, finished_at, now=NOW)


def test_period_accepts_clock_tolerance_limit():
    rules.validate_period(START, NOW + rules.CLOCK_TOLERANCE, now=NOW)


# ------------------------------------------------- serviço, tipo, problema


def test_parse_service_and_type():
    assert rules.parse_service("Reparo").value == "Reparo"
    assert rules.parse_type("Corretiva") is MaintenanceType.CORRECTIVE
    with pytest.raises(InvalidServiceError):
        rules.parse_service("reparo")
    with pytest.raises(InvalidMaintenanceTypeError):
        rules.parse_type("Preditiva")


@pytest.mark.parametrize("problem", [None, "", "   "])
def test_problem_required_only_in_corrective(problem):
    with pytest.raises(InvalidProblemError):
        rules.validate_problem(MaintenanceType.CORRECTIVE, problem)
    assert rules.validate_problem(MaintenanceType.PREVENTIVE, problem) is None


def test_problem_normalized_and_restricted():
    assert rules.validate_problem(MaintenanceType.CORRECTIVE, " Elétrico ") == "Elétrico"
    with pytest.raises(InvalidProblemError):
        rules.validate_problem(MaintenanceType.PREVENTIVE, "mecânico")


@pytest.mark.parametrize("description", ["", "  ", 5])
def test_description_blank_rejected(description):
    with pytest.raises(InvalidDescriptionError):
        rules.validate_description(description)


# ------------------------------------------------------------ nome


def _name(value):
    return normalize_person_name(value, subject="operador", error=InvalidOperatorNameError)


def test_name_normalized():
    assert _name("  ana   d'ávila-souza ") == "ana d'ávila-souza"
    assert _name("José Silva") == "José Silva"  # acento decomposto vira NFC


@pytest.mark.parametrize(
    "value", [None, "", "Ana", "Ana 2", "Ana -", "Ana--Maria Silva", "A " + "b" * NAME_MAX_LENGTH]
)
def test_name_rejected_with_given_error(value):
    with pytest.raises(InvalidOperatorNameError):
        _name(value)


# --------------------------------------------------------- helpers


class _Session:
    def __init__(self):
        self.calls = []

    def commit(self):
        self.calls.append("commit")

    def rollback(self):
        self.calls.append("rollback")


def test_unit_of_work_commits_on_success():
    session = _Session()
    with unit_of_work(session):
        pass
    assert session.calls == ["commit"]


def test_unit_of_work_rolls_back_and_reraises():
    session = _Session()
    with pytest.raises(ValueError):
        with unit_of_work(session):
            raise ValueError
    assert session.calls == ["rollback"]


def test_get_or_404():
    class Repo:
        def search_by_id(self, model_id):
            return {"id": model_id} if model_id == 1 else None

    assert get_or_404(Repo(), "machine", 1) == {"id": 1}
    with pytest.raises(NotFoundError) as info:
        get_or_404(Repo(), "machine", 2)
    assert info.value.details == {"resource": "machine", "id": 2}


def test_importing_session_module_does_not_create_engine(monkeypatch):
    from app.infrastructure.conf import engine

    created = []
    monkeypatch.setattr(engine.Engine_factory, "create_db_engine",
                        staticmethod(lambda: created.append(1)))
    sys.modules.pop("app.infrastructure.conf.session", None)
    import app.infrastructure.conf.session  # noqa: F401

    assert created == []
