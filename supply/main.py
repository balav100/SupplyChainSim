"""Same-origin API for simulation and procurement policy comparisons."""
import asyncio
from pathlib import Path

import pandas as pd
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from starlette.concurrency import run_in_threadpool
from starlette.responses import JSONResponse

from supply.schema import DEFAULT, SKUS, Scenario
from supply.simulate import DATA, run_scenario

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="SupplyChainSim", version="0.1.0")
slot = asyncio.Semaphore(1)


@app.middleware("http")
async def enforce_bounds(request: Request, call_next):
    if request.method == "POST":
        length = request.headers.get("content-length", "")
        if not length.isascii() or not length.isdecimal() or len(length) > 4 or not 0 < int(length) <= 8192:
            return JSONResponse({"detail": "Send a JSON scenario of no more than 8 KB."}, status_code=413)
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/sample")
def sample():
    return {"scenario": DEFAULT, "skus": SKUS, "history": pd.read_csv(DATA).tail(28).to_dict(orient="records")}


@app.post("/api/simulate")
async def simulate(scenario: Scenario, response: Response):
    if slot.locked():
        raise HTTPException(503, "The simulator is busy. Try again shortly.", headers={"Retry-After": "2"})
    async with slot:
        result = await run_in_threadpool(run_scenario, scenario)
    response.headers["Cache-Control"] = "no-store"
    return result


if (ROOT / "web" / "dist").is_dir():
    app.mount("/", StaticFiles(directory=ROOT / "web" / "dist", html=True))
