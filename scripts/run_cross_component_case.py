"""Deterministic Demo endpoint record for original Portfolio D, no provider calls."""
import json
from pathlib import Path

from webapp.service import simulate

ROOT = Path(__file__).resolve().parents[1]
payload = {
    "mode": "Demo", "ticker": "IBM", "target_weight": 0.05,
    "funding_method": "selected", "funding_tickers": ["VTI"],
    "weights": {"VTI": 0.40, "VXUS": 0.25, "XLE": 0.15, "IWM": 0.05, "IAU": 0.15},
    "minimum_margin_of_safety": 20,
}
result = simulate(payload)
assert result["mode"] == "Demo" and result["ticker"] == "IBM"
assert result["gates"]["candidate_status"] == "NOT DECISION-READY"
assert result["gates"]["gates"]["fundamental"].startswith("BLOCK")
assert result["gates"]["gates"]["mandate"].startswith("BLOCK")
assert result["gates"]["gates"]["implementation_hold"].startswith("BLOCK")
record = {"method": "actual webapp.service.simulate backend; deterministic Demo; no provider calls",
          "request": payload,
          "response": {key: result[key] for key in (
              "case_id", "mode", "ticker", "funding_method", "contribution", "capital_before",
              "capital_after", "before", "after", "delta", "turnover", "score", "gates",
              "valuation", "source", "ai_review_status", "approved_universe",
              "recommendation", "system_use", "risk_notes", "alternative")}}
print(json.dumps(record, indent=2))
