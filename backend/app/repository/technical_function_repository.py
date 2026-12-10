import sqlalchemy as sq
import sqlalchemy.orm as orm

from app.infrastructure.base.base_repository import GenericRepository
from app.models.technical_function_model import TechnicalFunctionModel


class TechnicalFunctionRepository(GenericRepository[TechnicalFunctionModel]):
    def __init__(self, session: orm.Session) -> None:
        super().__init__(session, TechnicalFunctionModel)

    def search_by_name(self, name: str) -> TechnicalFunctionModel | None:
        """Busca a função pelo nome exato ou retorna ``None``.

        ``name`` é único no banco, então há no máximo um resultado. A
        comparação diferencia maiúsculas, minúsculas e espaços.
        """
        stmt = sq.select(TechnicalFunctionModel).where(
            TechnicalFunctionModel.name == name
        )
        return self.session.scalars(stmt).one_or_none()

    def list_active(self) -> list[TechnicalFunctionModel]:
        """Lista as funções ativas, as únicas atribuíveis a técnicos."""
        stmt = sq.select(TechnicalFunctionModel).where(
            TechnicalFunctionModel.active.is_(True)
        )
        return list(self.session.scalars(stmt).all())

    def search_by_name_ignore_case(
        self, name: str, exclude_id: int | None = None
    ) -> TechnicalFunctionModel | None:
        """Busca função pelo nome, sem diferenciar maiúsculas (inativas incluídas)."""
        stmt = sq.select(TechnicalFunctionModel).where(
            sq.func.lower(TechnicalFunctionModel.name) == sq.func.lower(name)
        )
        if exclude_id is not None:
            stmt = stmt.where(TechnicalFunctionModel.id != exclude_id)
        return self.session.scalars(stmt.order_by(TechnicalFunctionModel.id).limit(1)).first()

    def list_ordered_by_name(self) -> list[TechnicalFunctionModel]:
        """Lista todas as funções (ativas e inativas) em ordem alfabética."""
        stmt = sq.select(TechnicalFunctionModel).order_by(
            TechnicalFunctionModel.name, TechnicalFunctionModel.id
        )
        return list(self.session.scalars(stmt).all())
