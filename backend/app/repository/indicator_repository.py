"""Consultas dos indicadores. Toda contagem é ``GROUP BY`` no banco (RNF06).

Este repository só agrupa e conta. Regras de período e de filtro ficam no
Service e em ``app.domain.indicator_rules``.
"""

import sqlalchemy as sq
import sqlalchemy.orm as orm

from app.domain.indicator_rules import BUSINESS_TZ
from app.models.machine_model import MachineModel
from app.models.maintenance_model import MaintenanceModel
from app.models.operator_model import OperatorModel
from app.models.subset_maintenance_model import SubsetMaintenanceModel
from app.models.subset_model import SubsetModel
from app.models.technician_model import TechnicianModel


class IndicatorRepository:
    def __init__(self, session: orm.Session) -> None:
        self.session = session

    @staticmethod
    def _filtered(stmt, start, end, machine_id, maintenance_type):
        """Aplica período (início inclusivo, fim exclusivo) e filtros opcionais."""
        stmt = stmt.where(MaintenanceModel.started_at >= start, MaintenanceModel.started_at < end)
        if machine_id is not None:
            stmt = stmt.where(MaintenanceModel.machine_id == machine_id)
        if maintenance_type is not None:
            stmt = stmt.where(MaintenanceModel.maintenance_type == maintenance_type)
        return stmt

    def count_by_type(self, start, end, machine_id=None, maintenance_type=None) -> dict[str, int]:
        stmt = self._filtered(
            sq.select(MaintenanceModel.maintenance_type, sq.func.count()),
            start, end, machine_id, maintenance_type,
        ).group_by(MaintenanceModel.maintenance_type)
        return {kind: total for kind, total in self.session.execute(stmt).all()}

    def count_by_month(self, start, end, machine_id=None, maintenance_type=None):
        """(mês local, tipo, total). Só meses com manutenção aparecem."""
        month = sq.func.date_trunc("month", sq.func.timezone(str(BUSINESS_TZ), MaintenanceModel.started_at))
        stmt = self._filtered(
            sq.select(month.label("month"), MaintenanceModel.maintenance_type, sq.func.count()),
            start, end, machine_id, maintenance_type,
        ).group_by(month, MaintenanceModel.maintenance_type)
        return self.session.execute(stmt).all()

    def count_by_machine(self, start, end, machine_id=None, maintenance_type=None):
        stmt = self._filtered(
            sq.select(MachineModel.id, MachineModel.name, sq.func.count())
            .join(MaintenanceModel, MaintenanceModel.machine_id == MachineModel.id),
            start, end, machine_id, maintenance_type,
        ).group_by(MachineModel.id, MachineModel.name)
        return self.session.execute(stmt).all()

    def count_by_subset(self, start, end, machine_id=None, maintenance_type=None):
        """Conta por subconjunto: uma manutenção com 2 subconjuntos soma nos dois."""
        stmt = self._filtered(
            sq.select(SubsetModel.id, SubsetModel.name, MachineModel.name, sq.func.count())
            .join(SubsetMaintenanceModel, SubsetMaintenanceModel.subset_id == SubsetModel.id)
            .join(MaintenanceModel, MaintenanceModel.id == SubsetMaintenanceModel.maintenance_id)
            .join(MachineModel, MachineModel.id == SubsetModel.machine_id),
            start, end, machine_id, maintenance_type,
        ).group_by(SubsetModel.id, SubsetModel.name, MachineModel.name)
        return self.session.execute(stmt).all()

    def count_by_technician(self, start, end, machine_id=None, maintenance_type=None):
        stmt = self._filtered(
            sq.select(TechnicianModel.id, TechnicianModel.name, sq.func.count())
            .join(MaintenanceModel, MaintenanceModel.technician_id == TechnicianModel.id),
            start, end, machine_id, maintenance_type,
        ).group_by(TechnicianModel.id, TechnicianModel.name)
        return self.session.execute(stmt).all()

    def count_by_operator(self, start, end, machine_id=None, maintenance_type=None):
        """Operador ``NULL`` (sem operador) vira uma linha própria, com nome ``None``."""
        stmt = self._filtered(
            sq.select(MaintenanceModel.operator_id, OperatorModel.name, sq.func.count())
            .outerjoin(OperatorModel, OperatorModel.id == MaintenanceModel.operator_id),
            start, end, machine_id, maintenance_type,
        ).group_by(MaintenanceModel.operator_id, OperatorModel.name)
        return self.session.execute(stmt).all()
