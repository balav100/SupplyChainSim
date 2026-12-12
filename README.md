---
title: SupplyChainSim
emoji: "📦"
colorFrom: blue
colorTo: yellow
sdk: docker
app_port: 7860
pinned: false
---

# SupplyChainSim

<img src="assets/logo.svg" alt="SupplyChainSim logo" width="64" />

SupplyChainSim compares inventory and procurement policies when several suppliers may share an outage. Input a stock level, budget, demand shock and supplier lanes. The simulator forecasts demand, then evaluates stock flow under the same demand draws for each policy.

## What it does

- Forecasts item demand using daily transaction history and lag features.
- Identifies suppliers that share the primary supplier's risk group.
- Compares primary-only, cheapest-available, fastest and diversified ordering over common demand trials.
- Enforces lead times, per-lane capacity, daily inventory balance and total procurement spend.
- Reports simulated fill, shortfalls, spend, orders and a validated recommendation with an agent trace.

## Architecture and workflow

```mermaid
flowchart LR
    H[Public retail history] --> M[Monitoring and forecasting]
    S[Scenario and network] --> M
    M --> R[Shared-risk assessment] --> Sim[60 common demand draws]
    Sim --> P[Procurement comparison] --> V[Validate capacity and cost]
    V --> UI[Results, stock flow and export]
```

```mermaid
flowchart TD
    A[Choose an item and scenario] --> B[Run simulation]
    B --> C[Compare candidate policies]
    C --> D[Inspect a representative stock flow]
    D --> E[Export results and assumptions]
```

React and TypeScript implement the simulator. FastAPI validates scenario constraints. LangGraph orchestrates monitoring, risk assessment, simulation, procurement comparison and decision validation. The forecast uses scikit-learn gradient boosting, and the simulation uses NumPy.

## Data and assumptions

Historical demand comes from [Online Retail](https://doi.org/10.24432/C5BW33), UCI Machine Learning Repository, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The sample counts positive, non-cancellation quantities for three selected SKUs from June to November 2011, in daily totals. Dates without recorded sales were encoded as zero. `python tools/fetch_data.py` recreates the aggregate from the workbook.

Supplier names, capacities, costs, disruption length and initial inventory are scenario assumptions. The historical sales and simulated future demand are labeled separately. Recorded retail sales may understate demand when inventory was unavailable.

## Run locally

Use Python 3.12 and Node.js 24. With a local virtual environment active:

```sh
python -m pip install -r requirements-dev.txt
npm --prefix web ci
npm --prefix web run build
python -m uvicorn supply.main:app --host 127.0.0.1 --port 3007
```

For Vite development use backend port 3015. For Docker:

```sh
docker build -t supplychainsim .
docker run --rm -p 127.0.0.1:7860:7860 supplychainsim
```

Open `/docs` for FastAPI schema documentation. `GET /api/sample` supplies the default network and item history. `POST /api/simulate` validates up to six supplier lanes and a 14–45 day horizon. `GET /api/health` checks readiness.

## Screenshots

![SupplyChainSim results and input assumptions](docs/screenshots/workspace.png)

[Overview screenshot](docs/screenshots/overview.png) · [Mobile screenshot](docs/screenshots/mobile.png)

## Results and limitations

On the 28-day historical sample validation, the default SKU forecast achieved **121.0-unit MAE** compared with **161.6** for a weekly seasonal-naive baseline. In the default synthetic shock, cheapest available sourcing achieved **50.0% mean fill** versus **38.3%** for primary-only. The default spend cap keeps all alternatives far from complete demand coverage.

The model assumes orders already in transit still arrive through an outage, suppliers are available again after the configured interruption and lost sales do not backorder. Scenario tests depend on these assumptions and the sampled residuals. The app does not place real orders. Consider forecast correction, multi-echelon inventory and empirical supplier outage data in future work.

[Architecture](docs/ARCHITECTURE.md) · [Methodology](docs/METHODOLOGY.md) · [Evaluation](docs/EVALUATION.md) · [Originality](docs/ORIGINALITY_AUDIT.md)

## Public deployment

Production URL pending hosting authorization. See [deployment](docs/DEPLOYMENT.md).
