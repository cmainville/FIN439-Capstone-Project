"""Standardized operating-company FCFF DCF for validated manual inputs.

This is not a company-specific integrated three-statement forecast. Amounts are
in one consistent currency unit (for example USD millions); shares use the
matching million-share unit. Forecast cash flows occur at each year end.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from datetime import date
import math


@dataclass(frozen=True)
class DCFInputs:
    ticker: str
    as_of: date
    source_note: str
    currency_unit: str
    shares_unit: str
    revenue: float
    revenue_growth: tuple[float, ...]
    operating_margins: tuple[float, ...]
    tax_rate: float
    depreciation_amortization: tuple[float, ...]
    capital_expenditures: tuple[float, ...]
    working_capital_investment: tuple[float, ...]
    wacc: float
    terminal_growth: float
    cash: float
    operating_cash_reserve: float
    debt: float
    diluted_shares: float
    reference_price: float
    other_claims: float = 0.0
    business_type: str = "operating_company"

    def __post_init__(self) -> None:
        if not all(value.strip() for value in (self.ticker, self.source_note, self.currency_unit, self.shares_unit)):
            raise ValueError("Ticker, input provenance, currency unit, and share unit are required.")
        if self.business_type != "operating_company":
            raise ValueError("Standard operating FCFF is unsupported for this business type, including financial institutions.")
        count = len(self.revenue_growth)
        if count < 2 or any(len(x) != count for x in (self.operating_margins,
                self.depreciation_amortization, self.capital_expenditures,
                self.working_capital_investment)):
            raise ValueError("At least two forecast years and equal-length driver series are required.")
        values = (self.revenue, self.tax_rate, self.wacc, self.terminal_growth,
                  self.cash, self.operating_cash_reserve, self.debt,
                  self.diluted_shares, self.reference_price, self.other_claims,
                  *self.revenue_growth, *self.operating_margins,
                  *self.depreciation_amortization, *self.capital_expenditures,
                  *self.working_capital_investment)
        if not all(isinstance(x, (int, float)) and math.isfinite(x) for x in values):
            raise ValueError("Every material DCF input must be finite.")
        if self.revenue <= 0 or self.diluted_shares <= 0 or self.reference_price <= 0:
            raise ValueError("Revenue, diluted shares and reference price must be positive.")
        if not 0 <= self.tax_rate <= 1 or self.wacc <= 0 or self.terminal_growth <= -1 or self.terminal_growth >= self.wacc:
            raise ValueError("Invalid tax/WACC/terminal growth; terminal growth must be below WACC.")
        if any(g <= -1 for g in self.revenue_growth) or any(abs(m) > 1 for m in self.operating_margins):
            raise ValueError("Growth must exceed -100%; operating margins must be within ±100%.")
        if any(x < 0 for x in (*self.depreciation_amortization, *self.capital_expenditures)):
            raise ValueError("D&A and capex must be nonnegative; negative working-capital investment is allowed.")
        if min(self.cash, self.operating_cash_reserve, self.debt, self.other_claims) < 0 or self.operating_cash_reserve > self.cash:
            raise ValueError("Cash, reserve, debt and other claims must be nonnegative; reserve cannot exceed cash.")


def value_equity(inputs: DCFInputs) -> dict:
    revenue = inputs.revenue
    projected = []
    pv_explicit = 0.0
    for year, (growth, margin, da, capex, delta_nwc) in enumerate(zip(
            inputs.revenue_growth, inputs.operating_margins,
            inputs.depreciation_amortization, inputs.capital_expenditures,
            inputs.working_capital_investment), start=1):
        revenue *= 1 + growth
        ebit = revenue * margin
        nopat = ebit * (1 - inputs.tax_rate)
        fcff = nopat + da - capex - delta_nwc
        pv = fcff / (1 + inputs.wacc) ** year
        projected.append({"year": year, "revenue": revenue, "ebit": ebit,
                          "nopat": nopat, "da": da, "capex": capex,
                          "working_capital_investment": delta_nwc,
                          "fcff": fcff, "pv_fcff": pv})
        pv_explicit += pv
    terminal_fcff = projected[-1]["fcff"] * (1 + inputs.terminal_growth)
    if terminal_fcff <= 0:
        raise ValueError("Nonpositive terminal FCFF cannot support this perpetuity DCF.")
    terminal_value = terminal_fcff / (inputs.wacc - inputs.terminal_growth)
    pv_terminal = terminal_value / (1 + inputs.wacc) ** len(projected)
    enterprise_value = pv_explicit + pv_terminal
    if enterprise_value <= 0:
        raise ValueError("DCF enterprise value is nonpositive under these assumptions.")
    excess_cash = inputs.cash - inputs.operating_cash_reserve
    equity_value = enterprise_value + excess_cash - inputs.debt - inputs.other_claims
    if equity_value <= 0:
        raise ValueError("DCF equity value is nonpositive; per-share margin of safety is undefined.")
    per_share = equity_value / inputs.diluted_shares
    return {"ticker": inputs.ticker, "as_of": inputs.as_of.isoformat(),
            "source_note": inputs.source_note, "currency_unit": inputs.currency_unit,
            "shares_unit": inputs.shares_unit,
            "unit_note": "All monetary amounts use currency_unit; diluted shares must use matching scale.",
            "forecast": projected, "pv_explicit_fcff": pv_explicit,
            "terminal_fcff": terminal_fcff, "terminal_value": terminal_value,
            "pv_terminal": pv_terminal, "terminal_share_of_ev": pv_terminal / enterprise_value,
            "enterprise_value": enterprise_value, "excess_cash": excess_cash,
            "debt": inputs.debt, "other_claims": inputs.other_claims,
            "equity_value": equity_value, "diluted_shares": inputs.diluted_shares,
            "value_per_share": per_share, "reference_price": inputs.reference_price,
            "valuation_upside": per_share / inputs.reference_price - 1,
            "margin_of_safety": 1 - inputs.reference_price / per_share,
            "convention": "Year-end FCFF discounting; terminal FCFF = final FCFF × (1+g). Cash reserve excluded from bridge."}


def value_scenarios(cases: dict[str, DCFInputs]) -> dict[str, dict]:
    if set(cases) != {"bear", "base", "bull"}:
        raise ValueError("Supply explicitly sourced bear, base, and bull inputs.")
    tickers = {case.ticker for case in cases.values()}
    dates = {case.as_of for case in cases.values()}
    if len(tickers) != 1 or len(dates) != 1:
        raise ValueError("Scenarios must use the same security and valuation date.")
    results = {name: value_equity(case) for name, case in cases.items()}
    if not (results["bear"]["value_per_share"] <= results["base"]["value_per_share"] <= results["bull"]["value_per_share"]):
        raise ValueError("Bear/base/bull labels conflict with the calculated value ordering.")
    return results


def sensitivity(inputs: DCFInputs, wacc_values: tuple[float, ...],
                growth_values: tuple[float, ...]) -> list[dict]:
    rows = []
    for rate in wacc_values:
        for growth in growth_values:
            if growth >= rate:
                rows.append({"wacc": rate, "terminal_growth": growth,
                             "value_per_share": None, "reason": "g >= WACC"})
            else:
                result = value_equity(replace(inputs, wacc=rate, terminal_growth=growth))
                rows.append({"wacc": rate, "terminal_growth": growth,
                             "value_per_share": result["value_per_share"]})
    return rows
