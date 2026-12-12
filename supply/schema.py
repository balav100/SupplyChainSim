"""Validated supplier network and scenario parameters."""
from typing import Annotated, Literal
from pydantic import BaseModel, Field, StringConstraints, model_validator

SKUS = {
    "85123A": "White hanging heart candle holder",
    "22423": "Regency cake stand",
    "85099B": "Jumbo retrospot bag",
}
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


class Supplier(BaseModel):
    name: Name
    risk_group: Name
    capacity: int = Field(ge=1, le=3000)
    lead_days: int = Field(ge=1, le=21)
    unit_cost: float = Field(ge=0.01, le=500, allow_inf_nan=False)


class Scenario(BaseModel):
    sku: Literal["85123A", "22423", "85099B"]
    initial_stock: int = Field(ge=0, le=50_000)
    horizon: int = Field(ge=14, le=45)
    disruption_start: int = Field(ge=1, le=40)
    disruption_days: int = Field(ge=0, le=30)
    uplift_percent: int = Field(ge=-50, le=200)
    budget: float = Field(ge=0, le=2_000_000, allow_inf_nan=False)
    suppliers: Annotated[list[Supplier], Field(min_length=2, max_length=6)]

    @model_validator(mode="after")
    def consistent_network(self):
        if self.disruption_start > self.horizon:
            raise ValueError("The disruption must start within the planning horizon.")
        if len({supplier.name for supplier in self.suppliers}) != len(self.suppliers):
            raise ValueError("Use unique supplier names.")
        return self


DEFAULT = Scenario(
    sku="85123A", initial_stock=350, horizon=28, disruption_start=4, disruption_days=9,
    uplift_percent=15, budget=4600,
    suppliers=[
        Supplier(name="Northworks", risk_group="North freight", capacity=170, lead_days=3, unit_cost=1.10),
        Supplier(name="Merton Goods", risk_group="North freight", capacity=145, lead_days=4, unit_cost=1.24),
        Supplier(name="Westfield Direct", risk_group="West freight", capacity=105, lead_days=2, unit_cost=1.52),
        Supplier(name="Harbor Emergency", risk_group="Air freight", capacity=75, lead_days=1, unit_cost=2.20),
    ],
)
