"""General long-only portfolio math built from Project 2 conventions.

Monthly adjusted prices -> simple returns -> arithmetic annual means and sample
covariance (ddof=1), both multiplied by 12. Historical estimates are not forecasts.
The Project 2 five-ETF grid remains untouched in portfolio_engine.py.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import math

import numpy as np
import pandas as pd
from scipy.optimize import linprog, minimize


@dataclass(frozen=True)
class InvestorMandate:
    capital: float
    objective: str
    horizon_years: int
    risk_tolerance: str  # Qualitative context only; never mapped to a hidden limit.
    annual_return_objective: float
    eligible_universe: tuple[str, ...]
    stock_tickers: frozenset[str] = frozenset()  # Classification in the estimation sample, independent of eligibility.
    max_stock_weight: float | None = None
    max_position_weight: float | None = None
    max_volatility: float | None = None
    benchmark: str | None = None

    def __post_init__(self) -> None:
        if not math.isfinite(self.capital) or self.capital <= 0:
            raise ValueError("Investment capital must be positive and finite.")
        if (not self.objective.strip() or not self.risk_tolerance.strip() or
                not isinstance(self.horizon_years, int) or self.horizon_years <= 0):
            raise ValueError("Objective, risk tolerance, and positive horizon are required.")
        if not math.isfinite(self.annual_return_objective):
            raise ValueError("Annual return objective must be finite.")
        universe = self.eligible_universe
        if not universe or len(set(universe)) != len(universe) or any(not t or t != t.strip() for t in universe):
            raise ValueError("Eligible tickers must be nonempty and unique.")
        if any(not t or t != t.strip() for t in self.stock_tickers):
            raise ValueError("Stock tickers must be nonblank.")
        for name in ("max_stock_weight", "max_position_weight", "max_volatility"):
            value = getattr(self, name)
            upper = math.inf if name == "max_volatility" else 1.0
            if value is not None and (not math.isfinite(value) or value <= 0 or value > upper):
                raise ValueError(f"{name} must be positive, finite, and within its valid range.")
        if self.benchmark is not None and not self.benchmark.strip():
            raise ValueError("Benchmark ticker cannot be blank.")


@dataclass(frozen=True)
class PriceHistory:
    prices: pd.DataFrame
    source: str
    retrieved_at: date
    currencies: dict[str, str]
    adjustment: str = "adjusted_close"

    def __post_init__(self) -> None:
        if not self.source.strip() or self.adjustment != "adjusted_close":
            raise ValueError("Source and adjusted-close convention are required.")
        validate_prices(self.prices)
        if (set(self.currencies) != set(self.prices.columns) or
                any(not code or not code.strip() for code in self.currencies.values()) or
                len(set(self.currencies.values())) != 1):
            raise ValueError("Every ticker needs the same declared investor-currency price series; no implicit FX conversion.")
        if self.retrieved_at < self.prices.index[-1].date():
            raise ValueError("Retrieval date precedes the last observation.")


def validate_prices(prices: pd.DataFrame, minimum_prices: int = 13) -> None:
    """Require complete, ordered, consecutive monthly adjusted-price observations."""
    if not isinstance(prices, pd.DataFrame) or prices.shape[1] < 1 or len(prices) < max(minimum_prices, prices.shape[1] + 2):
        raise ValueError("Need at least 13 monthly prices and more return observations than assets.")
    if not isinstance(prices.index, pd.DatetimeIndex) or prices.index.has_duplicates or not prices.index.is_monotonic_increasing:
        raise ValueError("Dates must be unique, ordered monthly timestamps.")
    if any(not isinstance(c, str) or not c.strip() for c in prices.columns) or prices.columns.has_duplicates:
        raise ValueError("Ticker columns must be unique and nonblank.")
    months = prices.index.to_period("M")
    if months.has_duplicates or not months.equals(pd.period_range(months[0], periods=len(months), freq="M")):
        raise ValueError("Exactly one aligned observation is required for every consecutive month.")
    try:
        values = prices.to_numpy(dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("Adjusted prices must be numeric.") from exc
    if not np.isfinite(values).all() or not (values > 0).all():
        raise ValueError("Adjusted prices must be finite, positive, and complete; no gap filling.")


@dataclass(frozen=True)
class PortfolioEstimates:
    tickers: tuple[str, ...]
    annual_returns: np.ndarray
    annual_covariance: np.ndarray
    correlations: np.ndarray
    monthly_returns: pd.DataFrame
    observation_start: date
    observation_end: date
    source: str
    retrieved_at: date
    hypothetical_stress: bool = False
    historical_path_available: bool = True
    observation_count: int | None = None


def estimate(history: PriceHistory) -> PortfolioEstimates:
    prices = history.prices
    monthly = prices.pct_change(fill_method=None).iloc[1:]
    means = monthly.mean().to_numpy(dtype=float) * 12
    covariance = monthly.cov().to_numpy(dtype=float) * 12
    correlations = monthly.corr().to_numpy(dtype=float)
    if not np.isfinite(means).all() or not np.isfinite(covariance).all():
        raise ValueError("Historical moments are invalid.")
    if (np.diag(covariance) <= 0).any() or not np.isfinite(correlations).all():
        raise ValueError("A security has zero estimated volatility or undefined correlations.")
    if np.linalg.eigvalsh(covariance).min() < -1e-9:
        raise ValueError("Annual covariance is not positive semidefinite.")
    return PortfolioEstimates(tuple(prices.columns), means, covariance, correlations,
                              monthly, prices.index[0].date(), prices.index[-1].date(),
                              history.source, history.retrieved_at)


def weight_vector(weights: dict[str, float], tickers: tuple[str, ...]) -> np.ndarray:
    if not set(weights).issubset(tickers):
        raise ValueError("Weights contain a ticker outside the estimation universe.")
    try:
        vector = np.array([weights.get(t, 0.0) for t in tickers], dtype=float)
    except (TypeError, ValueError) as exc:
        raise ValueError("Weights must be numeric.") from exc
    if not np.isfinite(vector).all() or (vector < -1e-12).any() or (vector > 1 + 1e-12).any():
        raise ValueError("Weights must be finite, long-only percentages.")
    if not math.isclose(float(vector.sum()), 1.0, abs_tol=1e-8):
        raise ValueError("Weights must total 100%; no automatic normalization.")
    return vector


def mandate_verdict(weights: dict[str, float], estimates: PortfolioEstimates,
                    mandate: InvestorMandate) -> dict:
    vector = weight_vector(weights, estimates.tickers)
    reasons: list[str] = []
    for ticker, amount in zip(estimates.tickers, vector):
        if amount > 1e-10 and ticker not in mandate.eligible_universe:
            reasons.append(f"{ticker} is outside the eligible universe")
        if ticker in mandate.stock_tickers and mandate.max_stock_weight is not None and amount > mandate.max_stock_weight + 1e-10:
            reasons.append(f"{ticker} exceeds the direct-stock limit")
        if mandate.max_position_weight is not None and amount > mandate.max_position_weight + 1e-10:
            reasons.append(f"{ticker} exceeds the position limit")
    annual_return = float(vector @ estimates.annual_returns)
    variance = float(vector @ estimates.annual_covariance @ vector)
    if variance < -1e-9:
        raise ValueError("Portfolio variance is negative.")
    volatility = math.sqrt(max(variance, 0.0))
    if annual_return < mandate.annual_return_objective - 1e-10:
        reasons.append("Historical annual arithmetic estimate is below the return objective")
    if mandate.max_volatility is not None and volatility > mandate.max_volatility + 1e-10:
        reasons.append("Historical annualized volatility exceeds the explicit limit")
    return {"pass": not reasons, "reasons": reasons, "annual_return": annual_return,
            "annual_volatility": volatility, "variance": max(variance, 0.0),
            "risk_tolerance_note": "Qualitative preference only; no numerical limit inferred."}


def assess(weights: dict[str, float], estimates: PortfolioEstimates,
           mandate: InvestorMandate) -> dict:
    vector = weight_vector(weights, estimates.tickers)
    verdict = mandate_verdict(weights, estimates, mandate)
    wealth = None
    drawdown = None
    if not estimates.hypothetical_stress and estimates.historical_path_available:
        monthly = estimates.monthly_returns.to_numpy(dtype=float) @ vector
        if (monthly <= -1).any():
            raise ValueError("Historical portfolio return is at or below -100%.")
        wealth = np.r_[1.0, np.cumprod(1 + monthly)]
        drawdown = float((wealth / np.maximum.accumulate(wealth) - 1).min())
    largest = max(zip(estimates.tickers, vector), key=lambda pair: pair[1])
    benchmark = None
    if mandate.benchmark is not None:
        if mandate.benchmark not in estimates.tickers:
            raise ValueError("Benchmark must be in the same aligned estimation sample.")
        index = estimates.tickers.index(mandate.benchmark)
        benchmark = {"ticker": mandate.benchmark,
                     "annual_return": float(estimates.annual_returns[index]),
                     "annual_volatility": math.sqrt(float(estimates.annual_covariance[index, index]))}
    return {"weights": {t: float(v) for t, v in zip(estimates.tickers, vector)},
            "illustrative_dollar_allocations": {t: float(v * mandate.capital) for t, v in zip(estimates.tickers, vector)},
            "verdict": verdict, "correlations": estimates.correlations,
            "wealth_path_per_dollar": wealth,
            "wealth_dates": None if wealth is None else [estimates.observation_start, *estimates.monthly_returns.index.date],
            "ending_wealth_per_dollar": None if wealth is None else float(wealth[-1]),
            "maximum_drawdown": drawdown,
            "herfindahl_concentration": float(vector @ vector),
            "direct_stock_weight": float(sum(v for t, v in zip(estimates.tickers, vector) if t in mandate.stock_tickers)),
            "largest_position": (largest[0], float(largest[1])), "benchmark": benchmark,
            "sample": {"start": estimates.observation_start.isoformat(),
                       "end": estimates.observation_end.isoformat(),
                       "returns": estimates.observation_count if estimates.observation_count is not None else len(estimates.monthly_returns),
                       "source": estimates.source}}


def optimize_min_volatility(estimates: PortfolioEstimates, mandate: InvestorMandate) -> dict:
    """Convex long-only minimum-variance problem using SciPy; no grid explosion."""
    tickers = estimates.tickers
    if not set(mandate.eligible_universe).issubset(tickers):
        raise ValueError("Every eligible ticker needs aligned price history.")
    bounds = []
    for ticker in tickers:
        upper = 1.0 if ticker in mandate.eligible_universe else 0.0
        if mandate.max_position_weight is not None:
            upper = min(upper, mandate.max_position_weight)
        if ticker in mandate.stock_tickers and mandate.max_stock_weight is not None:
            upper = min(upper, mandate.max_stock_weight)
        bounds.append((0.0, upper))
    if sum(upper for _, upper in bounds) < 1 - 1e-10:
        return {"feasible": False, "reason": "Position limits cannot sum to 100%."}
    mu = estimates.annual_returns
    sigma = estimates.annual_covariance
    feasibility = linprog(np.zeros(len(tickers)), A_ub=[-mu],
                          b_ub=[-mandate.annual_return_objective],
                          A_eq=[np.ones(len(tickers))], b_eq=[1.0],
                          bounds=bounds, method="highs")
    if not feasibility.success:
        return {"feasible": False, "reason": "No allocation meets bounds and return objective."}
    solution = minimize(lambda w: float(w @ sigma @ w), feasibility.x,
                        jac=lambda w: 2 * sigma @ w, bounds=bounds,
                        constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1,
                                      "jac": lambda w: np.ones_like(w)},
                                     {"type": "ineq", "fun": lambda w: float(w @ mu - mandate.annual_return_objective),
                                      "jac": lambda w: mu}],
                        method="SLSQP", options={"ftol": 1e-12, "maxiter": 1000})
    if not solution.success:
        raise RuntimeError(f"Optimizer did not converge: {solution.message}")
    weights = dict(zip(tickers, solution.x))
    verdict = mandate_verdict(weights, estimates, mandate)
    if not verdict["pass"]:
        return {"feasible": False, "reason": "; ".join(verdict["reasons"])}
    return {"feasible": True, "weights": weights, "assessment": assess(weights, estimates, mandate)}


def stress_estimates(estimates: PortfolioEstimates,
                     annual_return_shocks: dict[str, float] | None = None,
                     volatility_multipliers: dict[str, float] | None = None) -> PortfolioEstimates:
    """Hypothetical estimate stress; scales covariance axes and keeps correlations."""
    shocks = annual_return_shocks or {}
    multipliers = volatility_multipliers or {}
    if not set(shocks).issubset(estimates.tickers) or not set(multipliers).issubset(estimates.tickers):
        raise ValueError("Stress ticker is outside estimation universe.")
    mu = estimates.annual_returns.copy()
    factors = np.ones(len(mu))
    for ticker, shock in shocks.items():
        if not math.isfinite(shock):
            raise ValueError("Return shock must be finite.")
        mu[estimates.tickers.index(ticker)] += shock
    for ticker, factor in multipliers.items():
        if not math.isfinite(factor) or factor <= 0:
            raise ValueError("Volatility multiplier must be positive and finite.")
        factors[estimates.tickers.index(ticker)] = factor
    covariance = estimates.annual_covariance * np.outer(factors, factors)
    return PortfolioEstimates(estimates.tickers, mu, covariance, estimates.correlations.copy(),
                              estimates.monthly_returns, estimates.observation_start,
                              estimates.observation_end, estimates.source + " | hypothetical stress",
                              estimates.retrieved_at, True, estimates.historical_path_available,
                              estimates.observation_count)


def turnover_cost(before: dict[str, float], after: dict[str, float],
                  tickers: tuple[str, ...], basis_points: float) -> dict:
    if not math.isfinite(basis_points) or basis_points < 0:
        raise ValueError("Transaction cost must be nonnegative basis points.")
    traded = float(np.abs(weight_vector(before, tickers) - weight_vector(after, tickers)).sum())
    return {"one_way_turnover": traded / 2, "total_traded": traded,
            "cost_fraction": traded * basis_points / 10_000}
