# SupplyChainSim · Comparing procurement responses to a shared supplier outage

I built SupplyChainSim to see how alternative purchasing policies behave when multiple suppliers share the same outage and purchasing has a hard budget.

The simulator uses measured UCI retail transactions for historical demand, fits a CPU forecast and compares four policies on 60 identical, forecast-derived demand scenarios. A five-stage LangGraph workflow checks shared risks, inventory, lane capacity, lead times and procurement spend.

For the bundled simulated outage, lowest-cost available sourcing improved mean fill from 38.3% to 50.0% relative to primary-only sourcing while staying within the spend cap. The supplier network and costs are stated scenario assumptions.

GitHub destination · https://github.com/balav100/SupplyChainSim

Public application · Pending hosting and verification.

#SupplyChain #Simulation #OperationsResearch #MachineLearning #LangGraph
