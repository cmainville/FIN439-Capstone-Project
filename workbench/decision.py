"""Allocation simulation and deterministic decision gates; no AI calls or advice."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import math

from .portfolio import (InvestorMandate, PortfolioEstimates, assess, turnover_cost,
                        weight_vector)


@dataclass(frozen=True)
class DecisionPolicy:
    minimum_margin_of_safety: float | None = None
    maximum_volatility_increase: float | None = None
    transaction_cost_basis_points: float = 0.0

    def __post_init__(self) -> None:
        for name in ("minimum_margin_of_safety", "maximum_volatility_increase"):
            value = getattr(self, name)
            if value is not None and (not math.isfinite(value) or value < 0 or value > 1):
                raise ValueError(f"{name} must be an explicit fraction between 0 and 1.")
        if not math.isfinite(self.transaction_cost_basis_points) or self.transaction_cost_basis_points < 0:
            raise ValueError("Transaction cost must be nonnegative basis points.")


@dataclass(frozen=True)
class EvidenceStatus:
    analysis_date: date
    valuation_as_of: date | None
    reference_price_as_of: date | None
    data_verified: bool = False  # Manual evidence attestation; never inferred from numbers.
    implementation_hold: str | None = None
    ai_review_status: str = "pending"  # Phase 02: pending / accepted / unsupported.
    reference_price: float | None = None
    asset_type_verified: bool = True
    system_validated: bool = False
    max_staleness_days: int = 0

    def __post_init__(self) -> None:
        if self.ai_review_status not in {"pending", "accepted", "unsupported"}:
            raise ValueError("Unknown AI review status.")
        if self.reference_price is not None and (not math.isfinite(self.reference_price) or self.reference_price <= 0):
            raise ValueError("Reference price must be positive and finite.")
        if not isinstance(self.max_staleness_days, int) or self.max_staleness_days < 0 or self.max_staleness_days > 30:
            raise ValueError("Maximum valuation/price age must be an explicit 0–30 days.")


def adjust_allocation(before: dict[str, float], ticker: str, target_weight: float,
                      funding_source: str, tickers: tuple[str, ...]) -> dict[str, float]:
    """Fund an increase by selling one asset; reinvest a decrease in that asset."""
    original = weight_vector(before, tickers)
    if ticker not in tickers:
        raise ValueError("Target ticker needs aligned price data.")
    if not math.isfinite(target_weight) or not 0 <= target_weight <= 1:
        raise ValueError("Target weight must be between zero and 100%.")
    revised = {t: float(v) for t, v in zip(tickers, original)}
    difference = target_weight - revised[ticker]
    if math.isclose(difference, 0.0, abs_tol=1e-12):
        return revised
    if funding_source not in tickers or ticker == funding_source:
        raise ValueError("A changed allocation needs a distinct funding ticker with aligned prices.")
    revised[ticker] = target_weight
    revised[funding_source] -= difference
    weight_vector(revised, tickers)  # Reject unfunded or invalid moves; do not normalize.
    return revised


def compare_allocation(before: dict[str, float], after: dict[str, float],
                       estimates: PortfolioEstimates, mandate: InvestorMandate,
                       basis_points: float = 0.0) -> dict:
    """Both portfolios use exactly one aligned monthly-return sample."""
    prior = assess(before, estimates, mandate)
    proposed = assess(after, estimates, mandate)
    costs = turnover_cost(before, after, estimates.tickers, basis_points)
    return {"original": prior, "proposed": proposed,
            "annual_return_change": proposed["verdict"]["annual_return"] - prior["verdict"]["annual_return"],
            "annual_volatility_change": proposed["verdict"]["annual_volatility"] - prior["verdict"]["annual_volatility"],
            "drawdown_change": (None if proposed["maximum_drawdown"] is None else
                                proposed["maximum_drawdown"] - prior["maximum_drawdown"]),
            "turnover": {**costs, "illustrative_dollar_cost": costs["cost_fraction"] * mandate.capital},
            "capital": mandate.capital,
            "issuer_lookthrough": "Direct weights only; ETF issuer overlap unverified."}


def decision_gates(comparison: dict, mandate: InvestorMandate, policy: DecisionPolicy,
                   evidence: EvidenceStatus, estimates: PortfolioEstimates,
                   valuation: dict | None, selected_ticker: str,
                   is_stock: bool) -> dict:
    """Return gates and review posture, never an unapproved trade recommendation."""
    if selected_ticker not in estimates.tickers:
        raise ValueError("Selected security lacks aligned portfolio observations.")
    if selected_ticker in mandate.stock_tickers and not is_stock:
        raise ValueError("Declared direct stock cannot bypass the fundamental gate as an ETF.")
    original = comparison["original"]["verdict"]
    proposed = comparison["proposed"]["verdict"]
    prior_weight = comparison["original"]["weights"][selected_ticker]
    new_weight = comparison["proposed"]["weights"][selected_ticker]
    requires_valuation = is_stock and new_weight > prior_weight + 1e-10
    def recent(day: date | None) -> bool:
        return day is not None and 0 <= (evidence.analysis_date - day).days <= evidence.max_staleness_days
    date_aligned = ((not requires_valuation or recent(evidence.valuation_as_of)) and
                    (not requires_valuation or recent(evidence.reference_price_as_of)) and
                    estimates.observation_end <= evidence.analysis_date and
                    estimates.retrieved_at <= evidence.analysis_date)
    data_gate = "PASS" if date_aligned and evidence.data_verified and evidence.asset_type_verified else "BLOCK: unverified or incompatible dates/data/classification"

    if requires_valuation:
        if valuation is None or policy.minimum_margin_of_safety is None:
            fundamental = "UNRESOLVED: valuation or threshold missing"
        elif (valuation.get("ticker") != selected_ticker or
              valuation.get("as_of") != evidence.valuation_as_of.isoformat() or
              not isinstance(valuation.get("value_per_share"), (int, float)) or
              not isinstance(valuation.get("reference_price"), (int, float)) or
              valuation["value_per_share"] <= 0 or valuation["reference_price"] <= 0 or
              (evidence.reference_price is not None and
               (not isinstance(valuation.get("reference_price"), (int, float)) or
                not math.isclose(valuation["reference_price"], evidence.reference_price, rel_tol=1e-8))) or
              not isinstance(valuation.get("margin_of_safety"), (int, float)) or
              not math.isfinite(valuation["margin_of_safety"]) or
              not math.isclose(valuation["margin_of_safety"],
                               1 - valuation["reference_price"] / valuation["value_per_share"],
                               rel_tol=1e-8, abs_tol=1e-8)):
            fundamental = "BLOCK: valuation identity/date/value mismatch"
        elif valuation["margin_of_safety"] >= policy.minimum_margin_of_safety - 1e-12:
            fundamental = "PASS"
        else:
            fundamental = "BLOCK: insufficient margin of safety"
    elif is_stock:
        fundamental = "N/A: direct-stock allocation did not increase"
    else:
        fundamental = "N/A: ETF allocation has no single-company DCF gate"

    impact = "PASS"
    if policy.maximum_volatility_increase is not None and comparison["annual_volatility_change"] > policy.maximum_volatility_increase + 1e-10:
        impact = "BLOCK: explicit incremental-volatility limit"
    elif comparison["annual_volatility_change"] > 1e-10:
        impact = "INFO: historical volatility increased; no implicit ceiling"
    mandate_gate = "PASS" if proposed["pass"] else "BLOCK: " + "; ".join(proposed["reasons"])
    if is_stock and mandate.max_stock_weight is not None and comparison["proposed"]["weights"][selected_ticker] > mandate.max_stock_weight + 1e-10:
        mandate_gate = "BLOCK: direct-stock limit" if mandate_gate == "PASS" else mandate_gate + "; direct-stock limit"
    hold = "PASS" if evidence.implementation_hold is None else "BLOCK: " + evidence.implementation_hold
    ai_gate = {"accepted": "PASS", "pending": "PENDING: AI evidence review",
               "unsupported": "BLOCK: unsupported material AI finding"}[evidence.ai_review_status]
    gates = {"data_integrity": data_gate, "fundamental": fundamental,
             "portfolio_impact": impact, "mandate": mandate_gate,
             "implementation_hold": hold, "ai_evidence": ai_gate}
    eligible = (data_gate == "PASS" and mandate_gate == "PASS" and
                fundamental in {"PASS", "N/A: ETF allocation has no single-company DCF gate",
                                "N/A: direct-stock allocation did not increase"} and
                not impact.startswith("BLOCK") and hold == "PASS" and ai_gate == "PASS")
    return {"gates": gates,
            "candidate_status": "ELIGIBLE FOR HUMAN REVIEW" if eligible else "NOT DECISION-READY",
            "system_use_posture": "REVIEW FOR APPROVAL" if evidence.system_validated else "DEFER: system validation incomplete",
            "historical_return_note": "Portfolio return is a historical annual arithmetic estimate, not DCF upside or a forecast.",
            "original_mandate_pass": original["pass"]}


def ibm_reference_allocations() -> dict[int, dict[str, float]]:
    """Illustrative D weights only; IBM risk needs aligned IBM adjusted prices."""
    from portfolio_engine import STUDENT_PROPOSED
    return {points: {**STUDENT_PROPOSED, "VTI": STUDENT_PROPOSED["VTI"] - points / 100,
                     "IBM": points / 100} for points in (0, 5, 10)}
