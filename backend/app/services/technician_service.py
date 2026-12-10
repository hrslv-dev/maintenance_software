import sqlalchemy.orm as orm

from app.domain.exceptions import (
    DuplicateTechnicianError,
    InactiveFunctionError,
    InvalidTechnicianNameError,
)
from app.domain.person_name import normalize_person_name
from app.models.technical_function_model import TechnicalFunctionModel
from app.models.technician_model import TechnicianModel
from app.repository.maintenance_repository import MaintenanceRepository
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
        maintenance_repository: MaintenanceRepository | None = None,
    ) -> None:
        self.session = session
        self.technician_repository = technician_repository or TechnicianRepository(session)
        self.function_repository = function_repository or TechnicalFunctionRepository(session)
        self.maintenance_repository = maintenance_repository or MaintenanceRepository(session)

    def create_technician(self, name: str, function_id: int) -> TechnicianModel:
        """Cadastra um técnico em uma função existente e ativa.

        O nome segue a mesma regra do operador (``app.domain.person_name``):
        é normalizado (espaços) e precisa ter nome e sobrenome, só letras,
        espaços, hífen e apóstrofo, até 100 caracteres. Se violar a regra,
        levanta ``InvalidTechnicianNameError``. Nome repetido (sem diferenciar
        maiúsculas, inativos incluídos) levanta ``DuplicateTechnicianError``.
        """
        with unit_of_work(self.session):
            normalized = normalize_person_name(
                name, subject="técnico", error=InvalidTechnicianNameError
            )
            self._ensure_unique_name(normalized)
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

    def update_technician(
        self,
        technician_id: int,
        *,
        name: str | None = None,
        function_id: int | None = None,
    ) -> TechnicianModel:
        """Corrige nome e/ou função. Vale também para técnico inativo.

        Trocar a função exige função ativa (``InactiveFunctionError``).
        """
        with unit_of_work(self.session):
            technician = get_or_404(self.technician_repository, "technician", technician_id)
            if name is not None:
                normalized = normalize_person_name(
                    name, subject="técnico", error=InvalidTechnicianNameError
                )
                self._ensure_unique_name(normalized, exclude_id=technician.id)
                technician.name = normalized
            if function_id is not None:
                technician.function_id = self._get_active_function(function_id).id
            self.session.flush()
        return technician

    def set_active(self, technician_id: int, active: bool) -> TechnicianModel:
        """Ativa ou desativa o técnico. Nada é apagado."""
        with unit_of_work(self.session):
            technician = get_or_404(self.technician_repository, "technician", technician_id)
            technician.active = active
            self.session.flush()
        return technician

    def count_maintenances(self, technician_id: int) -> int:
        """Total de manutenções do técnico (para exibir na área do gestor)."""
        return self.maintenance_repository.count_by_technician().get(technician_id, 0)

    def list_manager_view(self) -> list[tuple[TechnicianModel, int]]:
        """Todos os técnicos (ativos e inativos) com o total de manutenções.

        Uso exclusivo da área do gestor. Só leitura.
        """
        counts = self.maintenance_repository.count_by_technician()
        return [
            (technician, counts.get(technician.id, 0))
            for technician in self.technician_repository.list_ordered_by_name()
        ]

    def list_active_technicians(self) -> list[TechnicianModel]:
        """Só os técnicos ativos, para a lista pública de registro."""
        return self.technician_repository.list_active_ordered_by_name()

    def list_technicians(self) -> list[TechnicianModel]:
        """Lista todos os técnicos em ordem alfabética.

        Não filtra pela função: técnicos cuja função foi desativada DEPOIS
        do cadastro continuam válidos e aparecem na lista. A regra de função
        ativa vale só no momento de atribuir a função
        (``create_technician`` e ``change_function``).

        Só leitura: não faz ``commit`` (ver ``MachineService``).
        """
        return self.technician_repository.list_ordered_by_name()

    def _ensure_unique_name(self, name: str, exclude_id: int | None = None) -> None:
        existing = self.technician_repository.search_by_name_ignore_case(
            name, exclude_id=exclude_id
        )
        if existing is not None:
            raise DuplicateTechnicianError(existing.id, existing.name)

    def _get_active_function(self, function_id: int) -> TechnicalFunctionModel:
        """Retorna a função, garantindo que existe e está ativa."""
        function = get_or_404(self.function_repository, "technical_function", function_id)
        if not function.active:
            raise InactiveFunctionError(function.id, function.name)
        return function
