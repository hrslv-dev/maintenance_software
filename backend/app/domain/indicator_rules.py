"""Regras do período dos indicadores (pura: sem banco nem HTTP).

Período informado em meses (``AAAA-MM``), inclusivo nas duas pontas. Os
limites são em horário de São Paulo, o mesmo fuso usado para mostrar datas.
"""

import re
from dataclasses import dataclass
from datetime import datetime
from zoneinfo import ZoneInfo

from app.domain.exceptions import DomainError

BUSINESS_TZ = ZoneInfo("America/Sao_Paulo")
MAX_MONTHS = 24
_MONTH_RE = re.compile(r"^(\d{4})-(0[1-9]|1[0-2])$")


class InvalidIndicatorFilterError(DomainError):
    """Período ou filtro de indicador inválido."""

    code = "invalid_indicator_filter"


@dataclass(frozen=True)
class Period:
    first_month: tuple[int, int]  # (ano, mês)
    last_month: tuple[int, int]

    @property
    def start(self) -> datetime:
        return datetime(*self.first_month, 1, tzinfo=BUSINESS_TZ)

    @property
    def end(self) -> datetime:
        """Primeiro instante depois do período (exclusivo)."""
        year, month = self.last_month
        if month == 12:
            return datetime(year + 1, 1, 1, tzinfo=BUSINESS_TZ)
        return datetime(year, month + 1, 1, tzinfo=BUSINESS_TZ)

    @property
    def label_from(self) -> str:
        return f"{self.first_month[0]:04d}-{self.first_month[1]:02d}"

    @property
    def label_to(self) -> str:
        return f"{self.last_month[0]:04d}-{self.last_month[1]:02d}"


def _parse_month(value: str, name: str) -> tuple[int, int]:
    match = _MONTH_RE.match(value or "")
    if not match:
        raise InvalidIndicatorFilterError(f"'{name}' deve estar no formato AAAA-MM.")
    return int(match.group(1)), int(match.group(2))


def parse_period(from_month: str, to_month: str) -> Period:
    """Valida o intervalo de meses. Levanta ``InvalidIndicatorFilterError``."""
    first = _parse_month(from_month, "from")
    last = _parse_month(to_month, "to")
    if first > last:
        raise InvalidIndicatorFilterError("O mês inicial não pode ser depois do mês final.")
    months = (last[0] - first[0]) * 12 + (last[1] - first[1]) + 1
    if months > MAX_MONTHS:
        raise InvalidIndicatorFilterError(f"O período pode ter no máximo {MAX_MONTHS} meses.")
    return Period(first_month=first, last_month=last)
