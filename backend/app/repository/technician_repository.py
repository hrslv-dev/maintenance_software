import sqlalchemy as sq
import sqlalchemy.orm as orm

from app.infrastructure.base.base_repository import GenericRepository
from app.models.technician_model import TechnicianModel


class TechnicianRepository(GenericRepository[TechnicianModel]):
    def __init__(self, session: orm.Session) -> None:
        super().__init__(session, TechnicianModel)

    def list_ordered_by_name(self) -> list[TechnicianModel]:
        """Lista todos os técnicos em ordem alfabética, sem filtrar por função.

        O ``id`` desempata nomes iguais.
        """
        stmt = sq.select(TechnicianModel).order_by(
            TechnicianModel.name, TechnicianModel.id
        )
        return list(self.session.scalars(stmt).all())

    def list_by_function(self, function_id: int) -> list[TechnicianModel]:
        """Lista os técnicos que exercem a função técnica informada."""
        stmt = sq.select(TechnicianModel).where(
            TechnicianModel.function_id == function_id
        )
        return list(self.session.scalars(stmt).all())

    def search_by_name_ignore_case(
        self, name: str, exclude_id: int | None = None
    ) -> TechnicianModel | None:
        """Busca um técnico pelo nome, sem diferenciar maiúsculas de minúsculas.

        Considera técnicos inativos também: o nome é único no cadastro inteiro.
        ``exclude_id`` deixa de fora o próprio técnico ao renomeá-lo. Pode haver
        mais de uma linha (o banco não tem UNIQUE aqui); devolve a mais antiga.
        """
        stmt = sq.select(TechnicianModel).where(
            sq.func.lower(TechnicianModel.name) == sq.func.lower(name)
        )
        if exclude_id is not None:
            stmt = stmt.where(TechnicianModel.id != exclude_id)
        return self.session.scalars(stmt.order_by(TechnicianModel.id).limit(1)).first()

    def list_active_ordered_by_name(self) -> list[TechnicianModel]:
        """Lista só os técnicos ativos, em ordem alfabética (usada pela Tela 1)."""
        stmt = (
            sq.select(TechnicianModel)
            .where(TechnicianModel.active.is_(True))
            .order_by(TechnicianModel.name, TechnicianModel.id)
        )
        return list(self.session.scalars(stmt).all())
