"""Phase 03.5 release boundaries; all provider responses here are fixtures."""
from datetime import date
from copy import deepcopy
import json
import unittest
from unittest.mock import patch

from webapp import service
from tests.test_phase033 import annual_fixture, proposal


class FinalWorkflowControls(unittest.TestCase):
    def test_curated_universe_is_bounded_and_diverse(self):
        self.assertGreaterEqual(len(service.CURATED), 15)
        self.assertLessEqual(len(service.CURATED), 25)
        self.assertIn("ETF", {x["type"] for x in service.CURATED.values()})
        self.assertIn("Stock", {x["type"] for x in service.CURATED.values()})
        self.assertIn("US investment-grade bonds", {x["role"] for x in service.CURATED.values()})

    def test_explicit_mandate_survives_holding_change_but_not_policy_change(self):
        table = {}
        def read(kind, key, **_):
            return table.get((kind, key))
        def write(kind, key, value, **_):
            table[(kind, key)] = value
        body = {"mode": "Live", "profile": {"preference": "Stocks and ETFs"},
                "benchmark": "VTI", "weights": {"VTI": 1.0}, "eligible": ["VTI", "MSFT"],
                "accepted": True, "constraints": {}, "constraints_approved": False}
        with patch.object(service.cache, "read", side_effect=read), patch.object(service.cache, "write", side_effect=write):
            approval = service.approve_mandate(body)
            linked = {**body, "mandate_id": approval["mandate_id"]}
            self.assertEqual(service._approved_universe(linked), ("VTI", "MSFT"))
            self.assertEqual(service._approved_universe({**linked, "weights": {"MSFT": 1.0}}), ("VTI", "MSFT"))
            self.assertEqual(service._approved_universe({**linked, "profile": {"preference": "ETF-only"}}), ())
            self.assertEqual(service._approved_universe({**body, "mandate_amendment": {"approved": True}}), ())
            with self.assertRaisesRegex(ValueError, "ETF-only preference"):
                service.approve_mandate({**linked, "profile": {"preference": "ETF-only"}})

    def test_saved_preliminary_is_reused_and_regeneration_archives_prior(self):
        sec, report = annual_fixture()
        quote = {"price": 10, "as_of": date.today().isoformat()}
        forecast = {"drivers": proposal(), "origin": "api", "model": "fixture-model",
                    "prompt": "fixture", "response": "fixture", "attempts": [],
                    "status": "preliminary_unapproved"}
        table = {}
        def read(kind, key, **_):
            return table.get((kind, key))
        def write(kind, key, value, **_):
            table[(kind, key)] = value
        with patch.object(service.cache, "read", side_effect=read), patch.object(service.cache, "write", side_effect=write), \
             patch.object(service, "propose_assumptions", return_value=forecast) as ai, \
             patch.object(service, "filing_passages", return_value=[]):
            first = service._prepare_preliminary("ZZZZ", sec, report, quote,
                    {"SEC-ZZZZ-fact": "Verified fiscal fact"}, "fixture-model")
            second = service._prepare_preliminary("ZZZZ", sec, report, quote,
                    {"SEC-ZZZZ-fact": "Verified fiscal fact"}, "fixture-model")
            self.assertEqual(ai.call_count, 1)
            self.assertEqual(first["snapshot"]["snapshot_id"], second["snapshot"]["snapshot_id"])
            self.assertEqual(second["snapshot"]["delivery"], "saved_snapshot")
            regenerated = service._prepare_preliminary("ZZZZ", sec, report, quote,
                    {"SEC-ZZZZ-fact": "Verified fiscal fact"}, "fixture-model", regenerate=True)
            self.assertEqual(ai.call_count, 2)
            self.assertTrue(regenerated["snapshot_comparison"]["approval_invalidated"])
            self.assertTrue(any(key[0] == "snapshot" and ":history:" in key[1] for key in table))
            self.assertEqual(regenerated["preliminary_valuation"]["review_status"], "preliminary_unapproved")
            revised_report = deepcopy(report)
            revised_report["facts"]["revenue"]["value"] += 1_000_000
            revised = service._prepare_preliminary("ZZZZ", sec, revised_report, quote,
                    {"SEC-ZZZZ-fact": "Verified fiscal fact"}, "fixture-model")
            self.assertEqual(ai.call_count, 3)
            self.assertIn("revenue", revised["snapshot_comparison"]["changed_financial_inputs"])
            self.assertTrue(revised["snapshot_comparison"]["approval_invalidated"])

    def test_assistant_review_requires_exact_server_record_and_case(self):
        source_id = "SEC-ZZZZ-0000000001-26-000001-revenue"
        passage = "SEC filing FY ended 2025-12-31: reported revenue and business risks."
        raw = json.dumps({"findings": [{"kind": "risk", "claim": "Business risks require review",
            "evidence_id": source_id, "metric_ids": [], "material": True}]})
        record_id, case_id = "a" * 32, "b" * 64
        table = {
            ("assistant", record_id): {"case_id": case_id, "ticker": "ZZZZ", "origin": "api",
                "action": "research", "response": raw, "evidence": {source_id: passage},
                "metrics": {}, "unresolved_material": False,
                "dispositions": [{"choice": "accepted", "note": "Reviewed filing context"}]},
            ("case", case_id): {"case_id": case_id, "ticker": "ZZZZ", "mode": "Live"}}
        def read(kind, key, **_):
            return table.get((kind, key))
        response = {"record_id": record_id, "case_id": case_id,
                    "dispositions": [{"choice": "accepted", "note": "Reviewed filing context"}]}
        with patch.object(service.cache, "read", side_effect=read), \
             patch.object(service, "_cached_sec", return_value={}), \
             patch.object(service, "annual_sec_operating_inputs", return_value={}), \
             patch.object(service, "_sec_evidence", return_value={source_id: passage}):
            self.assertEqual(service._review_status(response, case_id, "ZZZZ", "Live"), "accepted")
            self.assertEqual(service._review_status({**response, "record_id": "c" * 32}, case_id, "ZZZZ", "Live"), "pending")
            table[("assistant", record_id)]["dispositions"] = ["accepted"]
            self.assertEqual(service._review_status(response, case_id, "ZZZZ", "Live"), "pending")
            table[("assistant", record_id)]["dispositions"] = [{"choice": "accepted", "note": "Reviewed filing context"}]
            table[("assistant", record_id)]["unresolved_material"] = True
            self.assertEqual(service._review_status(response, case_id, "ZZZZ", "Live"), "unsupported")
            table[("assistant", record_id)]["unresolved_material"] = False
            table[("assistant", record_id)]["action"] = "explain"
            self.assertEqual(service._review_status(response, case_id, "ZZZZ", "Live"), "pending")

    def test_assistant_manual_response_binds_to_server_case_and_rejected_claim_stays_blocked(self):
        case_id = "d" * 64
        source_id = "SEC-ZZZZ-0000000001-26-000001-revenue"
        passage = "SEC filing: reported revenue and demand risk."
        table = {("case", case_id): {"case_id": case_id, "ticker": "ZZZZ", "mode": "Live",
                                  "metrics": {}, "sample_end": "2025-12-31"}}
        def read(kind, key, **_):
            return table.get((kind, key))
        def write(kind, key, value, **_):
            table[(kind, key)] = value
        research = {"evidence": {source_id: passage}, "annual_report": {"source": "SEC filing"}}
        body = {"mode": "Live", "ticker": "ZZZZ", "case_id": case_id, "action": "research"}
        with patch.object(service.cache, "read", side_effect=read), \
             patch.object(service.cache, "write", side_effect=write), \
             patch.object(service, "research_lookup", return_value=research), \
             patch.object(service, "_cached_sec", return_value={}), \
             patch.object(service, "annual_sec_operating_inputs", return_value={}), \
             patch.object(service, "_sec_evidence", return_value={source_id: passage}):
            preview = service.ai_interaction({**body, "preview_only": True})
            raw = json.dumps({"findings": [{"kind": "risk", "claim": "Demand risk needs review",
                "evidence_id": source_id, "metric_ids": [], "material": True}]})
            record = service.ai_interaction({**body, "manual_prompt": preview["prompt"],
                "manual_model": "fixture model", "manual_response": raw})["record"]
            record["dispositions"] = [{"choice": "accepted", "note": "Browser claim only"}]
            self.assertEqual(service._review_status(record, case_id, "ZZZZ", "Live"), "pending")
            saved = service.record_ai_dispositions({"record_id": record["record_id"],
                "dispositions": [{"choice": "accepted", "note": "I reviewed source context"}]})
            self.assertEqual(saved["status"], "accepted")
            self.assertEqual(service._review_status(record, case_id, "ZZZZ", "Live"), "accepted")
            self.assertEqual(service._review_status(record, "e" * 64, "ZZZZ", "Live"), "pending")
            table[("assistant", record["record_id"])]["unresolved_material"] = True
            self.assertEqual(service._review_status(record, case_id, "ZZZZ", "Live"), "unsupported")

    def test_assistant_reuses_long_lived_valuation_snapshot(self):
        report = {"accession": "0000000001-26-000001", "period_end": "2025-12-31",
                  "facts": {}, "source": "SEC filing"}
        quote = {"price": 10, "as_of": "2026-12-01"}
        identity = f"ZZZZ:{report['accession']}:{quote['as_of']}:{service.digest({'facts': {}, 'price': 10})}"
        snapshot = {"metadata": {"source_identity": identity}, "preparation": {
            "preliminary_valuation": {"ticker": "ZZZZ", "range": {"base": 12},
                "as_of": "2026-12-01", "context_id": "server-preliminary"}}}
        def read(kind, key, **_):
            return snapshot if kind == "snapshot" and key == identity else None
        research = {"evidence": {"SEC-ZZZZ-fact": "Dated SEC filing risk."},
                    "annual_report": report, "quote": quote}
        with patch.object(service, "research_lookup", return_value=research), \
             patch.object(service.cache, "read", side_effect=read):
            preview = service.ai_interaction({"mode": "Live", "ticker": "ZZZZ", "preview_only": True})
        self.assertEqual(preview["metrics"]["METRIC-ZZZZ-preliminary-base"]["value"], 12)


if __name__ == "__main__":
    unittest.main()
