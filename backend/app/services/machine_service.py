import sqlalchemy.orm as orm

from app.domain.catalog_name import normalize_catalog_name
from app.domain.exceptions import DuplicateMachineError, InvalidMachineNameError
from app.models.machine_model import MachineModel
from app.repository.machine_repository import MachineRepository
from app.repository.maintenance_repository import MaintenanceRepository
from app.repository.subset_repository import SubsetRepository
from app.services._helpers import get_or_404, unit_of_work


class MachineService:
    """Casos de uso de máquinas.

    Regras de cadastro (aplicação; o banco não tem UNIQUE em ``machines.name``):

    1. Nome de 1 a 100 caracteres, após normalizar espaços.
    2. Sem duplicidade, sem diferenciar maiúsculas, inativas incluídas.

    Desativar uma máquina não altera os subconjuntos dela: a lista pública só
    mostra subconjuntos de máquinas ativas (ver ``SubsetService``).

    Transação: escritas usam ``unit_of_work``; leituras não fazem ``commit``.
    """

    def __init__(
        self,
        session: orm.Session,
        *,
        machine_repository: MachineRepository | None = None,
        maintenance_repository: MaintenanceRepository | None = None,
        subset_repository: SubsetRepository | None = None,
    ) -> None:
        self.session = session
        self.machine_repository = machine_repository or MachineRepository(session)
        self.maintenance_repository = maintenance_repository or MaintenanceRepository(session)
        self.subset_repository = subset_repository or SubsetRepository(session)

    def create_machine(self, name: str) -> MachineModel:
        with unit_of_work(self.session):
            normalized = normalize_catalog_name(
                name, subject="máquina", error=InvalidMachineNameError
            )
            self._ensure_unique_name(normalized)
            machine = self.machine_repository.add(MachineModel(name=normalized, active=True))
        return machine

    def update_machine(self, machine_id: int, *, name: str | None = None) -> MachineModel:
        with unit_of_work(self.session):
            machine = get_or_404(self.machine_repository, "machine", machine_id)
            if name is not None:
                normalized = normalize_catalog_name(
                    name, subject="máquina", error=InvalidMachineNameError
                )
                self._ensure_unique_name(normalized, exclude_id=machine.id)
                machine.name = normalized
            self.session.flush()
        return machine

    def set_active(self, machine_id: int, active: bool) -> MachineModel:
        with unit_of_work(self.session):
            machine = get_or_404(self.machine_repository, "machine", machine_id)
            machine.active = active
            self.session.flush()
        return machine

    def machine_counts(self, machine_id: int) -> tuple[int, int]:
        """(manutenções, subconjuntos ativos) de uma máquina."""
        maintenances = self.maintenance_repository.count_by_machine().get(machine_id, 0)
        active_subsets = self.subset_repository.count_active_by_machine().get(machine_id, 0)
        return maintenances, active_subsets

    def list_manager_view(self) -> list[tuple[MachineModel, int, int]]:
        """Todas as máquinas com (manutenções, subconjuntos ativos). Só leitura."""
        maintenances = self.maintenance_repository.count_by_machine()
        active_subsets = self.subset_repository.count_active_by_machine()
        return [
            (m, maintenances.get(m.id, 0), active_subsets.get(m.id, 0))
            for m in self.machine_repository.list_ordered_by_name()
        ]

    def list_machines(self) -> list[MachineModel]:
        """Todas as máquinas em ordem alfabética (uso interno e gestor)."""
        return self.machine_repository.list_ordered_by_name()

    def list_active_machines(self) -> list[MachineModel]:
        """Só as máquinas ativas, para a lista pública de registro."""
        return self.machine_repository.list_by_active(True)

    def _ensure_unique_name(self, name: str, exclude_id: int | None = None) -> None:
        existing = self.machine_repository.search_by_name_ignore_case(name, exclude_id=exclude_id)
        if existing is not None:
            raise DuplicateMachineError(existing.id, existing.name)
