from collections.abc import Iterable
from datetime import datetime

import sqlalchemy.orm as orm

from app.domain import maintenance_rules as rules
from app.domain.enums import MaintenanceType, ProblemCategory, ServiceCategory
from app.domain.exceptions import (
    DuplicateSubsetLinkError,
    InactiveItemError,
    SubsetMachineMismatchError,
)
from app.models.maintenance_model import MaintenanceModel
from app.models.subset_maintenance_model import SubsetMaintenanceModel
from app.repository.machine_repository import MachineRepository
from app.repository.maintenance_repository import MaintenanceRepository
from app.repository.operator_repository import OperatorRepository
from app.repository.subset_maintenance_repository import SubsetMaintenanceRepository
from app.repository.subset_repository import SubsetRepository
from app.repository.technician_repository import TechnicianRepository
from app.services._helpers import get_or_404, unit_of_work


class MaintenanceService:
    """Casos de uso de manutenções e do vínculo com subconjuntos.

    Este Service ORQUESTRA: confere existência no banco, chama as regras puras
    de ``app.domain.maintenance_rules`` (período, serviço, tipo, problema,
    descrição) e delimita a transação. As regras em si estão documentadas lá.

    Regra que depende do banco e fica aqui: um subconjunto só pode ser
    vinculado a uma manutenção da MESMA máquina. Ressalva: a checagem é
    "ler, comparar, gravar". Ela não protege contra escrita direta no banco
    nem contra outra transação que altere ``maintenance.machine_id`` ao mesmo
    tempo. A proteção completa exigiria trigger ou FK composta no
    PostgreSQL — decisão de esquema do usuário.

    Transação: cada método público é uma unidade de trabalho
    (``unit_of_work``); em qualquer erro, nada do caso de uso fica gravado.

    Repositories podem ser injetados por palavra-chave (por exemplo, dublês
    em testes); omitidos, são criados sobre a mesma ``session``.
    """

    def __init__(
        self,
        session: orm.Session,
        *,
        maintenance_repository: MaintenanceRepository | None = None,
        machine_repository: MachineRepository | None = None,
        technician_repository: TechnicianRepository | None = None,
        operator_repository: OperatorRepository | None = None,
        subset_repository: SubsetRepository | None = None,
        link_repository: SubsetMaintenanceRepository | None = None,
    ) -> None:
        self.session = session
        self.maintenance_repository = maintenance_repository or MaintenanceRepository(session)
        self.machine_repository = machine_repository or MachineRepository(session)
        self.technician_repository = technician_repository or TechnicianRepository(session)
        self.operator_repository = operator_repository or OperatorRepository(session)
        self.subset_repository = subset_repository or SubsetRepository(session)
        self.link_repository = link_repository or SubsetMaintenanceRepository(session)

    def create_maintenance(
        self,
        *,
        machine_id: int,
        technician_id: int,
        started_at: datetime,
        finished_at: datetime,
        service: ServiceCategory | str,
        maintenance_type: MaintenanceType | str,
        operator_id: int | None = None,
        problem: ProblemCategory | str | None = None,
        description: str | None = None,
        subset_ids: Iterable[int] = (),
    ) -> MaintenanceModel:
        """Registra uma manutenção e, opcionalmente, vincula subconjuntos.

        ``started_at``/``finished_at`` são ``datetime`` com fuso, por exemplo
        ``datetime(2026, 9, 14, 11, 30, tzinfo=ZoneInfo("America/Sao_Paulo"))``.
        Ambos são obrigatórios: só se registra manutenção já encerrada.

        Tudo acontece em UMA transação: se qualquer subconjunto for inválido,
        nem a manutenção nem os vínculos anteriores ficam gravados.
        """
        with unit_of_work(self.session):
            rules.validate_period(started_at, finished_at)
            rules.validate_description(description)
            machine = get_or_404(self.machine_repository, "machine", machine_id)
            if not machine.active:
                raise InactiveItemError("machine", machine.id, machine.name)
            technician = get_or_404(self.technician_repository, "technician", technician_id)
            if not technician.active:
                raise InactiveItemError("technician", technician.id, technician.name)
            if operator_id is not None:
                get_or_404(self.operator_repository, "operator", operator_id)

            service_ = rules.parse_service(service)
            type_ = rules.parse_type(maintenance_type)
            problem_value = rules.validate_problem(type_, problem)

            maintenance = self.maintenance_repository.add(
                MaintenanceModel(
                    machine_id=machine_id,
                    technician_id=technician_id,
                    operator_id=operator_id,
                    started_at=started_at,
                    finished_at=finished_at,
                    service=service_.value,
                    maintenance_type=type_.value,
                    problem=problem_value,
                    description=description,
                )
            )
            for subset_id in subset_ids:
                self._link_subset(maintenance, subset_id)
        return maintenance

    def link_subset(self, maintenance_id: int, subset_id: int) -> SubsetMaintenanceModel:
        """Vincula um subconjunto a uma manutenção já existente."""
        with unit_of_work(self.session):
            maintenance = get_or_404(
                self.maintenance_repository, "maintenance", maintenance_id
            )
            link = self._link_subset(maintenance, subset_id)
        return link

    def _link_subset(
        self, maintenance: MaintenanceModel, subset_id: int
    ) -> SubsetMaintenanceModel:
        """Aplica a regra da mesma máquina e grava o vínculo (sem commit)."""
        subset = get_or_404(self.subset_repository, "subset", subset_id)
        if not subset.active:
            raise InactiveItemError("subset", subset.id, subset.name)
        if subset.machine_id != maintenance.machine_id:
            raise SubsetMachineMismatchError(
                subset.id, subset.machine_id, maintenance.machine_id
            )
        # O UNIQUE do banco também barraria; checar antes dá um erro claro e
        # evita invalidar a transação com um IntegrityError.
        if self.link_repository.search_by_pair(maintenance.id, subset.id) is not None:
            raise DuplicateSubsetLinkError(maintenance.id, subset.id)
        return self.link_repository.add(
            SubsetMaintenanceModel(maintenance_id=maintenance.id, subset_id=subset.id)
        )
