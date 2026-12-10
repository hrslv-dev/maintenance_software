import sqlalchemy as sq
import sqlalchemy.orm as orm

from app.infrastructure.base.base_repository import GenericRepository
from app.models.machine_model import MachineModel


class MachineRepository(GenericRepository[MachineModel]):
    def __init__(self, session: orm.Session) -> None:
        super().__init__(session, MachineModel)

    def list_ordered_by_name(self) -> list[MachineModel]:
        """Lista todas as máquinas em ordem alfabética.

        O ``id`` desempata nomes iguais. Sem ele, o PostgreSQL pode devolver
        máquinas de mesmo nome em ordens diferentes a cada consulta.
        A ordem alfabética segue a collation do banco (ver ``SHOW lc_collate``).
        """
        stmt = sq.select(MachineModel).order_by(MachineModel.name, MachineModel.id)
        return list(self.session.scalars(stmt).all())

    def list_by_active(self, active: bool) -> list[MachineModel]:
        """Lista as máquinas com ``active`` igual ao informado, em ordem alfabética."""
        stmt = (
            sq.select(MachineModel)
            .where(MachineModel.active.is_(active))
            .order_by(MachineModel.name, MachineModel.id)
        )
        return list(self.session.scalars(stmt).all())

    def search_by_name_ignore_case(
        self, name: str, exclude_id: int | None = None
    ) -> MachineModel | None:
        """Busca máquina pelo nome, sem diferenciar maiúsculas (inativas incluídas)."""
        stmt = sq.select(MachineModel).where(
            sq.func.lower(MachineModel.name) == sq.func.lower(name)
        )
        if exclude_id is not None:
            stmt = stmt.where(MachineModel.id != exclude_id)
        return self.session.scalars(stmt.order_by(MachineModel.id).limit(1)).first()
