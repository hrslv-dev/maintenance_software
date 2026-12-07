"""Regras puras de uma manutenção: não acessam banco, ORM nem HTTP.

Cada função recebe valores, devolve o valor a gravar (ou nada) e, se a regra
for violada, levanta uma exceção de ``app.domain.exceptions``. Por não terem
dependências, podem ser testadas sem PostgreSQL e reutilizadas por qualquer
caso de uso. Quem coordena banco e transação é o ``MaintenanceService``.
"""

from datetime import datetime, timedelta, timezone

from app.domain.enums import MaintenanceType, ProblemCategory, ServiceCategory
from app.domain.exceptions import (
    InvalidDescriptionError,
    InvalidMaintenancePeriodError,
    InvalidMaintenanceTypeError,
    InvalidProblemError,
    InvalidServiceError,
)

# Início mais antigo aceito. Barra erros de digitação ("0226") e datas extremas
# que o PostgreSQL grava, mas o ``datetime`` do Python não consegue ler de volta.
EARLIEST_START = datetime(2000, 1, 1, tzinfo=timezone.utc)

# Folga para o relógio de quem envia estar adiantado em relação ao do servidor.
CLOCK_TOLERANCE = timedelta(minutes=5)


def parse_service(value: ServiceCategory | str) -> ServiceCategory:
    """Converte para ``ServiceCategory`` ou levanta ``InvalidServiceError``.

    Mesmo padrão de ``parse_type``: a comparação é exata, diferencia
    maiúsculas/minúsculas e acentos ("reparo" e "Inspecao" são recusados).
    ``None`` e ``""`` também são recusados, pois a coluna é ``NOT NULL``.
    """
    try:
        return ServiceCategory(value)
    except ValueError:
        allowed = ", ".join(s.value for s in ServiceCategory)
        raise InvalidServiceError(
            f"Serviço inválido: {value!r}. Use: {allowed}."
        ) from None


def parse_type(value: MaintenanceType | str) -> MaintenanceType:
    """Converte para ``MaintenanceType`` ou levanta ``InvalidMaintenanceTypeError``."""
    try:
        return MaintenanceType(value)
    except ValueError:
        allowed = ", ".join(t.value for t in MaintenanceType)
        raise InvalidMaintenanceTypeError(
            f"Tipo de manutenção inválido: {value!r}. Use: {allowed}."
        ) from None


def validate_problem(
    maintenance_type: MaintenanceType, problem: ProblemCategory | str | None
) -> str | None:
    """Retorna o valor a gravar em ``problem`` ou levanta ``InvalidProblemError``.

    Espaços nas pontas são removidos. A comparação diferencia maiúsculas e
    minúsculas: "mecânico" é recusado.
    """
    normalized = problem.strip() if isinstance(problem, str) else problem
    if not normalized:  # None, "" ou só espaços
        if maintenance_type is MaintenanceType.CORRECTIVE:
            raise InvalidProblemError("Manutenção corretiva exige o campo problem.")
        return None
    try:
        return ProblemCategory(normalized).value
    except ValueError:
        allowed = ", ".join(p.value for p in ProblemCategory)
        raise InvalidProblemError(
            f"Problema inválido: {problem!r}. Use: {allowed}."
        ) from None


def validate_description(description: str | None) -> None:
    """Recusa ``description`` em branco, sem alterar o valor recebido."""
    if description is None:
        return
    if not isinstance(description, str) or not description.strip():
        raise InvalidDescriptionError(
            "description deve ser um texto não vazio ou None, "
            f"recebido: {description!r}."
        )


def validate_period(
    started_at: datetime, finished_at: datetime, *, now: datetime | None = None
) -> None:
    """Exige início e fim (``datetime`` com fuso), em ordem e na faixa aceita.

    Por que exigir o fuso: o PostgreSQL interpreta um horário SEM fuso no
    fuso da sessão do banco. O mesmo "08:00" viraria instantes diferentes
    conforme a configuração da conexão, sem nenhum erro. Recusar é mais
    seguro do que adivinhar.

    Entre ``datetime`` com fuso, o Python compara instantes: os limites
    estão em UTC, mas valem para qualquer fuso recebido. Basta um piso
    para o início e um teto para o fim, porque o fim não pode ser
    anterior ao início.

    ``now`` existe para testes; omitido, vale o relógio atual em UTC.
    """
    to_check = {"started_at": started_at, "finished_at": finished_at}
    for label, value in to_check.items():
        if not isinstance(value, datetime):
            raise InvalidMaintenancePeriodError(
                f"{label} deve ser data e hora (datetime), recebido: {value!r}."
            )
        if value.utcoffset() is None:
            raise InvalidMaintenancePeriodError(
                f"{label} precisa de fuso horário, "
                "por exemplo 2026-09-14T11:30:00-03:00."
            )
    if finished_at < started_at:
        raise InvalidMaintenancePeriodError(
            "finished_at não pode ser anterior a started_at."
        )
    if started_at < EARLIEST_START:
        raise InvalidMaintenancePeriodError(
            "started_at não pode ser anterior a "
            f"{EARLIEST_START.isoformat()}, recebido: {started_at.isoformat()}."
        )
    current = now if now is not None else datetime.now(timezone.utc)
    if finished_at > current + CLOCK_TOLERANCE:
        raise InvalidMaintenancePeriodError(
            "finished_at não pode estar no futuro, "
            f"recebido: {finished_at.isoformat()}."
        )
