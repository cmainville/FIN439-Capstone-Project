"""Release corrections: current-period selection and bounded Assistant evidence."""
from datetime import date
import json
import unittest
from unittest.mock import patch

from workbench.ai import AIError
from workbench.assistant import validate_assistant_response
from workbench.data import annual_sec_operating_inputs
from workbench.valuation_prepare import recover_inputs
from workbench.research_agent import run_research_agent
from webapp import service


class ReleaseCorrections(unittest.TestCase):
    def test_newer_revenue_tag_beats_old_preferred_tag(self):
        def row(value, tag, start, end, accn):
            return {"val": value, "form": "10-K", "fp": "FY", "filed": "2026-03-01",
                    "start": start, "end": end, "accn": accn}
        old = row(10, "old", "2021-01-01", "2021-12-31", "old")
        new = row(20, "new", "2025-01-01", "2025-12-31", "new")
        sec = {"ticker": "ZZZZ", "facts": {"us-gaap": {
            "RevenueFromContractWithCustomerExcludingAssessedTax": {"units": {"USD": [old]}},
            "Revenues": {"units": {"USD": [new]}},
            "PaymentsToAcquireProductiveAssets": {"units": {"USD": [{**new, "val": 2}]}}}}}
        report = annual_sec_operating_inputs(sec, available_by=date(2026, 12, 1))
        self.assertEqual(report["period_end"], "2025-12-31")
        self.assertEqual(report["facts"]["revenue"]["tag"], "Revenues")
        recovered = recover_inputs(sec, report)
        self.assertEqual(recovered["facts"]["capital_expenditures"]["value"], 2)
        self.assertEqual(recovered["recovery"]["capital_expenditures"]["status"], "reported_alternative_tag")

    def test_assistant_keeps_supported_finding_and_flags_number(self):
        sources = {"SEC-ZZZZ-a": "Supply constraints can affect production.",
                   "METRIC-ZZZZ-revenue": "Python verified revenue: 100 USD million; FY 2025."}
        metrics = {"METRIC-ZZZZ-revenue": {"value": 100, "unit": "USD million",
                   "definition": "revenue", "period_end": "2025-12-31"}}
        raw = json.dumps({"findings": [
            {"claim": "Supply constraints can affect production.", "evidence_id": "SEC-ZZZZ-a",
             "metric_ids": ["METRIC-ZZZZ-revenue"], "material": True},
            {"claim": "Revenue rose 1000%.", "evidence_id": "SEC-ZZZZ-a", "material": True}]})
        result = validate_assistant_response(raw, sources, metrics)
        self.assertEqual(len(result["findings"]), 1)
        self.assertEqual(len(result["rejected"]), 1)
        self.assertTrue(result["unresolved_material"])
        words = {"findings": [{"claim": "This caused multi-billion charges.",
                  "evidence_id": "SEC-ZZZZ-a", "material": True}]}
        self.assertEqual(len(validate_assistant_response(json.dumps(words), sources, metrics)["rejected"]), 1)
        with self.assertRaises(AIError):
            validate_assistant_response("not json", sources, metrics)

    def test_assistant_accepts_bounded_multi_metric_explanation(self):
        source = "SEC-ZZZZ-business"
        mids = [f"METRIC-ZZZZ-m{i}" for i in range(7)]
        metrics = {mid: {"value": i, "unit": "USD", "definition": "reported item",
                         "period_end": "2025-12-31"} for i, mid in enumerate(mids)}
        raw = json.dumps({"findings": [{"claim": "Several reported items affect the financial picture.",
            "evidence_id": source, "metric_ids": mids, "material": True}]})
        result = validate_assistant_response(raw, {source: "Company business passage."}, metrics)
        self.assertEqual(len(result["findings"]), 1)
        self.assertEqual(len(result["findings"][0]["metrics"]), 7)

    def test_connection_quote_is_independent_of_optional_overview(self):
        with patch.object(service, "connection_flags", return_value={
                "ALPHA_VANTAGE_API_KEY": True, "SEC_USER_AGENT": False, "GENAI_API_KEY": False}), \
             patch.object(service, "_alpha_cached", side_effect=lambda kind, *_: (
                 {"price": 1} if kind == "quote" else (_ for _ in ()).throw(ValueError("entitlement restricted")))), \
             patch.object(service, "history_for", return_value={"history": "fixture"}):
            result = service.connection_tests()
        self.assertTrue(result["Alpha Vantage quote"]["ok"])
        self.assertTrue(result["Alpha Vantage adjusted history"]["ok"])
        self.assertFalse(result["Alpha Vantage overview (optional)"]["ok"])

    def test_research_agent_requests_narrative_evidence_for_report(self):
        captured = {}
        def completion(_model, messages, **_kwargs):
            captured["prompt"] = messages[0]["content"]
            return {"content": '{"findings":[],"tickers":[]}'}
        result = run_research_agent("AAPL", "fixture-model", {}, completion=completion)
        self.assertEqual(result["tool_trace"], [])
        self.assertIn("get_sec_filings before drafting", captured["prompt"])
        self.assertIn("business model", captured["prompt"])
        self.assertIn("unsupported categories absent", captured["prompt"])
