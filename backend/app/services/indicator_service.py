from datetime import datetime

import sqlalchemy.orm as orm

from app.domain import maintenance_rules as rules
from app.domain.enums import MaintenanceType
from app.domain.indicator_rules import BUSINESS_TZ, parse_period
from app.repository.indicator_repository import IndicatorRepository


class IndicatorService:
    """Caso de uso do painel de indicadores (só leitura, sem ``commit``).

    Valida o período e o tipo, pede os agrupamentos ao repository e devolve um
    dicionário pronto para o schema. Os totais de corretivas e preventivas são
    calculados por tipo, e o total é a soma deles.
    """

    def __init__(self, session: orm.Session, *, repository: IndicatorRepository | None = None) -> None:
        self.session = session
        self.repository = repository or IndicatorRepository(session)

    def summary(
        self,
        from_month: str,
        to_month: str,
        machine_id: int | None = None,
        maintenance_type: str | None = None,
    ) -> dict:
        period = parse_period(from_month, to_month)
        type_value = rules.parse_type(maintenance_type).value if maintenance_type else None
        args = (period.start, period.end, machine_id, type_value)
        repo = self.repository

        by_type = repo.count_by_type(*args)
        corrective = by_type.get(MaintenanceType.CORRECTIVE.value, 0)
        preventive = by_type.get(MaintenanceType.PREVENTIVE.value, 0)

        months: dict[str, dict[str, int]] = {}
        for month, kind, total in repo.count_by_month(*args):
            key = month.strftime("%Y-%m")
            months.setdefault(key, {"corrective": 0, "preventive": 0})
            field = "corrective" if kind == MaintenanceType.CORRECTIVE.value else "preventive"
            months[key][field] += total

        return {
            "generated_at": datetime.now(BUSINESS_TZ),
            "period": {"from": period.label_from, "to": period.label_to},
            "filters": {"machine_id": machine_id, "type": type_value},
            "totals": {"total": corrective + preventive, "corrective": corrective, "preventive": preventive},
            "by_month": [
                {"month": key, **counts} for key, counts in sorted(months.items())
            ],
            "by_machine": [
                {"id": i, "name": name, "total": total}
                for i, name, total in sorted(repo.count_by_machine(*args), key=lambda r: (-r[2], r[1]))
            ],
            "by_subset": [
                {"id": i, "name": name, "machine_name": machine, "total": total}
                for i, name, machine, total in sorted(repo.count_by_subset(*args), key=lambda r: (-r[3], r[2], r[1]))
            ],
            "by_technician": [
                {"id": i, "name": name, "total": total}
                for i, name, total in sorted(repo.count_by_technician(*args), key=lambda r: (-r[2], r[1]))
            ],
            "by_operator": [
                {"id": i, "name": name, "total": total}
                for i, name, total in sorted(
                    repo.count_by_operator(*args),
                    key=lambda r: (r[0] is None, -r[2], r[1] or ""),
                )
            ],
        }
