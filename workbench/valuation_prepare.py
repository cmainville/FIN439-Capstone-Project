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


def _same_year(sec: dict, report: dict, tag: str, unit: str = "USD") -> dict | None:
    anchor = report["facts"]["revenue"]
    rows = sec.get("facts", {}).get("us-gaap", {}).get(tag, {}).get("units", {}).get(unit, [])
    matches = [x for x in rows if x.get("form") == "10-K" and x.get("accn") == report["accession"]
               and x.get("start") == anchor["start"] and x.get("end") == report["period_end"]
               and x.get("filed", "") <= date.today().isoformat() and isinstance(x.get("val"), (int, float))]
    return max(matches, key=lambda x: x["filed"]) if matches else None


def recover_inputs(sec: dict, report: dict) -> dict:
    """Only same-accession, same-duration XBRL facts can anchor recovery."""
    facts = dict(report["facts"])
    recovered = {}
    if "depreciation_amortization" not in facts:
        # Accretion and "other" adjustments are not interchangeable with D&A.
        for tag in ("DepreciationAndAmortization",):
            item = _same_year(sec, report, tag)
            if item and item["val"] >= 0:
                facts["depreciation_amortization"] = {"value": item["val"], "tag": tag,
                    "unit": "USD", "start": item["start"], "end": item["end"]}
                recovered["depreciation_amortization"] = {"status": "reported_alternative_tag",
                    "definition": tag, "value": item["val"],
                    "source_ids": [f"SEC-{sec['ticker']}-{report['accession']}-{tag}"]}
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
    if "capital_expenditures" not in facts:
        item = _same_year(sec, report, "PaymentsToAcquireProductiveAssets")
        if item and item["val"] >= 0:
            facts["capital_expenditures"] = {"value": item["val"], "tag": "PaymentsToAcquireProductiveAssets",
                "unit": "USD", "start": item["start"], "end": item["end"]}
            recovered["capital_expenditures"] = {"status": "reported_alternative_tag",
                "value": item["val"], "definition": "Purchases of productive assets; may include more than property, plant and equipment.",
                "source_ids": [f"SEC-{sec['ticker']}-{report['accession']}-PaymentsToAcquireProductiveAssets"]}
    # A narrow, disclosed cash-flow proxy; other operating assets/liabilities can be material.
    selected = ("IncreaseDecreaseInAccountsReceivable", "IncreaseDecreaseInInventories",
                "IncreaseDecreaseInAccountsPayable")
    items = {tag: _same_year(sec, report, tag) for tag in selected}
    if all(items.values()):
        value = items[selected[0]]["val"] + items[selected[1]]["val"] - items[selected[2]]["val"]
        recovered["working_capital_investment"] = {"value": value, "status": "partial_historical_proxy",
            "definition": "Receivables increase plus inventory increase less payables increase; excludes other current operating accounts and contract liabilities.",
            "unit": "USD", "start": report["facts"]["revenue"]["start"], "end": report["period_end"],
            "source_ids": [f"SEC-{sec['ticker']}-{report['accession']}-{tag}" for tag in selected],
            "components": {tag: items[tag]["val"] for tag in selected}}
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
    for name, anchor, maximum_shift in (
        ("growth", benchmarks.get("historical_revenue_growth"), .65
         if (benchmarks.get("historical_revenue_growth") or 0) > .40 else .20),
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
