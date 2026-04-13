from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List
import yfinance as yf
import numpy as np
import os

from monte_carlo.simulator import MonteCarloSimulator

app = FastAPI(title="FinTwin AI")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── request / response models ──────────────────────────────────────────────────

class Asset(BaseModel):
    symbol: str
    name:   str
    weight: float
    mu:     float
    sigma:  float


class SimulationRequest(BaseModel):
    assets:          List[Asset]
    initial_wealth:  float = 100_000
    annual_expenses: float = 0
    years:           int   = 30
    num_paths:       int   = 1000


# ── stock info endpoint ────────────────────────────────────────────────────────

@app.get("/api/stock/{symbol}")
async def get_stock_info(symbol: str):
    sym = symbol.upper().strip()
    try:
        ticker = yf.Ticker(sym)
        hist   = ticker.history(period="2y")

        if hist.empty:
            raise HTTPException(status_code=404, detail=f"No price data for '{sym}'")

        close = hist["Close"].dropna()
        log_ret = np.log(close / close.shift(1)).dropna()

        mu_annual    = float(log_ret.mean() * 252)
        sigma_annual = float(log_ret.std()  * np.sqrt(252))

        info = ticker.info
        name = (
            info.get("longName")
            or info.get("shortName")
            or sym
        )
        current_price = float(close.iloc[-1])

        # last ~252 trading days for sparkline
        last_year = close.iloc[-252:]

        return {
            "symbol":        sym,
            "name":          name,
            "current_price": round(current_price, 2),
            "mu":            round(mu_annual, 4),
            "sigma":         round(sigma_annual, 4),
            "mu_pct":        round(mu_annual * 100, 2),
            "sigma_pct":     round(sigma_annual * 100, 2),
            "history": {
                "dates":  [str(d.date()) for d in last_year.index],
                "prices": [round(float(p), 2) for p in last_year],
            },
        }

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ── simulation endpoint ────────────────────────────────────────────────────────

@app.post("/api/simulate")
async def run_simulation(req: SimulationRequest):
    try:
        assets = [a.model_dump() for a in req.assets]
        n      = len(assets)
        corr   = np.eye(n).tolist()          # identity correlation (can extend later)

        sim = MonteCarloSimulator(
            assets          = assets,
            correlation_matrix = corr,
            initial_wealth  = req.initial_wealth,
            annual_expenses = req.annual_expenses,
        )
        result = sim.simulate_paths(years=req.years, num_paths=req.num_paths)
        return {"status": "success", **result}

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


# ── serve frontend ─────────────────────────────────────────────────────────────

@app.get("/")
async def frontend():
    return FileResponse(os.path.join("static", "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8080, reload=False)
    # Change port=8080 to port=8000 if 8000 is free
