"""Resposta de ``GET /manager/indicators``: só totais e agrupamentos já contados."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class Period(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    from_: str = Field(alias="from")
    to: str


class Totals(BaseModel):
    total: int
    corrective: int
    preventive: int


class MonthPoint(BaseModel):
    month: str
    corrective: int
    preventive: int


class Filters(BaseModel):
    machine_id: int | None
    type: str | None


class NamedCount(BaseModel):
    id: int | None
    name: str | None
    total: int


class SubsetCount(BaseModel):
    id: int
    name: str
    machine_name: str
    total: int


class IndicatorsRead(BaseModel):
    generated_at: datetime
    period: Period
    filters: Filters
    totals: Totals
    by_month: list[MonthPoint]
    by_machine: list[NamedCount]
    by_subset: list[SubsetCount]
    by_technician: list[NamedCount]
    by_operator: list[NamedCount]
