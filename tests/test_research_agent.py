"""Material tool and valuation boundary regressions."""
import json
import unittest
from unittest.mock import patch

from workbench.ai import AIError, validate_response
from workbench.research_agent import run_research_agent, validate_request
from webapp import service


class ResearchAgentTests(unittest.TestCase):
    def test_tool_allowlist_and_arguments(self):
        for name, args in (("execute_python", '{"ticker":"IBM"}'),
                           ("get_sec_filings", '{"ticker":"MSFT"}'),
                           ("get_sec_filings", '{"ticker":"IBM","url":"https://x"}'),
                           ("get_sec_filings", "{")):
            with self.assertRaises(AIError):
                validate_request(name, args, "IBM")

    def test_deduplication_and_call_limit(self):
        calls = []
        def completion(_model, _messages, *, native, timeout):
            calls.append(1)
            return {"tool_calls": [{"id": str(len(calls)), "function":
                    {"name": "get_sec_filings", "arguments": '{"ticker":"IBM"}'}}]}
        executions = []
        def filing():
            executions.append(1)
            return {"sources": []}
        with self.assertRaisesRegex(AIError, "limit"):
            run_research_agent("IBM", "model", {"get_sec_filings": filing},
                               max_calls=2, completion=completion)
        self.assertEqual(len(executions), 1)

    def test_structured_request_fallback_executes_allowlisted_read(self):
        replies = [json.dumps({"tool_request": {"name": "get_sec_filings",
                    "arguments": {"ticker": "IBM"}}}),
                   json.dumps({"findings": [], "tickers": []})]
        def completion(_model, _messages, *, native, timeout):
            self.assertFalse(native)
            return {"content": replies.pop(0)}
        result = run_research_agent("IBM", "model", {"get_sec_filings": lambda: {
            "sources": [{"id": "SEC-IBM-a-business", "text": "IBM filing evidence"}]}},
            native=False, completion=completion)
        self.assertEqual(result["tool_mode"], "structured")
        self.assertEqual(result["tool_trace"][0]["request"]["name"], "get_sec_filings")

    def test_source_attachment_and_numeric_boundary(self):
        evidence = {"SEC-IBM-a-business": "IBM sells enterprise software."}
        raw = json.dumps({"findings": [{"kind": "overview", "claim": "IBM sells software",
                          "evidence_id": "SEC-IBM-a-business", "material": True}], "tickers": []})
        result = validate_response(raw, role="equity_research", evidence=evidence,
                                   eligible_tickers={"IBM"}, attach_excerpts=True)
        self.assertEqual(result["findings"][0]["excerpt"], evidence["SEC-IBM-a-business"])
        with self.assertRaises(AIError):
            validate_response(raw.replace("software", "42% software", 1), role="equity_research",
                              evidence=evidence, eligible_tickers={"IBM"}, attach_excerpts=True)

    def test_new_security_remains_hypothetical_without_amendment(self):
        with patch.object(service, "history_for", side_effect=RuntimeError("fixture provider unavailable")) as history:
            with self.assertRaisesRegex(RuntimeError, "fixture provider unavailable"):
                service.simulate({"mode": "Live", "ticker": "IBM", "target_weight": .05,
                                  "weights": {"VTI": 1}, "profile": {"preference": "Stocks and ETFs"}})
            history.assert_called_once()
