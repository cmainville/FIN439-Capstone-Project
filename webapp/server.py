"""Local-only HTTP layer. Credentials never enter responses or browser assets."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from workbench.ai import AIError
from workbench.config import connection_flags
from workbench.data import DataProviderError, validate_ticker
from .service import (CURATED, ai_interaction, approve_mandate, record_ai_dispositions, calculate_custom_dcf,
                      connection_tests, demo_dashboard, demo_ibm_sensitivity, optimize_portfolio,
                      portfolio_analysis, propose_portfolio, research_lookup, simulate)


STATIC = Path(__file__).resolve().parent / "static"
app = FastAPI(title="FIN43900 Investment Workbench", docs_url=None, redoc_url=None)
app.mount("/static", StaticFiles(directory=STATIC), name="static")


def _safe(call, *args, **kwargs):
    try:
        return call(*args, **kwargs)
    except (ValueError, DataProviderError, AIError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from None
    except Exception as exc:
        # Never expose third-party URLs, headers, request bodies or credential-bearing exceptions.
        raise HTTPException(status_code=503, detail=f"Operation unavailable ({type(exc).__name__}). Retry or use Demo.") from None


@app.get("/")
def index():
    return FileResponse(STATIC / "index.html", media_type="text/html")


@app.get("/api/health")
def health():
    return {"status": "ready", "mode": "Demo"}


@app.get("/api/status")
def status():
    flags = connection_flags()
    return {"mode_default": "Demo", "connections": {name: bool(value) for name, value in flags.items()},
            "sources": {"market_primary": "Alpha Vantage", "market_secondary": "Yahoo Finance",
                        "fundamentals": "SEC EDGAR", "ai": "Purdue GenAI Studio"}}


@app.post("/api/connections/test")
def connections_test():
    return _safe(connection_tests)


@lru_cache(maxsize=1)
def _default_demo():
    return demo_dashboard()


@app.get("/api/demo")
def demo():
    return _safe(_default_demo)


@app.get("/api/search")
def search(q: str = Query(min_length=1, max_length=40)):
    query = q.strip().upper()
    matches = [{"ticker": ticker, **info} for ticker, info in CURATED.items()
               if query in ticker or query in info["name"].upper()]
    if not matches:
        try:
            ticker = validate_ticker(query)
            matches = [{"ticker": ticker, "name": ticker, "type": "Unverified",
                        "role": "Retrieve and verify before investment use"}]
        except ValueError:
            pass
    return {"results": matches[:8], "universe_note": "Curated names and classifications are starting points; live source confirmation is required."}


@app.post("/api/portfolio/analyze")
def analyze(body: dict):
    return _safe(portfolio_analysis, body)


@app.post("/api/portfolio/optimize")
def optimize(body: dict):
    return _safe(optimize_portfolio, body)


@app.post("/api/portfolio/propose")
def propose(body: dict):
    return _safe(propose_portfolio, body)


@app.post("/api/mandate/approve")
def mandate_approval(body: dict):
    return _safe(approve_mandate, body)


@app.get("/api/research/{ticker}")
def research(ticker: str, mode: str = "Demo", refresh: bool = False,
             regenerate_forecast: bool = False):
    return _safe(research_lookup, ticker, mode=mode, refresh=refresh,
                 regenerate_forecast=regenerate_forecast)


@app.post("/api/research/ibm-sensitivity")
def ibm_sensitivity(body: dict):
    return _safe(demo_ibm_sensitivity, float(body.get("wacc_shift_points", 0)),
                 float(body.get("terminal_growth_percent", 2.5)))


@app.post("/api/research/dcf")
def dcf(body: dict):
    return _safe(calculate_custom_dcf, body)


@app.post("/api/simulate")
def simulation(body: dict):
    return _safe(simulate, body)


@app.post("/api/ai")
def ai(body: dict):
    return _safe(ai_interaction, body)


@app.post("/api/ai/dispositions")
def ai_dispositions(body: dict):
    return _safe(record_ai_dispositions, body)
