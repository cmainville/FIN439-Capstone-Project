"""Targeted tests for the replacement web workflows and decision controls."""
from datetime import date
import json
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from webapp import service
from workbench.ai import AIError
from workbench.portfolio import PriceHistory


class WebAppTests(unittest.TestCase):
    def test_offline_demo_is_populated_and_held(self):
        data = service.demo_dashboard()
        self.assertEqual(data["implementation"], "REVIEW HOLD")
        self.assertEqual(data["mandate"], "Original five ETFs only; 15-year horizon")
        self.assertEqual(len(data["portfolio"]["growth"]), len(data["portfolio"]["growth_dates"]))
        self.assertAlmostEqual(data["portfolio"]["annual_return"], 0.1374340126958819)
        self.assertAlmostEqual(data["portfolio"]["volatility"], 0.13272903925214533)

    def test_three_funding_methods_and_unchanged_allocation(self):
        base = {"mode": "Demo", "ticker": "IBM", "profile": {"capital": 100000},
                "weights": {"VTI": .40, "VXUS": .25, "XLE": .15, "IWM": .05, "IAU": .15}}
        selected = service.simulate({**base, "target_weight": .05, "funding_method": "selected",
                                     "funding_tickers": ["VTI"]})
        proportional = service.simulate({**base, "target_weight": .05, "funding_method": "proportional"})
        contribution = service.simulate({**base, "target_weight": .05, "funding_method": "contribution"})
        unchanged = service.simulate({**base, "target_weight": 0, "funding_method": "selected",
                                      "funding_tickers": ["VTI"]})
        self.assertAlmostEqual(selected["after"]["weights"]["VTI"], .35)
        self.assertAlmostEqual(proportional["after"]["weights"]["VTI"], .40 * .95)
        self.assertAlmostEqual(contribution["contribution"], 100000 * .05 / .95)
        self.assertAlmostEqual(contribution["capital_after"], 100000 / .95)
        self.assertAlmostEqual(unchanged["turnover"]["total_traded"], 0)
        for result in (selected, proportional, contribution, unchanged):
            self.assertEqual(result["gates"]["candidate_status"], "NOT DECISION-READY")
            self.assertIn("REVIEW HOLD", result["gates"]["gates"]["implementation_hold"])
            self.assertTrue(result["score"]["mandatory_override"])

    def test_unverified_security_cannot_bypass_stock_cap(self):
        with patch.object(service.cache, "read", return_value=None):
            mandate = service._mandate({"mode": "Live", "profile": {"preference": "Stocks and ETFs"},
                "benchmark": "VTI", "eligible": ["VTI", "ZZZZ"],
                "constraints_approved": True, "constraints": {"stock_cap": 5}}, ("VTI", "ZZZZ"))
            self.assertIn("ZZZZ", mandate.stock_tickers)
            self.assertEqual(mandate.max_stock_weight, .05)
            with self.assertRaises(ValueError):
                service._mandate({"profile": {"preference": "ETF-only"}, "benchmark": "VTI",
                    "eligible": ["VTI", "ZZZZ"]}, ("VTI", "ZZZZ"))

    def test_sec_evidence_verifies_stock_when_overview_unavailable(self):
        def cached(kind, ticker, **_):
            return {"cik": "0000000001", "facts": {"us-gaap": {}}} if kind == "sec" else None
        with patch.object(service.cache, "read", side_effect=cached):
            self.assertEqual(service._verified_type("ZZZZ"), "Stock")

    def test_standard_dcf_requires_approval_and_rejects_financial_sector(self):
        inputs = {"as_of": "2026-11-30", "source_note": "10-K FY 2025 filing; analyst forecast",
                  "business_type": "operating_company", "revenue_millions": 100,
                  "growth": .05, "operating_margin": .20, "tax_rate": .21,
                  "da_millions": 4, "capex_millions": 5, "working_capital_millions": 1,
                  "wacc": .10, "terminal_growth": .02, "cash_millions": 20,
                  "operating_cash_reserve_millions": 0, "debt_millions": 10,
                  "shares_millions": 10, "reference_price": 10}
        with self.assertRaises(ValueError):
            service.calculate_custom_dcf({"mode": "Live", "ticker": "ZZZZ", "approved": False, "inputs": inputs})
        with patch.object(service.cache, "read", return_value={"sector": "Financial Services"}):
            with self.assertRaisesRegex(ValueError, "financial institution"):
                service.calculate_custom_dcf({"mode": "Live", "ticker": "ZZZZ", "approved": True, "inputs": inputs})
        with patch.object(service.cache, "read", return_value=None):
            result = service.calculate_custom_dcf({"mode": "Live", "ticker": "ZZZZ", "approved": True, "inputs": inputs})
            self.assertEqual(result["ticker"], "ZZZZ")
            self.assertLess(result["range"]["bear"], result["range"]["base"])
            self.assertLess(result["range"]["base"], result["range"]["bull"])

    def test_live_simulation_ignores_browser_classification_and_separates_benchmark(self):
        idx = pd.date_range("2024-01-31", periods=18, freq="ME")
        prices = pd.DataFrame({
            "VTI": 100 * np.cumprod(1 + np.array([0, .01, -.015, .02, .004, .012] * 3)),
            "ZZZZ": 50 * np.cumprod(1 + np.array([0, -.025, .03, .015, -.01, .02] * 3)),
            "IAU": 70 * np.cumprod(1 + np.array([0, .005, .018, -.01, .02, -.004] * 3)),
        }, index=idx)
        history = PriceHistory(prices, "synthetic test fixture", date(2026, 12, 1),
                               {"VTI": "USD", "ZZZZ": "USD", "IAU": "USD"})
        body = {"mode": "Live", "ticker": "ZZZZ", "target_weight": .10,
                "funding_method": "selected", "funding_tickers": ["VTI"],
                "weights": {"VTI": 1.0}, "benchmark": "IAU",
                "profile": {"preference": "Stocks and ETFs"}, "classification": "ETF",
                "classification_source": "browser claim", "constraints_approved": True,
                "constraints": {"stock_cap": 5}, "data_attested": True,
                "mandate_amendment": {"approved": True, "ticker": "ZZZZ"}}
        with patch.object(service, "history_for", return_value={"history": history}), \
             patch.object(service, "_verified_type", side_effect=lambda t: "ETF" if t in {"VTI", "IAU"} else "Unverified"):
            result = service.simulate(body)
            changed_policy = service.simulate({**body, "minimum_margin_of_safety": 35})
            mandate = service._mandate({**body, "eligible": ["VTI", "ZZZZ"]}, tuple(history.prices.columns))
        self.assertIn("explicit mandate approval required", result["gates"]["gates"]["mandate"])
        self.assertAlmostEqual(result["before"]["direct_stock_weight"], 0)
        self.assertAlmostEqual(result["after"]["direct_stock_weight"], .10)
        self.assertNotEqual(result["case_id"], changed_policy["case_id"])
        self.assertNotIn("IAU", mandate.eligible_universe)
        self.assertEqual(result["gates"]["candidate_status"], "NOT DECISION-READY")
        with patch.object(service, "history_for", return_value={"history": history}), \
             patch.object(service, "calculate_custom_dcf", return_value={
                 "context_id": "server", "valuation": {"value_per_share": 10}}):
            with self.assertRaisesRegex(ValueError, "server-recomputed"):
                service.simulate({**body, "valuation": {"ticker": "ZZZZ", "review_status": "approved",
                    "approved_inputs": {"revenue_millions": 100}, "context_id": "browser",
                    "valuation": {"value_per_share": 999}}})

    def test_manual_ai_fallback_requires_exact_prompt(self):
        with patch.object(service, "research_lookup", return_value={
            "evidence": {"SEC-ZZZZ-a": "SEC filing A dated 2026-01-01; cash flow uncertainty"},
            "annual_report": {"source": "SEC filing A"}}):
            preview = service.ai_interaction({"mode": "Live", "ticker": "ZZZZ", "preview_only": True})
            with self.assertRaises(ValueError):
                service.ai_interaction({"mode": "Live", "ticker": "ZZZZ", "manual_prompt": "changed",
                    "manual_model": "reported model", "manual_response": "{}"})
            response = json.dumps({"findings": [{"kind": "risk", "claim": "Cash flow uncertainty",
                "evidence_id": "SEC-ZZZZ-a", "excerpt": "cash flow uncertainty", "material": True}], "tickers": []})
            validated = service.ai_interaction({"mode": "Live", "ticker": "ZZZZ",
                "manual_prompt": preview["prompt"], "manual_model": "reported model",
                "manual_response": response})
            self.assertEqual(validated["record"]["origin"], "manual")
            self.assertEqual(validated["record"]["dispositions"], [])

    def test_ai_candidates_feed_deterministic_optimizer(self):
        raw = json.dumps({"findings": [
            {"kind": "rationale", "claim": "US broad equity", "evidence_id": "curated_universe",
             "excerpt": "US broad equity", "material": True},
            {"kind": "risk", "claim": "International equity", "evidence_id": "curated_universe",
             "excerpt": "International equity", "material": True}],
            "tickers": ["VTI", "VXUS", "IAU"]})
        history = service.example_history()
        market = {"history": history, "provider": "fixture", "retrieved_at": "2026-10-22"}
        with patch.object(service, "_ai_model", return_value="fixture-model"), \
             patch.object(service, "call_purdue", return_value=raw), \
             patch.object(service, "history_for", return_value=market):
            result = service.propose_portfolio({"mode": "Live", "profile": {"preference": "ETF-only"},
                                                "benchmark": "VTI"})
        self.assertEqual(result["kind"], "ai_assisted")
        self.assertEqual(result["status"], "ready_for_user_review")
        self.assertTrue(result["requires_user_approval"])
        self.assertEqual(set(result["weights"]), set(history.prices.columns))
        self.assertAlmostEqual(sum(result["weights"].values()), 1)
        self.assertTrue(all(result["weights"][t] == 0 for t in ("XLE", "IWM")))
        self.assertEqual(result["ai_record"]["origin"], "api")


if __name__ == "__main__":
    unittest.main()
