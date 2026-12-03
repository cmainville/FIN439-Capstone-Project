"""Bounded Live SEC recovery and unapproved forecast preparation (fixtures only)."""
from datetime import date
import json
import unittest
from unittest.mock import patch

from tests.test_phase033 import annual_fixture, proposal
from webapp import service
from workbench.data import annual_sec_operating_inputs, fetch_sec_companyfacts
from workbench.valuation_prepare import recover_inputs, validate_assumptions


def add(sec, report, tag, value, *, start="instant", unit="USD", accession=None, end=None):
    sec["facts"]["us-gaap"][tag] = {"units": {unit: [{"val": value, "form": "10-K",
        "accn": accession or report["accession"],
        "start": None if start == "instant" else start,
        "end": end or report["period_end"], "filed": "2026-02-01"}]}}


class LiveRecoveryTests(unittest.TestCase):
    def test_normalized_growth_can_depart_from_one_year_rebound(self):
        sources = {"SEC-ZZZZ-fact": "Verified fiscal filing"}
        self.assertEqual(validate_assumptions(json.dumps(proposal()), sources,
            {"historical_revenue_growth": .345})["growth"]["value"], .05)
        with self.assertRaisesRegex(Exception, "growth departs"):
            validate_assumptions(json.dumps(proposal()), sources,
                {"historical_revenue_growth": -.19})

    def test_sec_accepts_numeric_string_cik_but_rejects_mismatch(self):
        class Response:
            status_code = 200
            url = "https://data.sec.gov/example"
            def __init__(self, body): self.body = body
            def raise_for_status(self): pass
            def json(self): return self.body
        mapping = Response({"0": {"ticker": "XOM", "cik_str": 2115436, "title": "Example"}})
        facts = Response({"cik": "2115436", "facts": {"us-gaap": {}}, "entityName": "Example"})
        submissions = Response({"filings": {}})
        with patch("requests.get", side_effect=[mapping, facts, submissions]):
            self.assertEqual(fetch_sec_companyfacts("XOM", "researcher@example.org")["cik"], "0002115436")
        facts.body["cik"] = "999"
        with patch("requests.get", side_effect=[mapping, facts]):
            with self.assertRaisesRegex(ValueError, "Malformed SEC"):
                fetch_sec_companyfacts("XOM", "researcher@example.org")

    def test_alt_debt_reconciles_total_without_double_counting(self):
        sec, report = annual_fixture()
        for name in ("debt_current", "debt_noncurrent"):
            del report["facts"][name]
        add(sec, report, "DebtCurrent", 8_000_000)
        add(sec, report, "LongTermDebtAndCapitalLeaseObligations", 42_000_000)
        add(sec, report, "DebtAndCapitalLeaseObligations", 50_000_000)
        result = recover_inputs(sec, report)
        self.assertEqual(result["facts"]["debt_total"]["value"], 50_000_000)
        self.assertEqual(result["recovery"]["debt_current"]["status"], "reported_alternative_tag")
        self.assertEqual(result["recovery"]["debt_total"]["status"], "calculated_historical_metric")
        self.assertEqual(len(result["recovery"]["debt_total"]["source_ids"]), 2)

    def test_debt_total_less_current_and_incompatible_total(self):
        sec, report = annual_fixture()
        del report["facts"]["debt_noncurrent"]
        add(sec, report, "DebtAndCapitalLeaseObligations", 12_000_000)
        result = recover_inputs(sec, report)
        self.assertEqual(result["facts"]["debt_noncurrent"]["value"], 7_000_000)
        self.assertEqual(result["facts"]["debt_total"]["value"], 12_000_000)
        add(sec, report, "DebtAndCapitalLeaseObligations", 3_000_000)
        result = recover_inputs(sec, report)
        self.assertNotIn("debt_total", result["facts"])
        self.assertNotIn("debt_noncurrent", result["facts"])

    def test_broad_long_term_debt_tag_needs_reconciliation(self):
        sec, report = annual_fixture()
        del report["facts"]["debt_noncurrent"]
        add(sec, report, "LongTermDebtAndCapitalLeaseObligations", 42_000_000)
        result = recover_inputs(sec, report)
        self.assertNotIn("debt_total", result["facts"])
        self.assertNotIn("debt_noncurrent", result["facts"])

    def test_wrong_period_and_unit_do_not_recover_debt(self):
        sec, report = annual_fixture()
        del report["facts"]["debt_current"]
        add(sec, report, "DebtCurrent", 5_000_000, end="2024-12-31")
        add(sec, report, "DebtAndCapitalLeaseObligations", 10_000_000, unit="shares")
        result = recover_inputs(sec, report)
        self.assertNotIn("debt_current", result["facts"])
        self.assertNotIn("debt_total", result["facts"])

    def test_working_capital_alias_and_tax_are_labelled_historical(self):
        sec, report = annual_fixture()
        del sec["facts"]["us-gaap"]["IncreaseDecreaseInAccountsReceivable"]
        del sec["facts"]["us-gaap"]["IncreaseDecreaseInInventories"]
        add(sec, report, "IncreaseDecreaseInReceivables", 4_000_000, start="2025-01-01")
        recovered = recover_inputs(sec, report)["recovery"]
        self.assertEqual(recovered["working_capital_investment"]["value"], 2_000_000)
        self.assertEqual(recovered["working_capital_investment"]["status"], "partial_historical_proxy")
        self.assertEqual(recovered["historical_effective_tax_rate"]["value"], .2)
        report["facts"]["tax_expense"]["value"] = -2_000_000
        self.assertNotIn("historical_effective_tax_rate", recover_inputs(sec, report)["recovery"])

    def test_alternative_pretax_tag_enables_historical_rate(self):
        sec, report = annual_fixture()
        del report["facts"]["pretax_income"]
        tag = "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"
        add(sec, report, tag, 10_000_000, start="2025-01-01")
        recovered = recover_inputs(sec, report)
        self.assertEqual(recovered["facts"]["pretax_income"]["tag"], tag)
        self.assertEqual(recovered["recovery"]["historical_effective_tax_rate"]["value"], .2)

    def test_comparable_balance_changes_without_cash_or_financing(self):
        sec, report = annual_fixture()
        for tag in ("IncreaseDecreaseInAccountsReceivable", "IncreaseDecreaseInInventories",
                    "IncreaseDecreaseInAccountsPayable"):
            del sec["facts"]["us-gaap"][tag]
        for tag, current, prior in (("AccountsReceivableNetCurrent", 12_000_000, 10_000_000),
                                     ("InventoryNet", 6_000_000, 5_000_000),
                                     ("AccountsPayableCurrent", 8_000_000, 7_000_000)):
            add(sec, report, tag, current)
            sec["facts"]["us-gaap"][tag]["units"]["USD"].append({"val": prior,
                "form": "10-K", "accn": report["accession"], "start": None,
                "end": "2024-12-31", "filed": "2026-02-01"})
        result = recover_inputs(sec, report)["recovery"]["working_capital_investment"]
        self.assertEqual(result["value"], 2_000_000)
        self.assertEqual(result["start"], "2024-12-31")
        self.assertEqual(result["status"], "partial_historical_proxy")

    def test_optional_benchmarks_do_not_block_preliminary_dcf(self):
        sec, report = annual_fixture()
        for name in ("operating_income", "tax_expense", "pretax_income", "capital_expenditures"):
            del report["facts"][name]
        for tag in ("IncreaseDecreaseInAccountsReceivable", "IncreaseDecreaseInInventories",
                    "IncreaseDecreaseInAccountsPayable"):
            del sec["facts"]["us-gaap"][tag]
        forecast = {"drivers": proposal(), "origin": "api", "model": "fixture",
                    "prompt": "fixture", "response": "fixture", "attempts": []}
        with patch.object(service, "propose_assumptions", return_value=forecast) as ai, \
             patch.object(service, "filing_passages", return_value=[]), \
             patch.object(service.cache, "read", return_value=None), \
             patch.object(service.cache, "write"):
            result = service._prepare_preliminary("ZZZZ", sec, report,
                {"price": 10, "as_of": date.today().isoformat()},
                {"SEC-ZZZZ-fact": "Verified dated SEC fact"}, "fixture")
        self.assertEqual(result["missing"], [])
        self.assertIsNotNone(result["preliminary_valuation"])
        self.assertEqual(result["preliminary_valuation"]["review_status"], "preliminary_unapproved")
        self.assertIsNone(result["preliminary_valuation"]["approved_inputs"])
        self.assertIsNone(ai.call_args.args[3]["historical_operating_margin"])
        self.assertIsNone(ai.call_args.args[3]["core_working_capital_to_revenue"])

    def test_missing_essential_fact_keeps_forecast_but_blocks_dcf_and_old_snapshot(self):
        sec, report = annual_fixture()
        del report["facts"]["cash"]
        old = {"metadata": {"preparation_version": 1, "source_identity": "old"},
               "preparation": {"preliminary_valuation": {"range": {"base": 999}}}}
        forecast = {"drivers": proposal(), "origin": "api", "model": "fixture",
                    "prompt": "fixture", "response": "fixture", "attempts": []}
        with patch.object(service, "propose_assumptions", return_value=forecast) as ai, \
             patch.object(service, "filing_passages", return_value=[]), \
             patch.object(service.cache, "read", side_effect=lambda kind, *_args, **_kw: old if kind == "snapshot" else None), \
             patch.object(service.cache, "write"):
            result = service._prepare_preliminary("ZZZZ", sec, report,
                {"price": 10, "as_of": date.today().isoformat()},
                {"SEC-ZZZZ-fact": "Verified dated SEC fact"}, "fixture")
        self.assertIn("cash", result["missing"])
        self.assertIsNone(result["preliminary_valuation"])
        self.assertIsNone(result["proposed_inputs"]["cash_millions"])
        self.assertIsNotNone(result["forecast"])
        ai.assert_called_once()

    def test_missing_debt_links_original_filing_without_inventing_balance(self):
        sec, report = annual_fixture()
        del report["facts"]["debt_current"]
        passage = {"id": "SEC-ZZZZ-balance", "section": "balance_sheet",
                   "url": "https://www.sec.gov/Archives/example", "filed": "2026-02-01",
                   "passage": "Consolidated balance sheet; debt classification requires review.",
                   "form": "10-K", "accession": report["accession"]}
        forecast = {"drivers": proposal(), "origin": "api", "model": "fixture",
                    "prompt": "fixture", "response": "fixture", "attempts": []}
        with patch.object(service, "propose_assumptions", return_value=forecast), \
             patch.object(service, "filing_passages", return_value=[passage]), \
             patch.object(service.cache, "read", return_value=None), \
             patch.object(service.cache, "write"):
            result = service._prepare_preliminary("ZZZZ", sec, report,
                {"price": 10, "as_of": date.today().isoformat()},
                {"SEC-ZZZZ-fact": "Verified dated SEC fact"}, "fixture")
        self.assertIn("debt_total", result["missing"])
        self.assertEqual(result["manual_source_passages"][0]["id"], passage["id"])
        self.assertIsNone(result["preliminary_valuation"])

    def test_invalid_terminal_cash_flow_keeps_forecast_for_review(self):
        sec, report = annual_fixture()
        forecast = {"drivers": proposal(), "origin": "api", "model": "fixture",
                    "prompt": "fixture", "response": "fixture", "attempts": []}
        with patch.object(service, "propose_assumptions", return_value=forecast), \
             patch.object(service, "filing_passages", return_value=[]), \
             patch.object(service, "calculate_custom_dcf", side_effect=ValueError("Nonpositive terminal FCFF")), \
             patch.object(service.cache, "read", return_value=None), \
             patch.object(service.cache, "write"):
            result = service._prepare_preliminary("ZZZZ", sec, report,
                {"price": 10, "as_of": date.today().isoformat()},
                {"SEC-ZZZZ-fact": "Verified dated SEC fact"}, "fixture")
        self.assertIsNone(result["preliminary_valuation"])
        self.assertIn("Nonpositive terminal FCFF", result["valuation_failure"])
        self.assertIsNotNone(result["proposed_inputs"])
        self.assertIsNotNone(result["forecast"])

    def test_blocked_dcf_reuses_valid_forecast_for_same_new_financial_snapshot(self):
        sec, report = annual_fixture()
        forecast = {"drivers": proposal(), "origin": "api", "model": "fixture",
                    "prompt": "fixture", "response": json.dumps(proposal()), "attempts": []}
        table = {("snapshot", "ZZZZ:latest"): {"metadata": {"source_identity": "prior_facts"},
            "preparation": {"preliminary_valuation": {"range": {"base": 10}}}}}
        def read(kind, key, **_): return table.get((kind, key))
        def write(kind, key, body, **_): table[(kind, key)] = body
        with patch.object(service, "propose_assumptions", return_value=forecast) as ai, \
             patch.object(service, "filing_passages", return_value=[]), \
             patch.object(service, "calculate_custom_dcf", side_effect=ValueError("Nonpositive terminal FCFF")), \
             patch.object(service.cache, "read", side_effect=read), \
             patch.object(service.cache, "write", side_effect=write):
            for _ in range(2):
                result = service._prepare_preliminary("ZZZZ", sec, report,
                    {"price": 10, "as_of": date.today().isoformat()},
                    {"SEC-ZZZZ-fact": "Verified dated SEC fact"}, "fixture")
        self.assertEqual(ai.call_count, 1)
        self.assertEqual(result["forecast"]["delivery"], "private_cache")
        self.assertIsNone(result["preliminary_valuation"])

    def test_alternative_revenue_anchor_and_frontend_suggestions(self):
        sec, report = annual_fixture()
        add(sec, report, "SalesRevenueNet", 100_000_000, start="2025-01-01")
        sec["facts"]["us-gaap"]["SalesRevenueNet"]["units"]["USD"][0]["fp"] = "FY"
        annual = annual_sec_operating_inputs(sec, available_by=date.today())
        self.assertEqual(annual["facts"]["revenue"]["tag"], "SalesRevenueNet")
        quote = {"price": 10, "as_of": date.today().isoformat()}
        prepared = {"recovery": {"debt_total": {"value": 10_000_000, "status": "calculated_historical_metric"}},
                    "financial_facts": {**report["facts"], "debt_total": {"value": 10_000_000}},
                    "proposed_inputs": {"debt_millions": 10, "tax_rate": .22,
                                        "working_capital_millions": 1, "operating_cash_reserve_millions": 2},
                    "missing": [], "forecast": {"drivers": proposal()},
                    "preliminary_valuation": None}
        with patch.object(service, "_cached_sec", return_value=sec), \
             patch.object(service, "_alpha_cached", return_value=quote), \
             patch.object(service, "annual_sec_operating_inputs", return_value=report), \
             patch.object(service, "_verified_type", return_value="Stock"), \
             patch.object(service, "_ai_model", return_value="fixture"), \
             patch.object(service, "_prepare_preliminary", return_value=prepared):
            found = service.research_lookup("ZZZZ", mode="Live", run_ai=False, include_history=False)
        self.assertEqual(found["suggestions"]["debt_millions"], 10)
        self.assertEqual(found["suggestions"]["operating_cash_reserve_millions"], 2)
        self.assertEqual(found["suggestions"]["working_capital_millions"], 1)
        self.assertFalse(found["suggestions"]["ready_to_approve"])


if __name__ == "__main__":
    unittest.main()
