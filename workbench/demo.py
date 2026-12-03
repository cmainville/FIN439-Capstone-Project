"""Offline IBM/Portfolio D analysis from derived moments, without raw vendor prices."""
from __future__ import annotations

from datetime import date
import json
from pathlib import Path

import numpy as np
import pandas as pd

import portfolio_engine as project2
from .decision import DecisionPolicy, EvidenceStatus, compare_allocation, decision_gates
from .portfolio import InvestorMandate, PortfolioEstimates
from .reference import ibm_reference


DERIVED_PATH = Path(__file__).resolve().parents[1] / "data" / "demo-derived-moments.json"


def load_demo_moments() -> tuple[PortfolioEstimates, dict]:
    data = json.loads(DERIVED_PATH.read_text(encoding="utf-8"))
    tickers = tuple(data["tickers"])
    if tickers != (*project2.TICKERS, "IBM") or data["adjustment"].find("adjusted close") < 0:
        raise ValueError("Demo model metadata do not match the six-security reference case.")
    means = np.asarray(data["annual_returns"], dtype=float)
    cov = np.asarray(data["annual_covariance"], dtype=float)
    if means.shape != (6,) or cov.shape != (6, 6) or not np.isfinite(means).all() or not np.isfinite(cov).all():
        raise ValueError("Demo moments have invalid dimensions or values.")
    if not np.allclose(cov, cov.T, atol=1e-10) or np.linalg.eigvalsh(cov).min() < -1e-9:
        raise ValueError("Demo covariance matrix is invalid.")
    sd = np.sqrt(np.diag(cov))
    corr = cov / np.outer(sd, sd)
    estimates = PortfolioEstimates(tickers, means, cov, corr,
                                   pd.DataFrame(columns=tickers),
                                   date.fromisoformat(data["observation_start"]),
                                   date.fromisoformat(data["observation_end"]),
                                   data["source"] + " | committed derived statistics",
                                   date.fromisoformat(data["retrieved_at"]),
                                   historical_path_available=False,
                                   observation_count=int(data["observation_count"]))
    return estimates, data


def original_mandate(capital: float = 100000.0) -> InvestorMandate:
    return InvestorMandate(capital, "Long-term flexible growth", 15, "User-defined qualitative risk tolerance",
                           project2.RETURN_FLOOR, project2.TICKERS,
                           stock_tickers=frozenset({"IBM"}), benchmark="VTI")


def demo_allocation(target_ibm_weight: float, *, capital: float = 100000.0,
                    margin_threshold: float = .20, cost_bps: float = 0.0,
                    base_weights: dict[str, float] | None = None,
                    illustrative_stock_cap: float | None = None,
                    valuation: dict | None = None, ai_review_status: str = "pending") -> dict:
    estimates, data = load_demo_moments()
    mandate = original_mandate(capital)
    if illustrative_stock_cap is not None:
        from dataclasses import replace
        mandate = replace(mandate, max_stock_weight=illustrative_stock_cap)
    before = {**(base_weights or project2.STUDENT_PROPOSED), "IBM": 0.0}
    if not 0 <= target_ibm_weight <= before["VTI"]:
        raise ValueError("The IBM sleeve must be funded by available VTI weight.")
    after = {**before, "VTI": before["VTI"] - target_ibm_weight, "IBM": target_ibm_weight}
    comparison = compare_allocation(before, after, estimates, mandate, cost_bps)
    evidence = EvidenceStatus(date(2026, 12, 1), date(2026, 9, 1), date(2026, 9, 1),
                              True, "REVIEW HOLD", ai_review_status, 231.40,
                              asset_type_verified=True, system_validated=False)
    gates = decision_gates(comparison, mandate, DecisionPolicy(margin_threshold,
                           transaction_cost_basis_points=cost_bps), evidence, estimates,
                           valuation or ibm_reference(), "IBM", True)
    exact = data["scenario_results"].get(str(round(target_ibm_weight * 100)))
    if before["VTI"] == project2.STUDENT_PROPOSED["VTI"] and all(before[t] == project2.STUDENT_PROPOSED[t] for t in project2.TICKERS) and exact and abs(target_ibm_weight * 100 - round(target_ibm_weight * 100)) < 1e-9 and round(target_ibm_weight * 100) in {0, 5, 10}:
        comparison["proposed"]["maximum_drawdown"] = exact["maximum_drawdown"]
        comparison["original"]["maximum_drawdown"] = data["scenario_results"]["0"]["maximum_drawdown"]
        comparison["drawdown_change"] = exact["maximum_drawdown"] - data["scenario_results"]["0"]["maximum_drawdown"]
    return {"comparison": comparison, "gates": gates, "data": data,
            "valuation": ibm_reference(), "analysis_date": "2026-12-01",
            "note": "Illustrative analytical moments only; no raw prices redistributed or actionable point-in-time case."}
