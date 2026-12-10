import sqlalchemy.orm as orm

from app.domain.exceptions import DuplicateFunctionError, InvalidFunctionNameError
from app.models.technical_function_model import TechnicalFunctionModel
from app.repository.technical_function_repository import TechnicalFunctionRepository
from app.services._helpers import get_or_404, unit_of_work

MAX_FUNCTION_NAME = 50


class TechnicalFunctionService:
    """Casos de uso de funções técnicas (catálogo de cargos dos técnicos).

    Regras (todas aqui, no Service):

    1. O nome tem de 1 a 50 caracteres depois de tirar espaços das pontas e
       reduzir espaços repetidos.
    2. Sem duplicidade, sem diferenciar maiúsculas de minúsculas, inativas
       incluídas. O UNIQUE do banco é exato; esta regra é mais forte.
    3. Não há renomear nem excluir: só criar, listar e ativar/desativar. Uma
       função desativada não pode ser atribuída a técnicos novos.

    Transação: cada método de escrita é uma unidade de trabalho.
    """

    def __init__(
        self,
        session: orm.Session,
        *,
        function_repository: TechnicalFunctionRepository | None = None,
    ) -> None:
        self.session = session
        self.function_repository = function_repository or TechnicalFunctionRepository(session)

    def create_function(self, name: str) -> TechnicalFunctionModel:
        with unit_of_work(self.session):
            normalized = " ".join(name.split())
            if not normalized or len(normalized) > MAX_FUNCTION_NAME:
                raise InvalidFunctionNameError(
                    f"O nome da função deve ter de 1 a {MAX_FUNCTION_NAME} caracteres."
                )
            existing = self.function_repository.search_by_name_ignore_case(normalized)
            if existing is not None:
                raise DuplicateFunctionError(existing.id, existing.name)
            function = self.function_repository.add(
                TechnicalFunctionModel(name=normalized, active=True)
            )
        return function

    def set_active(self, function_id: int, active: bool) -> TechnicalFunctionModel:
        with unit_of_work(self.session):
            function = get_or_404(self.function_repository, "technical_function", function_id)
            function.active = active
            self.session.flush()
        return function

    def list_functions(self) -> list[TechnicalFunctionModel]:
        """Todas as funções em ordem alfabética (o gestor vê as inativas também)."""
        return self.function_repository.list_ordered_by_name()
