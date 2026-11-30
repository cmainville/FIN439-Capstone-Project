"""Independent arithmetic and gate fixtures for Phase 01 custom engines."""
from dataclasses import replace
from datetime import date
import math
import unittest

import numpy as np
import pandas as pd

from workbench.dcf import DCFInputs, sensitivity, value_equity, value_scenarios
from workbench.decision import (DecisionPolicy, EvidenceStatus, adjust_allocation,
                                compare_allocation, decision_gates, ibm_reference_allocations)
from workbench.portfolio import (InvestorMandate, PriceHistory, assess, estimate,
                                 optimize_min_volatility, stress_estimates, turnover_cost)
from workbench.reference import ibm_portfolio_d_evidence, ibm_reference, portfolio_d_reference


def sample_history(tickers=("AAA", "BBB", "IBM")):
    months = pd.date_range("2025-01-31", periods=13, freq="ME")
    returns = np.array([[.01 if i % 2 else .03,
                         (.02, .04, .06, .04)[i % 4],
                         .015 if i % 2 else .025] for i in range(12)])
    values = np.vstack([np.ones(3) * 100, 100 * np.cumprod(1 + returns, axis=0)])
    return PriceHistory(pd.DataFrame(values, index=months, columns=tickers),
                        "synthetic independent unit-test fixture", date(2026, 1, 31),
                        {ticker: "USD" for ticker in tickers})


def mandate(**overrides):
    args = dict(capital=10000, objective="long-term accumulation", horizon_years=15,
                risk_tolerance="moderate (qualitative)", annual_return_objective=.15,
                eligible_universe=("AAA", "BBB", "IBM"), stock_tickers=frozenset({"IBM"}),
                max_stock_weight=.20, benchmark="AAA")
    args.update(overrides)
    return InvestorMandate(**args)


def dcf_fixture(**overrides):
    args = dict(ticker="ABC", as_of=date(2026, 12, 31), source_note="manual fixture, not company data",
                currency_unit="USD millions", shares_unit="million shares",
                revenue=100.0, revenue_growth=(0.0, 0.0), operating_margins=(.20, .20),
                tax_rate=.25, depreciation_amortization=(5.0, 5.0),
                capital_expenditures=(5.0, 5.0), working_capital_investment=(0.0, 0.0),
                wacc=.10, terminal_growth=.02, cash=10.0, operating_cash_reserve=2.0,
                debt=20.0, diluted_shares=10.0, reference_price=20.0)
    args.update(overrides)
    return DCFInputs(**args)


class PortfolioFoundationTests(unittest.TestCase):
    def setUp(self):
        self.history = sample_history()
        self.est = estimate(self.history)
        self.mandate = mandate()

    def test_arithmetic_return_covariance_and_same_sample(self):
        monthly = self.history.prices.pct_change(fill_method=None).iloc[1:]
        self.assertAlmostEqual(self.est.annual_returns[0], .24)
        self.assertAlmostEqual(self.est.annual_returns[1], .48)
        independent_var = sum((x - .02) ** 2 for x in monthly["AAA"]) / 11 * 12
        self.assertAlmostEqual(self.est.annual_covariance[0, 0], independent_var)
        weights = {"AAA": .5, "BBB": .5}
        result = assess(weights, self.est, self.mandate)
        self.assertAlmostEqual(result["verdict"]["annual_return"], .36)
        self.assertAlmostEqual(result["verdict"]["annual_volatility"],
                               math.sqrt(np.array([.5, .5, 0]) @ self.est.annual_covariance @ np.array([.5, .5, 0])))
        self.assertEqual(result["sample"]["returns"], 12)
        self.assertEqual(result["benchmark"]["ticker"], "AAA")
        self.assertLessEqual(result["maximum_drawdown"], 0)
        self.assertEqual(len(result["wealth_path_per_dollar"]), 13)
        self.assertAlmostEqual(result["herfindahl_concentration"], .5)
        self.assertAlmostEqual(result["illustrative_dollar_allocations"]["AAA"], 5000)

    def test_manual_weights_invalid_prices_and_infeasible_mandate(self):
        with self.assertRaises(ValueError):
            assess({"AAA": .9, "BBB": .2}, self.est, self.mandate)
        with self.assertRaises(ValueError):
            assess({"AAA": 1.1, "BBB": -.1}, self.est, self.mandate)
        with self.assertRaises(ValueError):
            sample_history().prices.assign(IBM=np.nan).pipe(
                lambda p: PriceHistory(p, "fixture", date(2026, 1, 31),
                                       {"AAA": "USD", "BBB": "USD", "IBM": "USD"}))
        gap = self.history.prices.drop(self.history.prices.index[3])
        with self.assertRaises(ValueError):
            PriceHistory(gap, "fixture", date(2026, 1, 31),
                         {"AAA": "USD", "BBB": "USD", "IBM": "USD"})
        with self.assertRaises(ValueError):
            PriceHistory(self.history.prices, "fixture", date(2026, 1, 31),
                         {"AAA": "USD", "BBB": "EUR", "IBM": "USD"})
        impossible = mandate(annual_return_objective=2.0)
        self.assertFalse(optimize_min_volatility(self.est, impossible)["feasible"])
        impossible_caps = mandate(max_position_weight=.25)
        self.assertFalse(optimize_min_volatility(self.est, impossible_caps)["feasible"])
        tight_risk = mandate(max_volatility=.0001)
        self.assertFalse(optimize_min_volatility(self.est, tight_risk)["feasible"])

    def test_optimizer_stress_cost_and_allocation_changes(self):
        target = mandate(annual_return_objective=.36, eligible_universe=("AAA", "BBB"),
                         stock_tickers=frozenset(), max_stock_weight=None)
        solution = optimize_min_volatility(self.est, target)
        self.assertTrue(solution["feasible"])
        self.assertAlmostEqual(solution["weights"]["BBB"], .5, places=5)
        base = {"AAA": .6, "BBB": .4, "IBM": 0.0}
        added = adjust_allocation(base, "IBM", .1, "AAA", self.est.tickers)
        self.assertEqual(added, {"AAA": .5, "BBB": .4, "IBM": .1})
        removed = adjust_allocation(added, "IBM", 0, "AAA", self.est.tickers)
        self.assertEqual(removed, base)
        costs = turnover_cost(base, added, self.est.tickers, 10)
        self.assertAlmostEqual(costs["one_way_turnover"], .1)
        self.assertAlmostEqual(costs["cost_fraction"], .0002)
        stressed = stress_estimates(self.est, {"IBM": -.10}, {"IBM": 1.25})
        self.assertAlmostEqual(stressed.annual_returns[2], self.est.annual_returns[2] - .10)
        self.assertAlmostEqual(stressed.annual_covariance[2, 2], self.est.annual_covariance[2, 2] * 1.25 ** 2)
        self.assertAlmostEqual(stressed.annual_covariance[0, 2], self.est.annual_covariance[0, 2] * 1.25)
        self.assertIsNone(assess(added, stressed, self.mandate)["maximum_drawdown"])


class StandardDcfTests(unittest.TestCase):
    def test_independent_known_answer(self):
        result = value_equity(dcf_fixture())
        explicit = 15 / 1.1 + 15 / 1.1 ** 2
        terminal = (15 * 1.02 / (.10 - .02)) / 1.1 ** 2
        expected_share = (explicit + terminal + (10 - 2) - 20) / 10
        self.assertAlmostEqual(result["value_per_share"], expected_share)
        self.assertAlmostEqual(result["margin_of_safety"], 1 - 20 / expected_share)
        self.assertAlmostEqual(result["valuation_upside"], expected_share / 20 - 1)
        self.assertEqual(len(result["forecast"]), 2)
        self.assertEqual(len(sensitivity(dcf_fixture(), (.09, .10), (.02, .03))), 4)

    def test_invalid_inputs_and_scenario_order(self):
        with self.assertRaises(ValueError):
            dcf_fixture(terminal_growth=.10)
        with self.assertRaises(ValueError):
            dcf_fixture(business_type="financial_institution")
        with self.assertRaises(ValueError):
            dcf_fixture(capital_expenditures=(5.0,))
        with self.assertRaises(ValueError):
            dcf_fixture(source_note="")
        cases = {"bear": dcf_fixture(operating_margins=(.15, .15)),
                 "base": dcf_fixture(), "bull": dcf_fixture(operating_margins=(.25, .25))}
        valued = value_scenarios(cases)
        self.assertLess(valued["bear"]["value_per_share"], valued["base"]["value_per_share"])
        with self.assertRaises(ValueError):
            value_scenarios({"bear": cases["bull"], "base": cases["base"], "bull": cases["bear"]})


class IntegrationGateTests(unittest.TestCase):
    def setUp(self):
        self.est = estimate(sample_history())
        self.mandate = mandate()
        before = {"AAA": .6, "BBB": .4}
        after = {"AAA": .5, "BBB": .4, "IBM": .1}
        self.comparison = compare_allocation(before, after, self.est, self.mandate)
        self.evidence = EvidenceStatus(date(2026, 1, 31), date(2026, 1, 31),
                                       date(2026, 1, 31), True, None, "accepted")
        self.policy = DecisionPolicy(minimum_margin_of_safety=.1)

    def test_valuation_change_affects_eligibility(self):
        valuation = {"ticker": "IBM", "as_of": "2026-01-31", "reference_price": 85.0,
                     "value_per_share": 100.0, "margin_of_safety": .15}
        good = decision_gates(self.comparison, self.mandate, self.policy,
                              self.evidence, self.est, valuation, "IBM", True)
        weak = decision_gates(self.comparison, self.mandate, self.policy,
                              self.evidence, self.est,
                              {**valuation, "value_per_share": 85 / .95, "margin_of_safety": .05}, "IBM", True)
        self.assertEqual(good["gates"]["fundamental"], "PASS")
        self.assertIn("insufficient", weak["gates"]["fundamental"])
        self.assertNotEqual(good["candidate_status"], weak["candidate_status"])

    def test_favorable_valuation_cannot_override_mandate_or_hold(self):
        valuation = {"ticker": "IBM", "as_of": "2026-01-31", "reference_price": 85.0,
                     "value_per_share": 100.0, "margin_of_safety": .15}
        limited = mandate(max_stock_weight=.05)
        before = {"AAA": .6, "BBB": .4}
        after = {"AAA": .5, "BBB": .4, "IBM": .1}
        comparison = compare_allocation(before, after, self.est, limited)
        result = decision_gates(comparison, limited, self.policy, self.evidence,
                                self.est, valuation, "IBM", True)
        self.assertEqual(result["gates"]["fundamental"], "PASS")
        self.assertIn("direct-stock limit", result["gates"]["mandate"])
        self.assertEqual(result["candidate_status"], "NOT DECISION-READY")
        held = decision_gates(self.comparison, self.mandate, self.policy,
                              replace(self.evidence, implementation_hold="REVIEW HOLD"),
                              self.est, valuation, "IBM", True)
        self.assertIn("REVIEW HOLD", held["gates"]["implementation_hold"])
        self.assertEqual(held["candidate_status"], "NOT DECISION-READY")
        unamended = mandate(eligible_universe=("AAA", "BBB"), stock_tickers=frozenset(),
                            max_stock_weight=None)
        unamended_comparison = compare_allocation(before, after, self.est, unamended)
        unamended_result = decision_gates(unamended_comparison, unamended, self.policy,
                                          self.evidence, self.est, valuation, "IBM", True)
        self.assertIn("outside the eligible universe", unamended_result["gates"]["mandate"])

    def test_date_conflict_and_unreviewed_ai_block(self):
        valuation = {"ticker": "IBM", "as_of": "2026-01-31", "reference_price": 85.0,
                     "value_per_share": 100.0, "margin_of_safety": .15}
        stale = decision_gates(self.comparison, self.mandate, self.policy,
                               replace(self.evidence, analysis_date=date(2026, 2, 28)),
                               self.est, valuation, "IBM", True)
        self.assertIn("incompatible", stale["gates"]["data_integrity"])
        self.assertEqual(stale["candidate_status"], "NOT DECISION-READY")
        pending = decision_gates(self.comparison, self.mandate, self.policy,
                                 replace(self.evidence, ai_review_status="pending"),
                                 self.est, valuation, "IBM", True)
        self.assertIn("PENDING", pending["gates"]["ai_evidence"])
        price_conflict = decision_gates(self.comparison, self.mandate, self.policy,
                                        replace(self.evidence, reference_price=200.0),
                                        self.est, {**valuation, "reference_price": 100.0}, "IBM", True)
        self.assertIn("mismatch", price_conflict["gates"]["fundamental"])

    def test_frozen_reference_results_and_illustrative_weights(self):
        ibm = ibm_reference()
        d = portfolio_d_reference()
        self.assertEqual([round(ibm["values_per_share"][c], 2) for c in ("low", "base", "high")],
                         [145.13, 182.29, 224.28])
        self.assertAlmostEqual(d["portfolio_d"]["return"], .1374340126958819)
        self.assertAlmostEqual(d["portfolio_d"]["volatility"], .13272903925214533)
        self.assertEqual(d["process"]["status"], "REVIEW HOLD")
        self.assertEqual(d["observation_end"], "2026-09-30")
        self.assertEqual(ibm_portfolio_d_evidence().implementation_hold, "REVIEW HOLD")
        self.assertFalse(ibm_portfolio_d_evidence().data_verified)
        scenarios = ibm_reference_allocations()
        self.assertEqual(tuple(scenarios), (0, 5, 10))
        self.assertEqual([scenarios[i]["IBM"] for i in (0, 5, 10)], [0, .05, .10])
        self.assertTrue(all(math.isclose(sum(row.values()), 1) for row in scenarios.values()))
        zero = {"AAA": .6, "BBB": .4, "IBM": 0.0}
        unchanged = compare_allocation(zero, zero, self.est, self.mandate)
        self.assertAlmostEqual(unchanged["annual_return_change"], 0)
        self.assertAlmostEqual(unchanged["annual_volatility_change"], 0)
        self.assertAlmostEqual(unchanged["turnover"]["total_traded"], 0)


if __name__ == "__main__":
    unittest.main()
