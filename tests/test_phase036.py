"""Phase 03.6 Assistant evidence and conversation boundaries (fixtures only)."""
import json
import unittest
from unittest.mock import patch

from webapp import service
from workbench.assistant import validate_assistant_response


class AssistantRefinementTests(unittest.TestCase):
    def test_portfolio_drawdown_does_not_prove_boeing_risk(self):
        metric_id = "METRIC-portfolio-drawdown"
        metrics = {metric_id: {"value": -.23, "unit": "fraction",
                               "definition": "calculated historical drawdown",
                               "period_end": "2026-09-30", "scope": "existing_portfolio"}}
        sources = {metric_id: "Python-verified historical portfolio drawdown."}
        claims = [
            "Portfolio drawdown reflects the risk of holding Boeing specifically",
            "The existing portfolio drawdown is due to BA",
            "The historical portfolio return guarantees future performance",
            "The existing portfolio experienced a drawdown",
        ]
        raw = json.dumps({"findings": [{"claim": claim, "evidence_id": metric_id,
            "metric_ids": [metric_id], "material": True} for claim in claims]})
        result = validate_assistant_response(raw, sources, metrics, "BA")
        self.assertEqual([x["index"] for x in result["rejected"]], [0, 1, 2])
        self.assertEqual(len(result["findings"]), 1)
        self.assertTrue(result["unresolved_material"])
        case_metric = "METRIC-case-abc-drawdown_before"
        case_metrics = {case_metric: {**metrics[metric_id], "scope": "portfolio_before"}}
        case_raw = json.dumps({"findings": [{"claim": "The portfolio drawdown reflects the risk of holding Boeing",
            "evidence_id": case_metric, "metric_ids": [case_metric], "material": True}]})
        self.assertEqual(len(validate_assistant_response(case_raw, {case_metric: "Calculated case metric"},
            case_metrics, "BA")["rejected"]), 1)

    def test_forecast_is_not_reported_fact_and_cash_is_not_liquidity_proof(self):
        metrics = {
            "METRIC-forecast": {"value": .05, "unit": "fraction", "scope": "forecast_assumption"},
            "METRIC-cash": {"value": 100, "unit": "USD", "scope": "security_fact",
                            "definition": "cash and equivalents"},
            "METRIC-revenue": {"value": 1000, "unit": "USD", "scope": "security_fact",
                               "definition": "revenue"},
            "METRIC-quote": {"value": 20, "unit": "USD/share", "scope": "security_market",
                             "definition": "unadjusted reference quote"},
        }
        raw = json.dumps({"findings": [
            {"claim": "The reported growth is sustainable", "evidence_id": "METRIC-forecast",
             "metric_ids": ["METRIC-forecast"], "material": True},
            {"claim": "The company has ample liquidity", "evidence_id": "METRIC-cash",
             "metric_ids": ["METRIC-cash"], "material": True},
            {"claim": "The company is profitable", "evidence_id": "METRIC-revenue",
             "metric_ids": ["METRIC-revenue"], "material": True},
            {"claim": "The stock is undervalued", "evidence_id": "METRIC-quote",
             "metric_ids": ["METRIC-quote"], "material": True},
        ]})
        checked = validate_assistant_response(raw, {k: "Verified metric" for k in metrics}, metrics, "BA")
        self.assertEqual(len(checked["rejected"]), 4)

    def test_recent_questions_are_bounded_and_not_evidence(self):
        source_id = "SEC-ZZZZ-0000000001-26-000001-risk"
        research = {"evidence": {source_id: "Dated filing risk passage."}}
        with patch.object(service, "research_lookup", return_value=research), \
             patch.object(service.cache, "read", return_value=None):
            preview = service.ai_interaction({"mode": "Live", "ticker": "ZZZZ",
                "question": "What should I monitor?", "recent_questions": ["What is the business?"],
                "preview_only": True})
            self.assertIn("What is the business?", preview["prompt"])
            self.assertIn("not verified evidence", preview["prompt"])
            self.assertNotIn("What is the business?", preview["evidence"].values())
            with self.assertRaisesRegex(ValueError, "at most four"):
                service.ai_interaction({"mode": "Live", "ticker": "ZZZZ",
                    "recent_questions": ["q"] * 5, "preview_only": True})

    def test_case_gate_is_server_metric_and_portfolio_not_refetched(self):
        case_id = "d" * 64
        source_id = "SEC-ZZZZ-0000000001-26-000001-risk"
        research = {"evidence": {source_id: "Dated filing risk passage."}}
        case = {"ticker": "ZZZZ", "mode": "Live", "metrics": {"return_before": .1},
                "gates": {"mandate": "PENDING: explicit amendment required"},
                "sample_end": "2026-09-30"}
        with patch.object(service, "research_lookup", return_value=research), \
             patch.object(service.cache, "read", side_effect=lambda kind, key, **_: case if kind == "case" else None), \
             patch.object(service, "portfolio_analysis") as portfolio:
            preview = service.ai_interaction({"mode": "Live", "ticker": "ZZZZ",
                "case_id": case_id, "portfolio_payload": {"weights": {"VTI": 1}},
                "preview_only": True})
        self.assertEqual(preview["metrics"][f"METRIC-case-{case_id}-gate-mandate"]["scope"], "simulation_gate")
        portfolio.assert_not_called()


if __name__ == "__main__":
    unittest.main()
