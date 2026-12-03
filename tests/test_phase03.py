"""Targeted Phase 03 regressions for offline evidence, dates and context isolation."""
from datetime import date
import json
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

import portfolio_engine as project2
from workbench.ai import context_fingerprint
from workbench.data import DataProviderError, annual_sec_operating_inputs, fetch_alpha_monthly_adjusted
from workbench.demo import demo_allocation, load_demo_moments, original_mandate
from workbench.decision import DecisionPolicy, EvidenceStatus, compare_allocation, decision_gates


class Phase03Tests(unittest.TestCase):
    def test_derived_moments_independent_matrix_arithmetic_and_hold(self):
        estimates, data = load_demo_moments()
        weights = dict(project2.STUDENT_PROPOSED)
        w = np.array([weights.get(t, 0.0) for t in estimates.tickers])
        expected_mu = float(sum(w[i] * data["annual_returns"][i] for i in range(6)))
        expected_variance = float(sum(w[i] * w[j] * data["annual_covariance"][i][j]
                                      for i in range(6) for j in range(6)))
        result = demo_allocation(0)
        self.assertAlmostEqual(result["comparison"]["original"]["verdict"]["annual_return"], expected_mu)
        self.assertAlmostEqual(result["comparison"]["original"]["verdict"]["annual_volatility"] ** 2,
                               expected_variance)
        self.assertIn("REVIEW HOLD", result["gates"]["gates"]["implementation_hold"])
        self.assertEqual(result["gates"]["candidate_status"], "NOT DECISION-READY")

    def test_illustrative_ibm_scenarios_preserve_original_mandate(self):
        estimates, data = load_demo_moments()
        self.assertEqual(original_mandate().horizon_years, 15)
        self.assertNotIn("IBM", original_mandate().eligible_universe)
        self.assertIn("IBM", original_mandate().stock_tickers)
        for points in (0, 5, 10):
            result = demo_allocation(points / 100)
            actual = result["comparison"]["proposed"]
            frozen = data["scenario_results"][str(points)]
            self.assertAlmostEqual(actual["verdict"]["annual_return"], frozen["annual_arithmetic_return"])
            self.assertAlmostEqual(actual["verdict"]["annual_volatility"], frozen["annualized_volatility"])
            self.assertAlmostEqual(actual["maximum_drawdown"], frozen["maximum_drawdown"])
            self.assertEqual(actual["verdict"]["pass"], frozen["mandate_pass"])
            self.assertAlmostEqual(actual["direct_stock_weight"], points / 100)
            self.assertAlmostEqual(result["comparison"]["original"]["direct_stock_weight"], 0)
            if points:
                self.assertIn("IBM is outside the eligible universe", actual["verdict"]["reasons"])
            self.assertAlmostEqual(result["comparison"]["turnover"]["total_traded"], frozen["turnover_from_D"])
            self.assertEqual(result["gates"]["candidate_status"], "NOT DECISION-READY")

    def test_ineligible_stock_still_obeys_explicit_stock_limit(self):
        result = demo_allocation(.10, illustrative_stock_cap=.05)
        reasons = result["comparison"]["proposed"]["verdict"]["reasons"]
        self.assertIn("IBM is outside the eligible universe", reasons)
        self.assertIn("IBM exceeds the direct-stock limit", reasons)

    def test_cross_ticker_context_and_reliability_are_separate(self):
        self.assertNotEqual(context_fingerprint({"mode": "Live", "ticker": "IBM", "source": "A"}),
                            context_fingerprint({"mode": "Live", "ticker": "MSFT", "source": "A"}))
        estimates, _ = load_demo_moments()
        mandate = original_mandate()
        weights = {**project2.STUDENT_PROPOSED, "IBM": 0.0}
        comparison = compare_allocation(weights, weights, estimates, mandate)
        evidence = EvidenceStatus(date(2026, 12, 1), None, None, True, None, "accepted",
                                  asset_type_verified=True, system_validated=False)
        gates = decision_gates(comparison, mandate, DecisionPolicy(.2), evidence, estimates, None, "IBM", True)
        self.assertEqual(gates["candidate_status"], "ELIGIBLE FOR HUMAN REVIEW")
        self.assertIn("DEFER", gates["system_use_posture"])

    def test_alpha_completed_month_reference_and_rate_limit(self):
        dates = pd.date_range("2024-01-31", periods=14, freq="ME")
        series = {d.date().isoformat(): {"5. adjusted close": str(100 + i), "4. close": str(110 + i)}
                  for i, d in enumerate(dates)}
        series["2025-03-01"] = {"5. adjusted close": "999", "4. close": "999"}
        class Response:
            status_code = 200
            def raise_for_status(self): pass
            def json(self): return {"Monthly Adjusted Time Series": series}
        class Session:
            def get(self, *args, **kwargs): return Response()
        history, provenance, refs = fetch_alpha_monthly_adjusted(("IBM",), "fixture", retrieved_at=date(2025, 3, 1),
                                                                   session=Session(), pause_seconds=0)
        self.assertEqual(len(history.prices), 14)
        self.assertEqual(refs["IBM"]["as_of"], "2025-02-28")
        self.assertEqual(refs["IBM"]["price"], 123)
        class Limited(Session):
            def get(self, *args, **kwargs):
                reply = Response()
                reply.json = lambda: {"Information": "rate limit"}
                return reply
        with self.assertRaises(DataProviderError):
            fetch_alpha_monthly_adjusted(("IBM",), "fixture", retrieved_at=date(2025, 3, 1),
                                         session=Limited(), pause_seconds=0)

    def test_sec_annual_prefill_does_not_mix_duration_periods(self):
        common = {"form": "10-K", "fp": "FY", "accn": "one", "filed": "2026-02-24",
                  "end": "2025-12-31"}
        def fact(value, start):
            return {**common, "val": value, "start": start}
        payload = {"ticker": "IBM", "facts": {"us-gaap": {
            "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [fact(100, "2025-01-01")]}},
            "OperatingIncomeLoss": {"units": {"USD": [fact(20, "2025-10-01")]}},
            "PaymentsToAcquirePropertyPlantAndEquipment": {"units": {"USD": [fact(8, "2025-01-01")]}}}}}
        report = annual_sec_operating_inputs(payload, available_by=date(2026, 12, 1))
        self.assertNotIn("operating_income", report["facts"])
        self.assertEqual(report["facts"]["capital_expenditures"]["value"], 8)


if __name__ == "__main__":
    unittest.main()
