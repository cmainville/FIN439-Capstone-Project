"""One guarded Purdue GenAI Studio client and shared response validation."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
import re

import requests

from .data import validate_ticker


BASE_URL = "https://genai.rcac.purdue.edu/api"
ROLES = {"strategist", "equity_research", "synthesis"}


class AIError(RuntimeError):
    pass


@dataclass(frozen=True)
class AIResult:
    prompt: str
    response: str
    origin: str  # api or manual; fixtures are never labeled live
    model: str
    validated: dict
    interaction_utc: str
    context_id: str = ""


def context_fingerprint(context: dict) -> str:
    """Bind a review to ticker, dated evidence, financial case and operating mode."""
    if not context or not context.get("ticker") or not context.get("mode"):
        raise ValueError("AI context needs ticker and mode.")
    return hashlib.sha256(json.dumps(context, sort_keys=True, default=str).encode()).hexdigest()


def api_key() -> str | None:
    return os.environ.get("GENAI_API_KEY") or None


def available_models(key: str, *, timeout: int = 20, session=requests) -> list[str]:
    if not key:
        raise AIError("GENAI_API_KEY is absent.")
    try:
        response = session.get(f"{BASE_URL}/models", headers={"Authorization": f"Bearer {key}"}, timeout=timeout)
        response.raise_for_status()
        data = response.json()
        items = data.get("data", data) if isinstance(data, dict) else data
        models = [x["id"] for x in items if isinstance(x, dict) and isinstance(x.get("id"), str)]
        if not models:
            raise AIError("No available model IDs were returned.")
        return models
    except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
        raise AIError(f"Purdue model discovery failed: {type(exc).__name__}") from exc


def call_purdue(prompt: str, model: str, key: str | None = None, *,
                timeout: int = 120, session=requests) -> str:
    key = key or api_key()
    if not key:
        raise AIError("GENAI_API_KEY is absent; use manual fallback or deterministic analysis.")
    if not prompt.strip() or not model.strip():
        raise AIError("Prompt and an account-available model ID are required.")
    try:
        response = session.post(f"{BASE_URL}/chat/completions",
                                headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
                                json={"model": model, "messages": [{"role": "user", "content": prompt}],
                                      "stream": False}, timeout=timeout)
        response.raise_for_status()
        body = response.json()
        if not isinstance(body, dict) or not isinstance(body.get("choices"), list) or not body["choices"]:
            raise AIError("Purdue returned no completion (possibly rate limited).")
        content = body["choices"][0].get("message", {}).get("content")
        if not isinstance(content, str) or not content.strip():
            raise AIError("Purdue returned empty or malformed completion content.")
        return content
    except (requests.RequestException, ValueError, TypeError, KeyError) as exc:
        raise AIError(f"Purdue request failed: {type(exc).__name__}") from exc


def make_prompt(role: str, *, question: str, evidence: dict[str, str],
                calculated: dict | None = None) -> str:
    if role not in ROLES or not question.strip() or not evidence:
        raise ValueError("AI role, question and dated evidence are required.")
    instruction = {
        "strategist": "Propose only eligible ticker candidates. Explain selection and qualitative risks. Do not invent returns or approve trades.",
        "equity_research": "Find material business risks, contradictory evidence and assumptions needing review. Quote exact supporting excerpts.",
        "synthesis": "Summarize supplied deterministic results and accepted findings. Do not change calculation or decision gates.",
    }[role]
    return (f"Role: {role}. {instruction}\nQuestion: {question}\n"
            "Return JSON only: {\"findings\":[{\"kind\":\"rationale or risk\",\"claim\":\"...\",\"evidence_id\":\"...\","
            "\"excerpt\":\"exact substring of evidence\",\"material\":true}],"
            "\"tickers\":[\"TICKER\"]}. Use empty arrays when inapplicable. "
            "Do not include numerical claims unless the number occurs in the cited excerpt.\n"
            f"Evidence (IDs and exact text): {json.dumps(evidence, sort_keys=True)}\n"
            f"Deterministic results (read only): {json.dumps(calculated or {}, sort_keys=True, default=str)}")


def validate_response(raw: str, *, role: str, evidence: dict[str, str],
                      eligible_tickers: set[str] | None = None,
                      attach_excerpts: bool = False) -> dict:
    if role not in ROLES:
        raise ValueError("Unknown AI role.")
    try:
        result = json.loads(raw)
    except (ValueError, TypeError) as exc:
        raise AIError("AI output must be a JSON object; pasted output uses the same rule.") from exc
    if not isinstance(result, dict) or not isinstance(result.get("findings"), list) or not isinstance(result.get("tickers"), list):
        raise AIError("AI output lacks findings or tickers arrays.")
    verified = []
    for finding in result["findings"]:
        if not isinstance(finding, dict):
            raise AIError("Malformed finding.")
        claim, source_id, excerpt = (finding.get(k) for k in ("claim", "evidence_id", "excerpt"))
        valid_text = isinstance(claim, str) and bool(claim.strip()) and isinstance(source_id, str) and bool(source_id.strip())
        valid_excerpt = (attach_excerpts or (isinstance(excerpt, str) and bool(excerpt.strip()) and
                                             source_id in evidence and excerpt in evidence[source_id]))
        if (not valid_text or not valid_excerpt or
                source_id not in evidence or
                not isinstance(finding.get("material"), bool)):
            raise AIError("Finding has unsupported source, excerpt or materiality.")
        if role == "strategist" and finding.get("kind") not in {"rationale", "risk"}:
            raise AIError("Strategist findings need rationale or risk kind.")
        numbers = set(re.findall(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?%?", claim))
        if attach_excerpts and numbers:
            raise AIError("Qualitative research findings must leave numerical claims to verified financial facts.")
        if not numbers.issubset(set(re.findall(r"(?<![A-Za-z])[-+]?\d+(?:\.\d+)?%?", evidence[source_id]))):
            raise AIError("Numerical claim is not in its cited source text.")
        verified.append({"claim": claim, "evidence_id": source_id,
                         "excerpt": evidence[source_id] if attach_excerpts else excerpt,
                         "material": finding["material"], "kind": finding.get("kind", "research"),
                         "disposition": "pending"})
    tickers = []
    for value in result["tickers"]:
        if not isinstance(value, str):
            raise AIError("Proposed ticker is not text.")
        ticker = validate_ticker(value)
        if eligible_tickers is None or ticker not in eligible_tickers or ticker in tickers:
            raise AIError(f"Proposed ticker {ticker} is not in the validated eligible universe.")
        tickers.append(ticker)
    if role == "strategist" and not tickers:
        raise AIError("Strategist returned no eligible candidates.")
    if role == "strategist" and {f["kind"] for f in verified} != {"rationale", "risk"}:
        raise AIError("Strategist needs both source-linked rationale and risk findings.")
    if role == "equity_research" and not verified:
        raise AIError("Research analyst returned no supported findings.")
    return {"findings": verified, "tickers": tickers}


def process_response(prompt: str, raw: str, *, origin: str, model: str, role: str,
                     evidence: dict[str, str], eligible_tickers: set[str] | None = None,
                     context_id: str = "", attach_excerpts: bool = False) -> AIResult:
    if origin not in {"api", "manual"}:
        raise ValueError("Origin must identify an actual API or manual response.")
    return AIResult(prompt, raw, origin, model,
                    validate_response(raw, role=role, evidence=evidence, eligible_tickers=eligible_tickers,
                                      attach_excerpts=attach_excerpts),
                    datetime.now(timezone.utc).isoformat(), context_id)
