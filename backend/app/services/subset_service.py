import sqlalchemy.orm as orm

from app.domain.catalog_name import normalize_catalog_name
from app.domain.exceptions import DuplicateSubsetError, InvalidSubsetNameError
from app.models.subset_model import SubsetModel
from app.repository.machine_repository import MachineRepository
from app.repository.subset_maintenance_repository import SubsetMaintenanceRepository
from app.repository.subset_repository import SubsetRepository
from app.services._helpers import get_or_404, unit_of_work


class SubsetService:
    """Casos de uso de subconjuntos.

    Regras de cadastro (aplicação):

    1. Nome de 1 a 100 caracteres, após normalizar espaços.
    2. Sem duplicidade dentro da mesma máquina, sem diferenciar maiúsculas,
       inativos incluídos. Nomes iguais em máquinas diferentes são aceitos.

    Um subconjunto só é visível publicamente se ele próprio estiver ativo E a
    máquina também estiver ativa.

    Transação: escritas usam ``unit_of_work``; leituras não fazem ``commit``.
    """

    def __init__(
        self,
        session: orm.Session,
        *,
        subset_repository: SubsetRepository | None = None,
        machine_repository: MachineRepository | None = None,
        link_repository: SubsetMaintenanceRepository | None = None,
    ) -> None:
        self.session = session
        self.subset_repository = subset_repository or SubsetRepository(session)
        self.machine_repository = machine_repository or MachineRepository(session)
        self.link_repository = link_repository or SubsetMaintenanceRepository(session)

    def create_subset(self, machine_id: int, name: str) -> SubsetModel:
        with unit_of_work(self.session):
            machine = get_or_404(self.machine_repository, "machine", machine_id)
            normalized = normalize_catalog_name(
                name, subject="subconjunto", error=InvalidSubsetNameError
            )
            self._ensure_unique_name(machine.id, normalized)
            subset = self.subset_repository.add(
                SubsetModel(machine_id=machine.id, name=normalized, active=True)
            )
        return subset

    def update_subset(self, subset_id: int, *, name: str | None = None) -> SubsetModel:
        with unit_of_work(self.session):
            subset = get_or_404(self.subset_repository, "subset", subset_id)
            if name is not None:
                normalized = normalize_catalog_name(
                    name, subject="subconjunto", error=InvalidSubsetNameError
                )
                self._ensure_unique_name(subset.machine_id, normalized, exclude_id=subset.id)
                subset.name = normalized
            self.session.flush()
        return subset

    def set_active(self, subset_id: int, active: bool) -> SubsetModel:
        with unit_of_work(self.session):
            subset = get_or_404(self.subset_repository, "subset", subset_id)
            subset.active = active
            self.session.flush()
        return subset

    def count_maintenances(self, subset_id: int) -> int:
        return self.link_repository.count_by_subset().get(subset_id, 0)

    def list_manager_by_machine(self, machine_id: int) -> list[tuple[SubsetModel, int]]:
        """Todos os subconjuntos da máquina (ativos e inativos) com contagem."""
        get_or_404(self.machine_repository, "machine", machine_id)
        counts = self.link_repository.count_by_subset()
        return [
            (s, counts.get(s.id, 0))
            for s in self.subset_repository.list_by_machine_id(machine_id)
        ]

    def list_subsets_by_machine(self, machine_id: int) -> list[SubsetModel]:
        """Subconjuntos ATIVOS da máquina, para a lista pública.

        - máquina inexistente: ``NotFoundError``;
        - máquina desativada: ``[]`` (o registro não usa máquina inativa);
        - máquina ativa: só os subconjuntos ativos, em ordem alfabética.
        """
        machine = get_or_404(self.machine_repository, "machine", machine_id)
        if not machine.active:
            return []
        return self.subset_repository.list_by_machine_id(machine_id, active=True)

    def _ensure_unique_name(
        self, machine_id: int, name: str, exclude_id: int | None = None
    ) -> None:
        existing = self.subset_repository.search_by_name_ignore_case(
            machine_id, name, exclude_id=exclude_id
        )
        if existing is not None:
            raise DuplicateSubsetError(existing.id, existing.name)
