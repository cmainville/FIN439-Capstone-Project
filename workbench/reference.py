"""Frozen IBM/Portfolio D regression adapters, not an actionable joint case."""
from __future__ import annotations

from datetime import date

from model.valuation import run_analysis
import portfolio_engine as project2

from .decision import EvidenceStatus


def ibm_reference() -> dict:
    analyses = {case: run_analysis(case=case) for case in ("low", "base", "high")}
    values = {case: result["dcf"]["bridge"]["value_per_share"]
              for case, result in analyses.items()}
    base = analyses["base"]
    price = base["inputs"]["market"]["ibm_price_sep1"]
    return {"ticker": "IBM", "as_of": "2026-09-01", "price": price,
            "reference_price": price,
            "value_per_share": values["base"],
            "values_per_share": values, "margin_of_safety": 1 - price / values["base"],
            "valuation_upside": values["base"] / price - 1,
            "wacc": base["wacc_build"]["wacc"],
            "checks": base["checks"], "source_case": "Project 1 frozen September 1, 2026",
            "decision_use": "Historical regression only; not synchronized with Portfolio D data."}


def portfolio_d_reference() -> dict:
    analysis = project2.analyze()
    d = project2.assess(project2.STUDENT_PROPOSED, analysis["full"])
    return {"portfolio_d": d, "process": analysis["process"],
            "source_sha256": analysis["source_sha256"],
            "observation_end": analysis["full"]["end"],
            "retrieved_at": project2.SNAPSHOT_RETRIEVED,
            "decision_use": "Historical regression; REVIEW HOLD remains in force."}


def ibm_portfolio_d_evidence() -> EvidenceStatus:
    """Inherited dates/hold make the combined example explicitly non-actionable."""
    status = project2.analyze()["process"]["status"]
    return EvidenceStatus(analysis_date=date(2026, 10, 22),
                          valuation_as_of=date(2026, 9, 1),
                          reference_price_as_of=date(2026, 9, 1),
                          data_verified=False,
                          implementation_hold=None if status == "NO AUTOMATIC HOLD" else status,
                          ai_review_status="pending", reference_price=231.40)
