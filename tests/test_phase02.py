"""Phase 02 interface/data/AI controls; no live API or external data calls."""
from __future__ import annotations

from datetime import date
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import numpy as np
import pandas as pd

from workbench.ai import AIError, call_purdue, make_prompt, process_response, validate_response
from workbench.data import (align_daily_adjusted, fetch_sec_companyfacts, fetch_yahoo_adjusted,
                            uploaded_monthly_prices, validate_ticker)


class DataTests(unittest.TestCase):
    def test_ticker_validation(self):
        self.assertEqual(validate_ticker(" brk.b "), "BRK.B")
        for bad in ("", "../BAD", "a b", "TOO-LONG-SYMBOL"):
            with self.assertRaises(ValueError):
                validate_ticker(bad)

    def test_common_month_alignment_and_no_fill(self):
        dates = pd.date_range("2024-01-15", periods=18, freq="MS")
        a = pd.Series(np.arange(18, dtype=float) + 100, index=dates)
        b = pd.Series(np.arange(18, dtype=float) + 50, index=dates)
        history, provenance = align_daily_adjusted({"AAA": a, "BBB": b},
                                                     source="fixture", retrieved_at=date(2025, 8, 1))
        self.assertEqual(len(history.prices), 18)
        self.assertEqual(provenance.dropped_months, {"AAA": 0, "BBB": 0})
        with self.assertRaises(ValueError):
            align_daily_adjusted({"AAA": a, "BBB": b.drop(b.index[8])},
                                 source="fixture", retrieved_at=date(2025, 8, 1))

    def test_uploaded_rejects_missing_or_invalid_prices(self):
        frame = pd.DataFrame({"Date": pd.date_range("2024-01-31", periods=13, freq="ME"),
                              "AAA": [100.0] * 13})
        self.assertEqual(len(uploaded_monthly_prices(frame, source="fixture",
                                                     retrieved_at=date(2025, 2, 1)).prices), 13)
        frame.loc[5, "AAA"] = np.nan
        with self.assertRaises(ValueError):
            uploaded_monthly_prices(frame, source="fixture", retrieved_at=date(2025, 2, 1))

    def test_yahoo_adapter_rejects_non_usd_and_accepts_adjusted_history(self):
        dates = pd.date_range("2024-01-31", periods=15, freq="ME")
        frame = pd.DataFrame({"Adj Close": np.arange(15, dtype=float) + 100}, index=dates)
        class Security:
            fast_info = {"currency": "USD"}
            def history(self, **kwargs):
                return frame.copy()
        with patch("yfinance.Ticker", return_value=Security()):
            history, provenance = fetch_yahoo_adjusted(("AAA",), date(2024, 1, 1), date(2025, 5, 1),
                                                        retrieved_at=date(2025, 5, 1))
            self.assertEqual(len(history.prices), 15)
            self.assertEqual(provenance.aligned_months, 15)
        Security.fast_info = {"currency": "CAD"}
        with patch("yfinance.Ticker", return_value=Security()):
            with self.assertRaises(ValueError):
                fetch_yahoo_adjusted(("AAA",), date(2024, 1, 1), date(2025, 5, 1),
                                     retrieved_at=date(2025, 5, 1))

    def test_sec_adapter_preserves_filing_metadata_and_requires_contact(self):
        class Reply:
            def __init__(self, data, url):
                self.data, self.url = data, url
            def raise_for_status(self):
                pass
            def json(self):
                return self.data
        responses = [Reply({"0": {"ticker": "IBM", "cik_str": 51143, "title": "IBM"}}, "mapping"),
                     Reply({"cik": 51143, "entityName": "IBM", "facts": {"us-gaap": {}}}, "companyfacts")]
        with patch("requests.get", side_effect=responses):
            result = fetch_sec_companyfacts("IBM", "Student student@example.com")
        self.assertEqual(result["cik"], "0000051143")
        self.assertEqual(result["source"], "SEC companyfacts CIK0000051143")
        with self.assertRaises(ValueError):
            fetch_sec_companyfacts("IBM", "")


class AITests(unittest.TestCase):
    def setUp(self):
        self.evidence = {"filing": "Filed 2026-09-01. Revenue declined 10% and management cited demand weakness."}
        self.prompt = make_prompt("equity_research", question="What changed?", evidence=self.evidence)
        self.response = json.dumps({"findings": [{"claim": "Revenue declined 10%",
                                                   "evidence_id": "filing", "excerpt": "Revenue declined 10%",
                                                   "material": True}], "tickers": []})

    def test_manual_fallback_preserves_exact_prompt_and_response(self):
        result = process_response(self.prompt, self.response, origin="manual", model="user-reported",
                                  role="equity_research", evidence=self.evidence)
        self.assertEqual(result.prompt, self.prompt)
        self.assertEqual(result.response, self.response)
        self.assertEqual(result.origin, "manual")
        self.assertEqual(result.validated["findings"][0]["disposition"], "pending")

    def test_malformed_source_and_numeric_claim_rejected(self):
        for raw in ("not json", '{"findings":[]}',
                    self.response.replace("Revenue declined 10%", "Revenue declined 20%", 1),
                    self.response.replace('"evidence_id": "filing"', '"evidence_id": "unknown"')):
            with self.assertRaises(AIError):
                validate_response(raw, role="equity_research", evidence=self.evidence)

    def test_strategist_rejects_ticker_outside_validated_universe(self):
        raw = json.dumps({"findings": [], "tickers": ["XYZ"]})
        with self.assertRaises(AIError):
            validate_response(raw, role="strategist", evidence=self.evidence,
                              eligible_tickers={"VTI", "IBM"})

    def test_missing_key_and_api_failure(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(AIError):
                call_purdue(self.prompt, "model")
        class Broken:
            def post(self, *args, **kwargs):
                raise __import__("requests").Timeout()
        with self.assertRaises(AIError):
            call_purdue(self.prompt, "model", "fixture-key", session=Broken())

    def test_null_completion_rejected(self):
        class Empty:
            def raise_for_status(self):
                pass
            def json(self):
                return None
        class Session:
            def post(self, *args, **kwargs):
                return Empty()
        with self.assertRaises(AIError):
            call_purdue(self.prompt, "model", "fixture-key", session=Session())


class NavigationTests(unittest.TestCase):
    def test_navigation_preserves_profile_input(self):
        from streamlit.testing.v1 import AppTest
        app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=20).run()
        self.assertEqual(len(app.exception), 0)
        app.sidebar.radio[1].set_value("Portfolio").run()
        next(x for x in app.number_input if x.key == "demo_capital").set_value(250000.0).run()
        app.sidebar.radio[1].set_value("Overview").run()
        app.sidebar.radio[1].set_value("Portfolio").run()
        self.assertEqual(next(x for x in app.number_input if x.key == "demo_capital").value, 250000.0)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.session_state["mode"], "Demo")
        app.sidebar.radio[0].set_value("Live").run()
        app.sidebar.radio[1].set_value("Research").run()
        next(x for x in app.text_area if x.key == "live_research_text").set_value("Dated filing excerpt").run()
        app.sidebar.radio[1].set_value("Overview").run()
        app.sidebar.radio[1].set_value("Research").run()
        self.assertEqual(next(x for x in app.text_area if x.key == "live_research_text").value,
                         "Dated filing excerpt")
        app.sidebar.radio[0].set_value("Demo").run()
        app.sidebar.radio[1].set_value("Portfolio").run()
        self.assertEqual(next(x for x in app.number_input if x.key == "demo_capital").value, 250000.0)

    def test_all_screens_render_without_credentials(self):
        from streamlit.testing.v1 import AppTest
        with patch.dict(os.environ, {}, clear=True), patch("workbench.ui.load_local_env"), \
             patch("workbench.config.load_local_env"):
            app = AppTest.from_file(str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=20).run()
            for screen in ("Portfolio", "Research", "Investment Lab", "Overview"):
                app.sidebar.radio[1].set_value(screen).run()
                self.assertEqual(len(app.exception), 0, screen)
            for page in ("Settings", "Data and Methodology"):
                app.sidebar.radio[2].set_value(page).run()
                self.assertEqual(len(app.exception), 0, page)


if __name__ == "__main__":
    unittest.main()
