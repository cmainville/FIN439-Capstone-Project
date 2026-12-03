"""Independent, standard-library IBM/Portfolio D arithmetic; no production imports.

Run from repository root: python3 scripts/verify_financials_independent.py
Optional private Alpha CSV: --raw /tmp/fin439-alpha-six.csv (never committed).
"""
import argparse
import csv
import hashlib
import json
import math
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAMES = ("software", "consulting", "infrastructure", "financing", "other")
OPERATING = ("software", "consulting", "infrastructure", "other")
OPERATING_ASSETS = ("trade_ar", "other_ar", "inventory", "deferred_costs", "prepaids_other_current")
OPERATING_LIABILITIES = ("accounts_payable", "comp_benefits", "deferred_income", "other_accrued")


def weighted_stats(weights, means, covariance):
    n = len(weights)
    return {
        "annual_arithmetic_return": sum(weights[i] * means[i] for i in range(n)),
        "annualized_volatility": math.sqrt(sum(weights[i] * weights[j] * covariance[i][j]
                                               for i in range(n) for j in range(n))),
        "hhi": sum(w * w for w in weights),
    }


def independent_ibm(x):
    d = x["draft_assumptions"]
    op, cap, bs = d["operating_drivers"], d["working_capital_and_capital"], d["balance_sheet_and_financing"]
    opening = x["opening_june_2026"]
    h1 = x["actuals"]["h1_2026"]["revenue"]
    earlier = x["actuals"]["h1_2025_revenue"]
    fy25 = x["actuals"]["fy2025_revenue"]
    revenue = {name: h1[name] * (fy25[name] - earlier[name]) / earlier[name] for name in NAMES}
    prior = opening.copy()
    periods = []
    for i in range(5):
        if i:
            # FY2027 starts from FY2026 full-year segment sales.
            if i == 1:
                full_year = {name: h1[name] + revenue[name] for name in NAMES}
            revenue = {name: full_year[name] * (1 + d["segment_growth_after_2026"][name][i-1]) for name in NAMES}
            full_year = revenue
        sales = sum(revenue[name] for name in OPERATING)
        cost = sales * (1 - op["operating_gross_margin"][i])
        ebit = sales - cost - sales * op["operating_sga_pct"][i] - sales * op["rnd_pct"][i]
        ebit += sales * (op["ip_income_pct"][i] + op["other_income_pct"][i])
        debt = bs["corporate_debt"][i]
        interest = (prior["corporate_debt"] + debt) / 2 * op["corporate_interest_rate"][i] * (0.5 if i == 0 else 1)
        pretax = ebit + revenue["financing"] * op["financing_pretax_margin"][i] - interest
        tax = op["normalized_nopat_tax_rate"][i]
        depreciation = prior["ppe"] * cap["depreciation_pct_beginning_ppe"][i]
        amortization = prior["intangibles"] * cap["amortization_pct_beginning_intangibles"][i] * (0.5 if i == 0 else 1)
        capex = sales * cap["capex_pct_operating_revenue"][i]
        software = sales * cap["capitalized_software_pct_operating_revenue"][i]
        annualizer = 2 if i == 0 else 1
        base_sales, base_cost = sales * annualizer, cost * annualizer
        nxt = prior.copy()
        nxt.update({
            "trade_ar": base_sales * cap["trade_ar_pct_operating_revenue"][i],
            "other_ar": base_sales * cap["other_ar_pct_operating_revenue"][i],
            "inventory": base_cost * cap["inventory_days_on_operating_cost"][i] / 365,
            "deferred_costs": base_sales * cap["deferred_costs_pct_operating_revenue"][i],
            "prepaids_other_current": base_sales * cap["prepaids_pct_operating_revenue"][i],
            "accounts_payable": base_cost * cap["ap_pct_operating_cost"][i],
            "comp_benefits": base_sales * cap["comp_benefits_pct_operating_revenue"][i],
            "deferred_income": base_sales * cap["deferred_income_pct_operating_revenue"][i],
            "other_accrued": base_sales * cap["other_accrued_pct_operating_revenue"][i],
            "taxes_payable": max(pretax, 0) * tax * annualizer * cap["taxes_payable_pct_income_tax_provision"][i],
            "ppe": prior["ppe"] + capex - depreciation,
            "intangibles": prior["intangibles"] + software - amortization,
            "corporate_debt": debt,
            "financing_receivables": prior["financing_receivables"] * (1 + bs["financing_receivables_growth"][i]),
        })
        nxt["financing_debt"] = nxt["financing_receivables"] * prior["financing_debt"] / prior["financing_receivables"]
        asset_change = sum(nxt[k] - prior[k] for k in OPERATING_ASSETS)
        liability_change = sum(nxt[k] - prior[k] for k in OPERATING_LIABILITIES)
        cfo = pretax * (1-tax) + depreciation + amortization + d["stock_based_compensation"]["forecast_expense_and_noncash_cfo_addback"][i]
        cfo += -asset_change + liability_change + nxt["taxes_payable"] - prior["taxes_payable"]
        cfo -= nxt["financing_receivables"] - prior["financing_receivables"]
        fcff = ebit * (1-tax) + depreciation + amortization - capex - software - asset_change + liability_change
        periods.append({"year": 2026+i, "fcff": fcff, "ebit": ebit, "tax": tax,
                        "cfo": cfo, "capex": capex, "software": software,
                        "delta_corporate_debt": debt-prior["corporate_debt"],
                        "delta_financing_debt": nxt["financing_debt"]-prior["financing_debt"]})
        prior = nxt
    h2 = periods[0]
    market = x["market"]
    season = d["h2_seasonality"]
    pre = season["prevaluation_days"] / season["h2_days"]
    residual = season["residual_days_after_sep1"] / season["h2_days"]
    cash = opening["cash"] + pre * (h2["cfo"] - h2["capex"] - h2["software"]
                                    + h2["delta_corporate_debt"] + h2["delta_financing_debt"])
    debt = opening["corporate_debt"] + pre * h2["delta_corporate_debt"]
    equity_market = market["ibm_price_sep1"] * market["basic_shares_jun30"]
    cost_equity = market["risk_free_rate_sep1"] + market["beta_sep1_third_party_indication"] * market["implied_erp_sep1"]
    cost_debt = market["risk_free_rate_sep1"] + market["single_a_oas_sep1"]
    shield = 1 - d["valuation_assumptions_not_used_in_statements"]["marginal_tax_rate_for_wacc"]
    wacc = (equity_market * cost_equity + debt * cost_debt * shield) / (equity_market + debt)
    asof = date.fromisoformat(x["valuation_date"])
    points = [("Sep-Dec 2026", h2["fcff"] * residual, date(2026, 11, 1))]
    points += [(str(p["year"]), p["fcff"], date(p["year"], 7, 1)) for p in periods[1:]]
    explicit = [{"period": label, "fcff_usd_m": flow, "discount_years": (day-asof).days/365,
                 "pv_usd_m": flow/(1+wacc)**((day-asof).days/365)} for label, flow, day in points]
    growth = d["valuation_assumptions_not_used_in_statements"]["terminal_growth"]
    roic = d["valuation_assumptions_not_used_in_statements"]["terminal_incremental_roic"]
    terminal_ebit = periods[-1]["ebit"] * (1+growth)
    terminal_nopat = terminal_ebit * (1-periods[-1]["tax"])
    terminal_fcff = terminal_nopat * (1-growth/roic)
    terminal_value = terminal_fcff/(wacc-growth)
    terminal_pv = terminal_value/(1+wacc)**((date(2030,12,31)-asof).days/365)
    operating_ev = sum(p["pv_usd_m"] for p in explicit) + terminal_pv
    excess = max(cash + opening["marketable_securities"] - bs["minimum_operating_cash"][0], 0)
    dividend = 1.69 * market["basic_shares_jun30"]
    financing = bs["reported_financing_equity_june"]
    nci = x["reported_non_equity_claims_june"]["nci"]
    equity = operating_ev + financing + excess - debt - dividend - nci
    per_share = equity / market["diluted_shares_h1_proxy"]
    price = market["ibm_price_sep1"]
    return {"wacc": wacc, "explicit_fcff": explicit, "pv_explicit_usd_m": sum(p["pv_usd_m"] for p in explicit),
            "terminal_2031_ebit_usd_m": terminal_ebit, "terminal_nopat_usd_m": terminal_nopat,
            "terminal_fcff_usd_m": terminal_fcff, "terminal_value_usd_m": terminal_value,
            "terminal_pv_usd_m": terminal_pv, "operating_ev_usd_m": operating_ev,
            "bridge": {"estimated_cash_usd_m": cash, "securities_usd_m": opening["marketable_securities"],
                       "minimum_cash_usd_m": bs["minimum_operating_cash"][0], "excess_cash_usd_m": excess,
                       "financing_equity_usd_m": financing, "corporate_debt_usd_m": debt,
                       "dividend_payable_usd_m": dividend, "nci_usd_m": nci,
                       "common_equity_usd_m": equity, "diluted_shares_m": market["diluted_shares_h1_proxy"]},
            "intrinsic_per_share": per_share, "reference_price": price,
            "valuation_upside": per_share/price-1, "margin_of_safety": 1-price/per_share,
            "intrinsic_for_20pct_mos": price/(1-.20)}


def raw_checks(path, moments, scenarios):
    raw = path.read_bytes()
    observed_hash = hashlib.sha256(raw).hexdigest()
    if observed_hash != moments["source_csv_sha256_private"]:
        raise ValueError("Private CSV SHA-256 does not match committed source identity")
    rows = list(csv.DictReader(raw.decode().splitlines()))
    names = moments["tickers"]
    prices = [[float(row[name]) for name in names] for row in rows]
    monthly = [[b/a-1 for a,b in zip(prices[i-1],prices[i])] for i in range(1,len(prices))]
    count = len(monthly)
    means = [12*sum(row[j] for row in monthly)/count for j in range(len(names))]
    covariance = [[12*sum((row[i]-means[i]/12)*(row[j]-means[j]/12) for row in monthly)/(count-1)
                   for j in range(len(names))] for i in range(len(names))]
    checks = {}
    for key, weights in scenarios.items():
        vector = [weights[name] for name in names]
        wealth = peak = 1.0
        worst = 0.0
        for row in monthly:
            wealth *= 1+sum(w*r for w,r in zip(vector,row))
            peak = max(peak,wealth)
            worst = min(worst,wealth/peak-1)
        checks[key] = {**weighted_stats(vector, means, covariance), "maximum_drawdown": worst}
    return {"sha256": observed_hash, "close_rows": len(prices), "monthly_returns": count,
            "observation_start": rows[0]["Date"], "observation_end": rows[-1]["Date"],
            "max_mean_abs_difference": max(abs(a-b) for a,b in zip(means,moments["annual_returns"])),
            "max_cov_abs_difference": max(abs(covariance[i][j]-moments["annual_covariance"][i][j])
                                           for i in range(len(names)) for j in range(len(names))),
            "scenarios": checks}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", type=Path, default=Path("/tmp/fin439-alpha-six.csv"))
    args = parser.parse_args()
    inputs = json.loads((ROOT/"model/inputs.json").read_text())
    moments = json.loads((ROOT/"data/demo-derived-moments.json").read_text())
    original = {"VTI":.40,"VXUS":.25,"XLE":.15,"IWM":.05,"IAU":.15,"IBM":0.0}
    proposal = {**original,"VTI":.35,"IBM":.05}
    scenarios = {"original":original,"proposed_5pct_ibm":proposal}
    output = {"method": "standalone standard-library arithmetic; no production financial imports",
              "source_files": ["model/inputs.json", "data/demo-derived-moments.json"],
              "ibm": independent_ibm(inputs),
              "portfolio": {key:{"weights":weights,**weighted_stats([weights[n] for n in moments["tickers"]],
                          moments["annual_returns"],moments["annual_covariance"])} for key,weights in scenarios.items()},
              "gross_turnover": sum(abs(proposal[n]-original[n]) for n in moments["tickers"]),
              "raw_private_series": raw_checks(args.raw,moments,scenarios) if args.raw.exists() else
                  {"status":"unavailable; raw-series return/covariance/drawdown verification not performed"}}
    for key, target_key in (("original","0"),("proposed_5pct_ibm","5")):
        target = moments["scenario_results"][target_key]
        output["portfolio"][key]["comparison_to_committed"] = {
            "return_difference":output["portfolio"][key]["annual_arithmetic_return"]-target["annual_arithmetic_return"],
            "volatility_difference":output["portfolio"][key]["annualized_volatility"]-target["annualized_volatility"],
            "hhi_difference":output["portfolio"][key]["hhi"]-target["herfindahl_concentration"]}
    print(json.dumps(output,indent=2))


if __name__ == "__main__":
    main()
