# Architecture

The public browser edits and imports typed JSON scenarios. FastAPI validates lane capacities, risk groups, budget and horizon before executing one bounded simulation at a time. LangGraph separates five stages with narrowly defined inputs. Inventory, earned service and arrivals are computed in a deterministic simulation loop. The policy comparison uses only validated copies of the same demand draws. No procurement messages or orders leave the application.

```mermaid
sequenceDiagram
    participant User
    participant API
    participant Simulation as LangGraph stages
    User->>API: Scenario and simulated supplier network
    API->>Simulation: Validate, forecast, simulate and rank
    Simulation-->>API: Feasible policies and daily stock flows
    API-->>User: Recommendation, comparison and trace
```
