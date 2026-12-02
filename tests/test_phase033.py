"""Regression boundaries for intelligent but unapproved valuation preparation."""
from datetime import date
import json
import unittest
from unittest.mock import patch

from webapp import service
from workbench.ai import AIError
from workbench.valuation_prepare import (ASSUMPTION_BOUNDS, extract_filing_da,
                                         recover_inputs, validate_assumptions)


def annual_fixture():
    accession, start, end = "0000000001-26-000001", "2025-01-01", "2025-12-31"
    values = {"revenue": ("RevenueFromContractWithCustomerExcludingAssessedTax", 100_000_000),
              "operating_income": ("OperatingIncomeLoss", 20_000_000),
              "capital_expenditures": ("PaymentsToAcquirePropertyPlantAndEquipment", 5_000_000),
              "cash": ("CashAndCashEquivalentsAtCarryingValue", 20_000_000),
              "debt_current": ("LongTermDebtCurrent", 5_000_000),
              "debt_noncurrent": ("LongTermDebtNoncurrent", 5_000_000),
              "diluted_shares": ("WeightedAverageNumberOfDilutedSharesOutstanding", 10_000_000),
              "tax_expense": ("IncomeTaxExpenseBenefit", 2_000_000),
              "pretax_income": ("IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest", 10_000_000)}
    facts = {name: {"tag": tag, "value": value, "unit": "shares" if name == "diluted_shares" else "USD",
                    "start": None if name in {"cash", "debt_current", "debt_noncurrent"} else start,
                    "end": end} for name, (tag, value) in values.items()}
    report = {"ticker": "ZZZZ", "accession": accession, "period_end": end,
              "filed": "2026-02-01", "source": "https://data.sec.gov/example",
              "retrieved_at": "2026-12-01", "facts": facts}
    rows = {"Depreciation": 3_000_000, "AmortizationOfIntangibleAssets": 1_000_000,
            "IncreaseDecreaseInAccountsReceivable": 2_000_000,
            "IncreaseDecreaseInInventories": 1_000_000,
            "IncreaseDecreaseInAccountsPayable": 2_000_000}
    sec = {"ticker": "ZZZZ", "facts": {"us-gaap": {tag: {"units": {"USD": [{"val": value,
            "form": "10-K", "accn": accession, "start": start, "end": end,
            "filed": "2026-02-01"}]}} for tag, value in rows.items()}}}
    return sec, report


def proposal(source_id="SEC-ZZZZ-fact"):
    values = {"growth": .05, "operating_margin": .2, "tax_rate": .2,
              "da_to_revenue": .04, "capex_to_revenue": .05,
              "working_capital_to_revenue": .01, "wacc": .1,
              "terminal_growth": .02, "cash_reserve_fraction": .25}
    return {name: {"value": value, "rationale": "Historical facts and disclosure support this scenario.",
                   "source_ids": [source_id], "limitation": "Forward performance remains uncertain."}
            for name, value in values.items()}


class Phase033Tests(unittest.TestCase):
    def test_same_period_da_recovery_and_missing_component(self):
        sec, report = annual_fixture()
        sec["facts"]["us-gaap"]["DepreciationAmortizationAndOther"] = {
            "units": {"USD": [{"val": 9_000_000, "form": "10-K",
                "accn": report["accession"], "start": "2025-01-01",
                "end": "2025-12-31", "filed": "2026-02-01"}]}}
        recovered = recover_inputs(sec, report)
        self.assertEqual(recovered["facts"]["depreciation_amortization"]["value"], 4_000_000)
        self.assertEqual(recovered["recovery"]["depreciation_amortization"]["status"], "constructed_estimate")
        self.assertEqual(recovered["recovery"]["working_capital_investment"]["value"], 1_000_000)
        sec["facts"]["us-gaap"]["AmortizationOfIntangibleAssets"]["units"]["USD"][0]["start"] = "2024-01-01"
        self.assertNotIn("depreciation_amortization", recover_inputs(sec, report)["facts"])

    def test_ai_filing_extraction_requires_exact_line_and_unit(self):
        _, report = annual_fixture()
        passage = {"id": "SEC-ZZZZ-filing-cash", "form": "10-K", "accession": report["accession"],
                   "section": "cash_flow_statement", "passage": "(In millions) Year Ended 2025\nDepreciation and amortization 12\nOther 5"}
        raw = json.dumps({"value_millions": 12, "source_id": passage["id"],
                          "definition": "Depreciation and amortization", "period_end": report["period_end"]})
        with patch("workbench.valuation_prepare.call_purdue", return_value=raw):
            self.assertEqual(extract_filing_da("model", report, [passage])["value"], 12_000_000)
        with patch("workbench.valuation_prepare.call_purdue", return_value=raw.replace("12,", "13,")):
            with self.assertRaises(AIError):
                extract_filing_da("model", report, [passage])
        with patch("workbench.valuation_prepare.call_purdue", return_value=raw.replace(
                "Depreciation and amortization", "Depreciation, amortization, and other")):
            with self.assertRaises(AIError):
                extract_filing_da("model", report, [passage])

    def test_forecast_source_and_bounds(self):
        source = {"SEC-ZZZZ-fact": "Verified fiscal fact"}
        checked = validate_assumptions(json.dumps(proposal()), source,
                                       {"da_to_revenue": .04, "capex_to_revenue": .05})
        self.assertEqual(set(checked), set(ASSUMPTION_BOUNDS))
        bad = proposal("SEC-OTHER-fact")
        with self.assertRaises(AIError):
            validate_assumptions(json.dumps(bad), source, {})
        bad = proposal()
        bad["terminal_growth"]["value"] = .11
        with self.assertRaises(AIError):
            validate_assumptions(json.dumps(bad), source, {})

    def test_preliminary_dcf_is_unapproved_and_scales_drivers(self):
        sec, report = annual_fixture()
        forecast = {"drivers": proposal(), "origin": "api", "model": "model",
                    "prompt": "fixture", "response": "fixture", "attempts": [],
                    "status": "preliminary_unapproved"}
        with patch.object(service, "propose_assumptions", return_value=forecast), \
             patch.object(service, "filing_passages", return_value=[]), \
             patch.object(service.cache, "read", return_value=None), \
             patch.object(service.cache, "write"):
            result = service._prepare_preliminary("ZZZZ", sec, report,
                {"price": 10, "as_of": date.today().isoformat()},
                {"SEC-ZZZZ-fact": "Verified fiscal fact"}, "model")
        valuation = result["preliminary_valuation"]
        self.assertEqual(valuation["review_status"], "preliminary_unapproved")
        self.assertIsNone(valuation["approved_inputs"])
        self.assertEqual(valuation["proposed_inputs"]["driver_mode"], "revenue_scaled")
        self.assertGreater(valuation["valuation"]["forecast"][1]["da"],
                           valuation["valuation"]["forecast"][0]["da"])
        self.assertLess(valuation["range"]["bear"], valuation["range"]["bull"])
