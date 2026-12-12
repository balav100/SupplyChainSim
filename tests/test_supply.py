import numpy as np
import pytest
from fastapi.testclient import TestClient

from supply.main import app
from supply.schema import DEFAULT, Scenario
from supply.simulate import SimulationInput, run_scenario, trial


@pytest.fixture(scope="module")
def result():
    return run_scenario(DEFAULT)


def test_scenario_recommendation_and_bounds(result):
    assert len(result["trace"]) == 5
    assert result["risk"]["available_backup_capacity"] == 180
    assert set(result["risk"]["suppliers"]) == {"Northworks", "Merton Goods"}
    assert result["evaluation"]["validation_days"] == 28
    assert result["recommendation"] in {item["policy"] for item in result["alternatives"]}
    assert all(policy["max_cost"] <= DEFAULT.budget for policy in result["alternatives"])


def test_mass_balance_capacity_and_disruption():
    plan = SimulationInput(**DEFAULT.model_dump(), forecast=[200]*DEFAULT.horizon)
    result = trial(plan, "Lowest unit cost", np.repeat(200, plan.horizon))
    previous = plan.initial_stock
    for step in result["steps"]:
        assert previous + step["delivered"] == step["stock"] + step["served"]
        assert step["demand"] == step["served"] + step["shortage"]
        for order in step["orders"]:
            supplier = plan.suppliers[order["supplier"]]
            assert order["quantity"] <= supplier.capacity
            if plan.disruption_start <= step["day"] < plan.disruption_start + plan.disruption_days:
                assert supplier.risk_group != plan.suppliers[0].risk_group
        previous = step["stock"]


def test_no_access_to_future_simulated_demand():
    plan = SimulationInput(**DEFAULT.model_dump(), forecast=[200]*DEFAULT.horizon)
    steady = np.repeat(200, plan.horizon)
    shock = steady.copy()
    shock[12:] = 900
    policy = "Lowest unit cost"
    assert trial(plan, policy, steady)["steps"][:12] == trial(plan, policy, shock)["steps"][:12]


def test_zero_budget_keeps_spend_zero():
    plan = SimulationInput(**{**DEFAULT.model_dump(), "budget": 0}, forecast=[100]*DEFAULT.horizon)
    result = trial(plan, "Fastest recovery", np.repeat(100, plan.horizon))
    assert result["cost_cents"] == 0
    assert sum(day["served"] for day in result["steps"]) == plan.initial_stock


def test_real_sample_and_request_errors():
    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}
        sample = client.get("/api/sample").json()
        assert len(sample["skus"]) == 3 and len(sample["history"]) == 28
        assert all(any(row[sku] > 0 for row in sample["history"]) for sku in sample["skus"])
        response = client.post("/api/simulate", json=sample["scenario"])
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        assert client.post("/api/simulate", json={**sample["scenario"], "budget": -1}).status_code == 422
        assert client.post("/api/simulate", content=b"x"*8193).status_code == 413


def test_unique_suppliers_required():
    with pytest.raises(ValueError, match="unique"):
        Scenario.model_validate({**DEFAULT.model_dump(), "suppliers": [DEFAULT.suppliers[0]]*2})
