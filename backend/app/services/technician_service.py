import sqlalchemy.orm as orm

from app.domain.exceptions import InactiveFunctionError, InvalidTechnicianNameError
from app.domain.person_name import normalize_person_name
from app.models.technical_function_model import TechnicalFunctionModel
from app.models.technician_model import TechnicianModel
from app.repository.technical_function_repository import TechnicalFunctionRepository
from app.repository.technician_repository import TechnicianRepository
from app.services._helpers import get_or_404, unit_of_work


class TechnicianService:
    """Casos de uso de técnicos.

    Regra aplicada: um técnico só pode RECEBER uma função técnica ativa, tanto
    no cadastro quanto na troca de função. A foreign key do banco só garante
    que a função existe; ela não olha a coluna ``active``.

    Técnicos que já estavam em uma função depois desativada continuam válidos:
    a regra vale apenas no momento de atribuir a função.

    Transação: cada método de escrita é uma unidade de trabalho
    (``unit_of_work``). Os repositories só fazem ``flush``.
    """

    def __init__(
        self,
        session: orm.Session,
        *,
        technician_repository: TechnicianRepository | None = None,
        function_repository: TechnicalFunctionRepository | None = None,
    ) -> None:
        self.session = session
        self.technician_repository = technician_repository or TechnicianRepository(session)
        self.function_repository = function_repository or TechnicalFunctionRepository(session)

    def create_technician(self, name: str, function_id: int) -> TechnicianModel:
        """Cadastra um técnico em uma função existente e ativa.

        O nome segue a mesma regra do operador (``app.domain.person_name``):
        é normalizado (espaços) e precisa ter nome e sobrenome, só letras,
        espaços, hífen e apóstrofo, até 100 caracteres. Se violar a regra,
        levanta ``InvalidTechnicianNameError``. Não há checagem de nome
        duplicado para técnicos.
        """
        with unit_of_work(self.session):
            normalized = normalize_person_name(
                name, subject="técnico", error=InvalidTechnicianNameError
            )
            function = self._get_active_function(function_id)
            technician = self.technician_repository.add(
                TechnicianModel(name=normalized, function_id=function.id)
            )
        return technician

    def change_function(self, technician_id: int, function_id: int) -> TechnicianModel:
        """Move um técnico existente para outra função, que deve estar ativa."""
        with unit_of_work(self.session):
            technician = get_or_404(self.technician_repository, "technician", technician_id)
            function = self._get_active_function(function_id)
            technician.function_id = function.id
            self.session.flush()
        return technician

    def list_technicians(self) -> list[TechnicianModel]:
        """Lista todos os técnicos em ordem alfabética.

        Não filtra pela função: técnicos cuja função foi desativada DEPOIS
        do cadastro continuam válidos e aparecem na lista. A regra de função
        ativa vale só no momento de atribuir a função
        (``create_technician`` e ``change_function``).

        Só leitura: não faz ``commit`` (ver ``MachineService``).
        """
        return self.technician_repository.list_ordered_by_name()

    def _get_active_function(self, function_id: int) -> TechnicalFunctionModel:
        """Retorna a função, garantindo que existe e está ativa."""
        function = get_or_404(self.function_repository, "technical_function", function_id)
        if not function.active:
            raise InactiveFunctionError(function.id, function.name)
        return function
