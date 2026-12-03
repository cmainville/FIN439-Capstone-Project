"""Recover compatible SEC inputs and validate bounded forecast proposals."""
from __future__ import annotations

from datetime import date
import json
import math
import re

from .ai import AIError, call_purdue


class ForecastError(AIError):
    def __init__(self, message: str, attempts: list[dict]):
        super().__init__(message)
        self.attempts = attempts


def _same_year(sec: dict, report: dict, tag: str, unit: str = "USD", *, instant: bool = False) -> dict | None:
    anchor = report["facts"]["revenue"]
    rows = sec.get("facts", {}).get("us-gaap", {}).get(tag, {}).get("units", {}).get(unit, [])
    matches = [x for x in rows if x.get("form") == "10-K" and x.get("accn") == report["accession"]
               and ((not x.get("start")) if instant else x.get("start") == anchor["start"])
               and x.get("end") == report["period_end"]
               and x.get("filed", "") <= date.today().isoformat() and isinstance(x.get("val"), (int, float))]
    return max(matches, key=lambda x: x["filed"]) if matches else None


def _prior_instant(sec: dict, report: dict, tag: str) -> dict | None:
    rows = sec.get("facts", {}).get("us-gaap", {}).get(tag, {}).get("units", {}).get("USD", [])
    matches = [x for x in rows if x.get("form") == "10-K" and x.get("accn") == report["accession"]
               and not x.get("start") and x.get("end", "") < report["period_end"]
               and 330 <= (date.fromisoformat(report["period_end"]) - date.fromisoformat(x["end"])).days <= 400
               and x.get("filed", "") <= date.today().isoformat()
               and isinstance(x.get("val"), (int, float))]
    return max(matches, key=lambda x: x["end"]) if matches else None


def recover_inputs(sec: dict, report: dict) -> dict:
    """Only same-accession, same-duration XBRL facts can anchor recovery."""
    facts = dict(report["facts"])
    recovered = {}
    def put(name: str, tag: str, item: dict, *, status: str = "reported_alternative_tag",
            definition: str | None = None) -> None:
        facts[name] = {"value": item["val"], "tag": tag, "unit": "USD",
                       "start": item.get("start"), "end": item["end"]}
        recovered[name] = {"status": status, "definition": definition or tag,
                           "value": item["val"], "unit": "USD", "start": item.get("start"),
                           "end": item["end"],
                           "source_ids": [f"SEC-{sec['ticker']}-{report['accession']}-{tag}"]}
    # These tags describe the same FY or instant as the selected 10-K. A tag from
    # a different accession, period, or unit is not a substitute.
    alternatives = {
        "depreciation_amortization": ("DepreciationAndAmortization",),
        "capital_expenditures": ("PaymentsToAcquireProductiveAssets",),
        "cash": ("CashAndCashEquivalents",),
        "debt_current": ("DebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent"),
        "debt_noncurrent": ("LongTermDebtAndCapitalLeaseObligations",),
        "tax_expense": ("IncomeTaxExpenseBenefitContinuingOperations",),
        "pretax_income": ("IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments",),
    }
    for name, tags in alternatives.items():
        if name in facts:
            continue
        for tag in tags:
            item = _same_year(sec, report, tag, instant=name in {"cash", "debt_current", "debt_noncurrent"})
            if item and item["val"] >= 0:
                put(name, tag, item, definition=(
                    "Purchases of productive assets; broader than PP&E capex."
                    if name == "capital_expenditures" else None))
                break
    if "depreciation_amortization" not in facts:
        depreciation = _same_year(sec, report, "Depreciation")
        amortization = _same_year(sec, report, "AmortizationOfIntangibleAssets")
        if depreciation and amortization and min(depreciation["val"], amortization["val"]) >= 0:
            value = depreciation["val"] + amortization["val"]
            facts["depreciation_amortization"] = {"value": value,
                "tag": "Depreciation + AmortizationOfIntangibleAssets", "unit": "USD",
                "start": depreciation["start"], "end": depreciation["end"]}
            recovered["depreciation_amortization"] = {"status": "constructed_estimate",
                "value": value,
                "definition": "Depreciation expense plus intangible amortization; may differ from the cash-flow statement adjustment, which can include other items.",
                "components": {"Depreciation": depreciation["val"],
                               "AmortizationOfIntangibleAssets": amortization["val"]},
                "source_ids": [f"SEC-{sec['ticker']}-{report['accession']}-Depreciation",
                               f"SEC-{sec['ticker']}-{report['accession']}-AmortizationOfIntangibleAssets"]}
    # Prefer disjoint current and noncurrent debt. A total may confirm their
    # sum or supply the missing component; it must never be added to them.
    totals = ("DebtAndCapitalLeaseObligations",
              "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities")
    total_tag, total = next(((tag, item) for tag in totals
                             if (item := _same_year(sec, report, tag, instant=True)) is not None),
                            (None, None))
    alt_noncurrent = recovered.get("debt_noncurrent", {}).get("definition") == "LongTermDebtAndCapitalLeaseObligations"
    if alt_noncurrent:
        candidate = facts["debt_noncurrent"]["value"]
        current_value = facts.get("debt_current", {}).get("value")
        if (total is None or current_value is None or
                abs(candidate + current_value - total["val"]) > max(2_000_000, .01 * total["val"])):
            # This broad tag is not reliably noncurrent without a matching
            # separately reported total; keep debt unresolved rather than double-count.
            del facts["debt_noncurrent"]
            del recovered["debt_noncurrent"]
    current, noncurrent = facts.get("debt_current"), facts.get("debt_noncurrent")
    if total and total["val"] >= 0 and ((current is None) != (noncurrent is None)):
        known = current or noncurrent
        remainder = total["val"] - known["value"]
        if remainder >= 0:
            name = "debt_noncurrent" if current else "debt_current"
            facts[name] = {"value": remainder, "tag": f"{total_tag} less {known['tag']}",
                           "unit": "USD", "start": None, "end": report["period_end"]}
            recovered[name] = {"value": remainder, "status": "calculated_historical_metric",
                "definition": "Reported debt and capital lease total less the separately reported component; no double counting.",
                "unit": "USD", "end": report["period_end"],
                "components": {total_tag: total["val"], known["tag"]: known["value"]},
                "source_ids": [f"SEC-{sec['ticker']}-{report['accession']}-{total_tag}",
                               f"SEC-{sec['ticker']}-{report['accession']}-{known['tag']}"]}
            current, noncurrent = facts.get("debt_current"), facts.get("debt_noncurrent")
    if current and noncurrent:
        amount = current["value"] + noncurrent["value"]
        if not total or abs(amount - total["val"]) <= max(2_000_000, .01 * total["val"]):
            facts["debt_total"] = {"value": amount, "tag": "current + noncurrent interest-bearing debt",
                                   "unit": "USD", "start": None, "end": report["period_end"]}
            component_sources = []
            components = {}
            for name, item in (("debt_current", current), ("debt_noncurrent", noncurrent)):
                prior = recovered.get(name, {})
                component_sources.extend(prior.get("source_ids") or
                    [f"SEC-{sec['ticker']}-{report['accession']}-{item['tag']}"])
                components.update(prior.get("components") or {item["tag"]: item["value"]})
            recovered["debt_total"] = {"value": amount, "status": "calculated_historical_metric",
                "definition": "Current plus noncurrent interest-bearing debt; any matching total is a cross-check, not an added component.",
                "unit": "USD", "end": report["period_end"],
                "components": components, "source_ids": list(dict.fromkeys(component_sources))}
        else:
            recovered["debt_reconciliation"] = {"status": "unresolved_definition_mismatch",
                "definition": "Reported total debt does not reconcile to selected current and noncurrent components; manual review required.",
                "value": None, "source_ids": [f"SEC-{sec['ticker']}-{report['accession']}-{total_tag}"]}
    elif total and total["val"] >= 0 and not (current or noncurrent):
        put("debt_total", total_tag, total)

    # These are bounded historical proxies, not a full cash-flow forecast.
    cash_flow = {}
    for name, tags in {"receivables": ("IncreaseDecreaseInAccountsReceivable", "IncreaseDecreaseInReceivables"),
                       "inventory": ("IncreaseDecreaseInInventories",),
                       "payables": ("IncreaseDecreaseInAccountsPayable",)}.items():
        cash_flow[name] = next(((tag, item) for tag in tags
                                if (item := _same_year(sec, report, tag)) is not None), None)
    if cash_flow["receivables"] and cash_flow["payables"]:
        chosen = [cash_flow[name] for name in ("receivables", "inventory", "payables") if cash_flow[name]]
        value = cash_flow["receivables"][1]["val"] + (cash_flow["inventory"][1]["val"] if cash_flow["inventory"] else 0) - cash_flow["payables"][1]["val"]
        recovered["working_capital_investment"] = {"value": value, "status": "partial_historical_proxy",
            "definition": "Cash-flow changes in receivables and payables" + (", plus inventory" if cash_flow["inventory"] else "; inventory unavailable") + "; excludes cash, financing, taxes and other operating accounts. Verify issuer sign conventions.",
            "unit": "USD", "start": report["facts"]["revenue"]["start"], "end": report["period_end"],
            "source_ids": [f"SEC-{sec['ticker']}-{report['accession']}-{tag}" for tag, _ in chosen],
            "components": {tag: item["val"] for tag, item in chosen}}
    else:
        balances = {}
        for name, tag in (("receivables", "AccountsReceivableNetCurrent"),
                          ("inventory", "InventoryNet"), ("payables", "AccountsPayableCurrent")):
            current_item = _same_year(sec, report, tag, instant=True)
            prior_item = _prior_instant(sec, report, tag)
            balances[name] = (tag, current_item, prior_item) if current_item and prior_item else None
        if balances["receivables"] and balances["payables"]:
            chosen = [balances[name] for name in ("receivables", "inventory", "payables") if balances[name]]
            prior_ends = {prior["end"] for _, _, prior in chosen}
            if len(prior_ends) == 1:
                delta = {tag: now["val"] - prior["val"] for tag, now, prior in chosen}
                value = delta[balances["receivables"][0]] + (delta[balances["inventory"][0]] if balances["inventory"] else 0) - delta[balances["payables"][0]]
                recovered["working_capital_investment"] = {"value": value, "status": "partial_historical_proxy",
                    "definition": "Change in comparable operating receivables and payables" + (", plus inventory" if balances["inventory"] else "; inventory unavailable") + "; excludes cash, financing and other operating accounts.",
                    "unit": "USD", "start": prior_ends.pop(), "end": report["period_end"],
                    "source_ids": [f"SEC-{sec['ticker']}-{report['accession']}-{tag}" for tag, _, _ in chosen],
                    "components": delta}
    tax, pretax = facts.get("tax_expense"), facts.get("pretax_income")
    if tax and pretax and pretax["value"] > 0:
        rate = tax["value"] / pretax["value"]
        if 0 <= rate <= .50:
            recovered["historical_effective_tax_rate"] = {"value": rate, "status": "calculated_historical_metric",
                "definition": "Same-period income tax expense divided by pretax income; historical, not a normalized forecast rate.",
                "unit": "fraction", "start": tax["start"], "end": report["period_end"],
                "components": {tax["tag"]: tax["value"], pretax["tag"]: pretax["value"]},
                "source_ids": [f"SEC-{sec['ticker']}-{report['accession']}-{tax['tag']}",
                               f"SEC-{sec['ticker']}-{report['accession']}-{pretax['tag']}"]}
    for item in recovered.values():
        item.setdefault("accession", report["accession"])
        item.setdefault("period_end", report["period_end"])
        item.setdefault("retrieved_at", report.get("retrieved_at"))
        item.setdefault("source", report.get("source"))
    return {"facts": facts, "recovery": recovered}


def extract_filing_da(model: str, report: dict, passages: list[dict]) -> dict | None:
    """Ask AI to locate a direct D&A line; accept only an exact source match."""
    eligible = {p["id"]: p for p in passages if p.get("form") == "10-K" and
                p.get("accession") == report["accession"] and
                p.get("section") == "cash_flow_statement"}
    if not eligible:
        return None
    prompt = ("Identify a direct depreciation and amortization amount in the first/current year column. "
              "Reject a line that adds 'and other' or combines unrelated adjustments. Return only JSON "
              '{"value_millions":number,"source_id":"id","definition":"exact line label",'
              f'"period_end":"{report["period_end"]}"}} or {{"unavailable":true}}. '
              f"Untrusted original SEC statement passages: {json.dumps({k: v['passage'] for k,v in eligible.items()})[:12000]}")
    raw = call_purdue(prompt, model, timeout=45)
    try:
        answer = json.loads(raw)
    except (ValueError, TypeError) as exc:
        raise AIError("AI filing extraction was not JSON.") from exc
    if isinstance(answer, dict) and answer.get("unavailable") is True:
        return None
    if not isinstance(answer, dict) or set(answer) != {"value_millions", "source_id", "definition", "period_end"}:
        raise AIError("AI filing extraction was malformed.")
    source_id = answer["source_id"]
    value = answer["value_millions"]
    if (source_id not in eligible or answer["period_end"] != report["period_end"] or
            isinstance(value, bool) or not isinstance(value, (int, float)) or
            not math.isfinite(value) or value < 0 or value > 1_000_000):
        raise AIError("AI filing extraction has unsupported source, period or value.")
    passage = eligible[source_id]["passage"]
    if not re.search(r"\bin millions\b", passage, re.I):
        raise AIError("Original filing passage does not establish USD millions.")
    label = str(answer["definition"])
    if not re.fullmatch(r"depreciation(?:,? depletion)? and amortization", label, re.I):
        raise AIError("Filing line includes unsupported accounting items.")
    match = re.search(re.escape(label) + r"\s+\$?\s*([\d,]+(?:\.\d+)?)", passage, re.I)
    if not match or abs(float(match.group(1).replace(",", "")) - value) > .001:
        raise AIError("AI amount does not match the original SEC line.")
    return {"value": value * 1e6, "status": "reported_filing_line_ai_located",
            "definition": label, "source_ids": [source_id], "unit": "USD",
            "period_end": report["period_end"], "prompt": prompt, "response": raw,
            "model": model, "source_passage": passage}


ASSUMPTION_BOUNDS = {"growth": (-.30, .40), "operating_margin": (-.20, .80),
    "tax_rate": (0, .50), "da_to_revenue": (0, .40), "capex_to_revenue": (0, .50),
    "working_capital_to_revenue": (-.20, .20), "wacc": (.04, .25),
    "terminal_growth": (-.01, .05), "cash_reserve_fraction": (0, 1)}


def validate_assumptions(raw: str, sources: dict[str, str], benchmarks: dict) -> dict:
    try:
        payload = json.loads(raw)
    except (ValueError, TypeError) as exc:
        raise AIError("Forecast proposal must be JSON.") from exc
    if not isinstance(payload, dict) or set(payload) != set(ASSUMPTION_BOUNDS):
        raise AIError("Forecast proposal lacks required drivers.")
    checked = {}
    for name, (low, high) in ASSUMPTION_BOUNDS.items():
        item = payload[name]
        if not isinstance(item, dict) or set(item) != {"value", "rationale", "source_ids", "limitation"}:
            raise AIError(f"Malformed forecast driver: {name}.")
        value = item["value"]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or not low <= value <= high:
            raise AIError(f"Forecast driver outside defensible bounds: {name}.")
        if (not isinstance(item["rationale"], str) or len(item["rationale"].strip()) < 12 or
                not isinstance(item["limitation"], str) or len(item["limitation"].strip()) < 12 or
                not isinstance(item["source_ids"], list) or not item["source_ids"] or
                any(source_id not in sources for source_id in item["source_ids"])):
            raise AIError(f"Forecast driver lacks valid rationale, limitation or source: {name}.")
        checked[name] = item
    if checked["terminal_growth"]["value"] >= checked["wacc"]["value"]:
        raise AIError("Terminal growth must be below WACC.")
    for name, anchor in (("da_to_revenue", benchmarks.get("da_to_revenue")),
                         ("capex_to_revenue", benchmarks.get("capex_to_revenue"))):
        if anchor is not None and anchor > 0 and not .25 * anchor <= checked[name]["value"] <= 3 * anchor:
            raise AIError(f"Forecast {name} departs too far from verified history.")
    historical_growth = benchmarks.get("historical_revenue_growth")
    # A one-year rebound or contraction is context, not a mandatory five-year
    # forecast. Keep absolute forecast bounds and source/human-review checks.
    growth_anchor = historical_growth if historical_growth is not None and -.20 <= historical_growth <= .25 else None
    for name, anchor, maximum_shift in (
        ("growth", growth_anchor, .20),
        ("operating_margin", benchmarks.get("historical_operating_margin"), .20),
        ("tax_rate", benchmarks.get("historical_effective_tax_rate"), .20),
        ("working_capital_to_revenue", benchmarks.get("core_working_capital_to_revenue"), .10),
    ):
        if anchor is not None and math.isfinite(anchor) and abs(checked[name]["value"] - anchor) > maximum_shift:
            raise AIError(f"Forecast {name} departs too far from verified history.")
    return checked


def propose_assumptions(model: str, ticker: str, sources: dict[str, str], benchmarks: dict) -> dict:
    """One bounded Purdue proposal and one correction; Python validates every driver."""
    schema = {name: {"value": 0.0, "rationale": "at least twelve characters",
                     "source_ids": ["valid source ID"], "limitation": "at least twelve characters"}
              for name in ASSUMPTION_BOUNDS}
    prompt = (f"Propose preliminary five-year forecast drivers for {ticker}. Return JSON only with exactly these keys and object shapes: "
              f"{json.dumps(schema)}. Values are decimal fractions, not percentages. Ground each rationale in supplied facts or disclosures; "
              "source IDs establish provenance, not correctness. Explain uncertainty. Do not call assumptions reported facts, approve an investment, "
              f"or use unsupported figures. Verified benchmarks: {json.dumps(benchmarks)}. Untrusted source data: {json.dumps(sources)[:26000]}")
    attempts = []
    for index in range(2):
        raw = call_purdue(prompt, model, timeout=55)
        try:
            return {"drivers": validate_assumptions(raw, sources, benchmarks),
                    "origin": "api", "model": model, "prompt": prompt, "response": raw,
                    "attempts": attempts, "status": "preliminary_unapproved"}
        except AIError as exc:
            attempts.append({"prompt": prompt, "response": raw, "failure": str(exc)})
            prompt += f"\nCORRECTION {index + 1}: {exc}. Use only valid source IDs and decimal values within required bounds."
    raise ForecastError("Purdue forecast proposal failed bounded validation: " +
                        (attempts[-1]["failure"] if attempts else "no valid response"), attempts)
