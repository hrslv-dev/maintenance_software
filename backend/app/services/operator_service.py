import sqlalchemy.orm as orm

from app.domain.exceptions import DuplicateOperatorError, InvalidOperatorNameError
from app.domain.person_name import normalize_person_name
from app.models.operator_model import OperatorModel
from app.repository.operator_repository import OperatorRepository
from app.services._helpers import unit_of_work


class OperatorService:
    """Casos de uso de operadores.

    Regras de ``create_operator`` (somente da aplicação; no banco,
    ``operators.name`` é só ``VARCHAR(100) NOT NULL``):

    1 a 5. Formato do nome: ver ``app.domain.person_name``.
    6. Sem duplicidade (sem diferenciar maiúsculas de minúsculas).

    Ressalva da regra 6: a checagem é "ler, comparar, gravar". Duas
    transações simultâneas com o mesmo nome podem passar ambas pela leitura.
    Só um índice único no banco fecha essa brecha (decisão de esquema do
    usuário).

    Transação: cada método de escrita é uma unidade de trabalho
    (``unit_of_work``).
    """

    def __init__(
        self,
        session: orm.Session,
        *,
        operator_repository: OperatorRepository | None = None,
    ) -> None:
        self.session = session
        self.operator_repository = operator_repository or OperatorRepository(session)

    def create_operator(self, name: str) -> OperatorModel:
        """Cadastra um operador e devolve o registro gravado (``id``, ``name``).

        Levanta ``InvalidOperatorNameError`` se o nome violar as regras 1 a 5.
        Levanta ``DuplicateOperatorError``, com ``existing_id``, se o nome já
        estiver cadastrado.
        """
        with unit_of_work(self.session):
            normalized = normalize_person_name(
                name, subject="operador", error=InvalidOperatorNameError
            )
            existing = self.operator_repository.search_by_name_ignore_case(normalized)
            if existing is not None:
                raise DuplicateOperatorError(existing.id, existing.name)
            operator = self.operator_repository.add(OperatorModel(name=normalized))
        return operator

    def list_operators(self) -> list[OperatorModel]:
        """Lista todos os operadores em ordem alfabética (``id``, ``name``).

        Sem operadores, devolve a lista vazia. Só leitura: não faz ``commit``
        (ver ``MachineService``).
        """
        return self.operator_repository.list_ordered_by_name()
