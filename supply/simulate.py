"""Policy comparison with forecast residual resampling and hard cost constraints."""
from typing import TypedDict
from pathlib import Path

import numpy as np
import pandas as pd
from langgraph.graph import END, START, StateGraph
from sklearn.ensemble import HistGradientBoostingRegressor
from threadpoolctl import threadpool_limits

from supply.schema import Scenario

DATA = Path(__file__).parent / "data" / "demand.csv"
TRIALS = 60
POLICIES = ("Primary only", "Lowest unit cost", "Fastest recovery", "Diversified reserve")


def lag_features(series, day):
    past = series[day - 28:day]
    angle = day * 2 * np.pi / 7
    return [past[-1], past[-7], past[-14], past[-28], np.mean(past[-7:]), np.mean(past), np.sin(angle), np.cos(angle)]


def predict_demand(history, horizon):
    x = np.array([lag_features(history, day) for day in range(28, len(history))])
    y = history[28:]
    validation = 28
    with threadpool_limits(limits=1):
        model = HistGradientBoostingRegressor(max_iter=70, max_leaf_nodes=12, min_samples_leaf=8, random_state=352)
        model.fit(x[:-validation], y[:-validation])
        prediction = np.maximum(0, model.predict(x[-validation:]))
        residuals = y[-validation:] - prediction
        baseline = x[-validation:, 1]
        model.fit(x, y)
        extended = np.pad(history.astype(float), (0, horizon))
        for step in range(len(history), len(extended)):
            extended[step] = max(0, model.predict([lag_features(extended, step)])[0])
    return extended[-horizon:], residuals, {
        "model_mae": float(np.mean(np.abs(residuals))),
        "seasonal_mae": float(np.mean(np.abs(y[-validation:] - baseline))),
        "validation_days": validation,
    }


def trial(scenario, policy, demand):
    suppliers = scenario.suppliers
    days = scenario.horizon
    budget = round(scenario.budget * 100)
    cents = [round(supplier.unit_cost * 100) for supplier in suppliers]
    disrupted = scenario.disruption_start - 1
    down_group = suppliers[0].risk_group
    stock = scenario.initial_stock
    arrivals = np.zeros(days + 22, dtype=int)
    total_orders = np.zeros(len(suppliers), dtype=int)
    purchase = 0
    steps = []
    for day in range(days):
        delivered = int(arrivals[day])
        stock += delivered
        requested = int(demand[day])
        served = min(stock, requested)
        stock -= served
        # Orders use the point forecast and the known fulfillment state only.
        target = int(np.ceil(scenario.forecast[day] * 4))
        on_order = int(arrivals[day + 1:days].sum())
        remaining = max(0, target - stock - on_order)
        order_log = []
        indexes = [0] if policy == "Primary only" else list(range(len(suppliers)))
        if policy == "Fastest recovery":
            indexes.sort(key=lambda i: (suppliers[i].lead_days, cents[i]))
        elif policy != "Primary only":
            indexes.sort(key=lambda i: (cents[i], suppliers[i].lead_days))
        for index in indexes:
            supplier = suppliers[index]
            if day + supplier.lead_days >= days:
                continue
            if disrupted <= day < disrupted + scenario.disruption_days and supplier.risk_group == down_group:
                continue
            capacity = supplier.capacity
            if policy == "Diversified reserve" and index == 0:
                capacity = min(capacity, (remaining * 3 + 4) // 5)
            amount = min(remaining, capacity, (budget - purchase) // max(1, cents[index]))
            if amount > 0:
                total_orders[index] += amount
                purchase += amount * cents[index]
                arrivals[day + supplier.lead_days] += amount
                remaining -= amount
                order_log.append({"supplier": index, "quantity": amount})
        steps.append({
            "day": day + 1, "stock": stock, "demand": requested, "served": served,
            "delivered": delivered, "shortage": requested - served, "orders": order_log,
        })
    return {"steps": steps, "cost_cents": purchase, "total_orders": total_orders.tolist()}


class SimulationInput(Scenario):
    forecast: list[float]


class State(TypedDict, total=False):
    scenario: Scenario
    forecast: list[float]
    residuals: list[float]
    evaluation: dict
    risk: dict
    runs: dict
    alternatives: list[dict]
    recommendation: str
    trace: list[dict]


def monitor(state):
    scenario = state["scenario"]
    history = pd.read_csv(DATA)[scenario.sku].to_numpy()
    prediction, residuals, metrics = predict_demand(history, scenario.horizon)
    return {
        "forecast": (prediction * (1 + scenario.uplift_percent / 100)).tolist(),
        "residuals": np.clip(residuals, *np.quantile(residuals, [.05, .95])).tolist(),
        "evaluation": metrics,
        "trace": [{"stage": "Monitoring", "detail": f"Fit demand models on {len(history)} daily sales totals."}],
    }


def risk(state):
    scenario = state["scenario"]
    group = scenario.suppliers[0].risk_group
    linked = [supplier.name for supplier in scenario.suppliers if supplier.risk_group == group]
    return {
        "risk": {"risk_group": group, "suppliers": linked, "available_backup_capacity": sum(
            supplier.capacity for supplier in scenario.suppliers if supplier.risk_group != group
        )},
        "trace": [*state["trace"], {"stage": "Risk assessment", "detail": f"{len(linked)} suppliers share the primary risk group."}],
    }


def simulate(state):
    scenario = SimulationInput(**state["scenario"].model_dump(), forecast=state["forecast"])
    rng = np.random.default_rng(352)
    shocks = rng.choice(state["residuals"], (TRIALS, scenario.horizon), replace=True)
    demand_cases = np.rint(np.maximum(0, np.array(scenario.forecast) + shocks)).astype(int)
    runs = {policy: [trial(scenario, policy, case) for case in demand_cases] for policy in POLICIES}
    return {"runs": runs, "trace": [*state["trace"], {
        "stage": "Simulation", "detail": f"Compared {len(POLICIES)} policies on {TRIALS} shared demand draws.",
    }]}


def procure(state):
    alternatives = []
    for policy, runs in state["runs"].items():
        shortages = np.array([sum(day["shortage"] for day in run["steps"]) for run in runs])
        demand = np.array([sum(day["demand"] for day in run["steps"]) for run in runs])
        costs = np.array([run["cost_cents"] for run in runs]) / 100
        typical = runs[int(np.argsort(shortages)[len(runs) // 2])]
        alternatives.append({
            "policy": policy, "mean_shortage": round(float(shortages.mean()), 2),
            "p90_shortage": int(np.ceil(np.quantile(shortages, .9))),
            "mean_fill": round(float(np.mean(1 - shortages / np.maximum(demand, 1))), 4),
            "mean_cost": round(float(costs.mean()), 2),
            "max_cost": float(costs.max()),
            "representative": typical,
        })
    return {"alternatives": alternatives, "trace": [*state["trace"], {
        "stage": "Procurement", "detail": "Ranked baseline, priority and reserve routes by simulated shortfall and spend.",
    }]}


def validate(state):
    scenario = state["scenario"]
    budget = round(scenario.budget * 100)
    for batch in state["runs"].values():
        for run in batch:
            if run["cost_cents"] > budget:
                raise ValueError("A policy exceeded its procurement budget.")
            for day in run["steps"]:
                if not 0 <= day["served"] <= day["demand"] or day["stock"] < 0:
                    raise ValueError("Invalid stock-flow identity.")
                for order in day["orders"]:
                    if order["quantity"] > scenario.suppliers[order["supplier"]].capacity:
                        raise ValueError("An order exceeded lane capacity.")
    winner = min(state["alternatives"], key=lambda option: (option["mean_shortage"], option["mean_cost"]))
    return {"recommendation": winner["policy"], "runs": {}, "trace": [*state["trace"], {
        "stage": "Decision validation", "detail": "Checked budget, inventory and daily lane capacity on every trial.",
    }]}


graph = StateGraph(State)
last = START
for key, node in (("monitor", monitor), ("risk", risk), ("simulate", simulate), ("procure", procure), ("validate", validate)):
    graph.add_node(key, node)
    graph.add_edge(last, key)
    last = key
graph.add_edge(last, END)
SIMULATION = graph.compile()


def run_scenario(scenario):
    result = SIMULATION.invoke({"scenario": scenario})
    return {key: result[key] for key in ("forecast", "evaluation", "risk", "alternatives", "recommendation", "trace")}
