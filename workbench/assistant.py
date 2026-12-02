"""Source-bound Assistant findings with partial acceptance and deterministic metric display."""
from __future__ import annotations

import json
import re

from .ai import AIError


NUMBER = re.compile(r"(?<![A-Za-z])[-+]?\$?\d[\d,]*(?:\.\d+)?\s*(?:billion|million|%|percent)?", re.I)
QUANTIFIED = re.compile(r"\b(?:billion|million|thousand|hundred|trillion|double|triple)\b", re.I)


def validate_assistant_response(raw: str, sources: dict[str, str], metrics: dict[str, dict]) -> dict:
    """Retain independently supported findings; never accept a number without a matching metric."""
    try:
        body = json.loads(raw)
    except (TypeError, ValueError) as exc:
        raise AIError("Assistant response must be JSON.") from exc
    if not isinstance(body, dict) or not isinstance(body.get("findings"), list) or len(body["findings"]) > 12:
        raise AIError("Assistant response has no bounded findings array.")
    accepted, rejected = [], []
    for index, item in enumerate(body["findings"]):
        reason = None
        if not isinstance(item, dict):
            reason = "malformed finding"
        else:
            claim, source_id = item.get("claim"), item.get("evidence_id")
            metric_ids = item.get("metric_ids", [])
            if (not isinstance(claim, str) or not claim.strip() or len(claim) > 600 or
                    not isinstance(source_id, str) or source_id not in sources or
                    not isinstance(item.get("material"), bool) or
                    not isinstance(metric_ids, list) or len(metric_ids) > 12 or
                    any(mid not in metrics for mid in metric_ids)):
                reason = "unsupported source, metric or structure"
            elif NUMBER.search(claim) or QUANTIFIED.search(claim):
                # Numbers are presented by Python from metric IDs, not by free-form model prose.
                reason = "numerical prose must use a verified metric ID instead"
            elif source_id.startswith("METRIC-portfolio-") and "stock" in claim.lower() and "portfolio" not in claim.lower():
                reason = "portfolio metric cannot substantiate a single-stock claim"
        if reason:
            rejected.append({"index": index, "reason": reason, "material": bool(item.get("material", True)) if isinstance(item, dict) else True})
            continue
        accepted.append({"kind": str(item.get("kind", "research"))[:40], "claim": claim.strip(),
                         "evidence_id": source_id, "excerpt": sources[source_id],
                         "metric_ids": metric_ids, "metrics": {mid: metrics[mid] for mid in metric_ids},
                         "material": item["material"], "disposition": "pending"})
    return {"findings": accepted, "rejected": rejected, "tickers": [],
            "unresolved_material": any(x["material"] for x in rejected)}
