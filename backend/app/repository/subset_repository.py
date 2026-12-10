import sqlalchemy as sq
import sqlalchemy.orm as orm

from app.infrastructure.base.base_repository import GenericRepository
from app.models.subset_maintenance_model import SubsetMaintenanceModel
from app.models.subset_model import SubsetModel


class SubsetRepository(GenericRepository[SubsetModel]):
    def __init__(self, session: orm.Session) -> None:
        super().__init__(session, SubsetModel)

    def list_by_machine_id(
        self, machine_id: int, active: bool | None = None
    ) -> list[SubsetModel]:
        """Lista os subconjuntos da máquina informada, em ordem alfabética.

        Com ``active`` informado, filtra por esse valor; com ``None``, devolve
        todos. O ``id`` desempata nomes iguais. Uma máquina inexistente e uma
        máquina sem subconjuntos devolvem a mesma lista vazia; quem precisa
        distinguir os dois casos (o Service) verifica a máquina antes.
        """
        stmt = (
            sq.select(SubsetModel)
            .where(SubsetModel.machine_id == machine_id)
            .order_by(SubsetModel.name, SubsetModel.id)
        )
        if active is not None:
            stmt = stmt.where(SubsetModel.active.is_(active))
        return list(self.session.scalars(stmt).all())

    def list_by_active(self, active: bool) -> list[SubsetModel]:
        """Lista os subconjuntos com ``active`` igual ao informado, em ordem alfabética."""
        stmt = (
            sq.select(SubsetModel)
            .where(SubsetModel.active.is_(active))
            .order_by(SubsetModel.name, SubsetModel.id)
        )
        return list(self.session.scalars(stmt).all())

    def list_by_maintenance_id(self, maintenance_id: int) -> list[SubsetModel]:
        """Lista os subconjuntos vinculados à manutenção informada.

        É o caminho inverso de ``MaintenanceRepository.list_by_subset``: o
        JOIN com ``subsets_maintenance`` percorre o N:N a partir da manutenção.
        """
        stmt = (
            sq.select(SubsetModel)
            .join(SubsetModel.maintenance_links)
            .where(SubsetMaintenanceModel.maintenance_id == maintenance_id)
        )
        return list(self.session.scalars(stmt).all())

    def search_by_name_ignore_case(
        self, machine_id: int, name: str, exclude_id: int | None = None
    ) -> SubsetModel | None:
        """Busca subconjunto pelo nome dentro da máquina, sem diferenciar maiúsculas.

        Inativos incluídos. Nomes iguais em máquinas diferentes não conflitam.
        """
        stmt = sq.select(SubsetModel).where(
            SubsetModel.machine_id == machine_id,
            sq.func.lower(SubsetModel.name) == sq.func.lower(name),
        )
        if exclude_id is not None:
            stmt = stmt.where(SubsetModel.id != exclude_id)
        return self.session.scalars(stmt.order_by(SubsetModel.id).limit(1)).first()

    def count_active_by_machine(self) -> dict[int, int]:
        """Quantos subconjuntos ativos cada máquina tem (uma consulta, GROUP BY)."""
        stmt = (
            sq.select(SubsetModel.machine_id, sq.func.count())
            .where(SubsetModel.active.is_(True))
            .group_by(SubsetModel.machine_id)
        )
        return {machine_id: total for machine_id, total in self.session.execute(stmt).all()}
