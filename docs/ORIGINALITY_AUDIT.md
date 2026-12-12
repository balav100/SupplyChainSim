# Originality audit

- [Stockpyl](https://github.com/LarrySnyder/stockpyl) provides inventory and supply-chain methods. [SimPy](https://gitlab.com/team-simpy/simpy) provides generic discrete-event simulation.
- SupplyChainSim focuses on a specific planning problem: substituting suppliers under shared outage groups and a hard spend cap. It compares alternatives under identical residual draws and validates each policy before recommending one.
- A small set of measured retail items feeds the forecasting model. Inventory, cost, capacity and outages are clearly identified as synthetic assumptions.
- The design emphasizes lanes, operational constraints, fulfillment flow, spend and an agent trace. The system computes trades among those measures directly.
