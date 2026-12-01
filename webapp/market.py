"""On-demand market retrieval with one-provider alignment and private disk cache."""
from __future__ import annotations

from datetime import date
import os
import threading
import time

import pandas as pd

from workbench.config import load_local_env
from workbench.data import (DataProviderError, align_monthly_adjusted,
                            fetch_alpha_monthly_adjusted, fetch_yahoo_adjusted,
                            validate_ticker)
from . import cache


MARKET_LOCK = threading.RLock()
LAST_ALPHA_REQUEST = 0.0
MARKET_TTL_SECONDS = 24 * 3600


def _fetch_one(ticker: str, provider: str) -> dict:
    global LAST_ALPHA_REQUEST
    today = date.today()
    if provider == "alpha":
        load_local_env()
        key = os.environ.get("ALPHA_VANTAGE_API_KEY", "")
        if not key:
            raise DataProviderError("Alpha Vantage credentials are unavailable; use Demo, cached data or Yahoo.")
        elapsed = time.monotonic() - LAST_ALPHA_REQUEST
        if LAST_ALPHA_REQUEST and elapsed < 12:
            time.sleep(12 - elapsed)
        LAST_ALPHA_REQUEST = time.monotonic()
        history, provenance, references = fetch_alpha_monthly_adjusted((ticker,), key,
            retrieved_at=today, pause_seconds=0)
        reference = references.get(ticker)
    elif provider == "yahoo":
        history, provenance = fetch_yahoo_adjusted((ticker,), date(today.year - 7, 1, 1), today,
                                                  retrieved_at=today)
        reference = None
    else:
        raise ValueError("Unknown market provider.")
    return {"ticker": ticker, "provider": provider, "retrieved_at": today.isoformat(),
            "dates": [index.date().isoformat() for index in history.prices.index],
            "adjusted_closes": [float(x) for x in history.prices[ticker]],
            "reference": reference, "source": history.source,
            "note": provenance.note}


def _entry(ticker: str, provider: str, refresh: bool) -> dict:
    identity = f"{provider}:{ticker}"
    with MARKET_LOCK:
        cached = None if refresh else cache.read("market", identity, ttl_seconds=MARKET_TTL_SECONDS)
        if cached is not None:
            return cached
        result = _fetch_one(ticker, provider)
        cache.write("market", identity, result)
        return result


def history_for(tickers: tuple[str, ...], *, provider: str = "auto",
                refresh: bool = False, years: int = 5) -> dict:
    clean = tuple(validate_ticker(t) for t in tickers)
    if not 1 <= len(clean) <= 8 or len(set(clean)) != len(clean):
        raise ValueError("Use 1–8 unique securities with valid tickers.")
    if provider not in {"auto", "alpha", "yahoo"}:
        raise ValueError("Unknown market provider.")
    load_local_env()
    choices = (["alpha", "yahoo"] if provider == "auto" and os.getenv("ALPHA_VANTAGE_API_KEY")
               else ["yahoo"] if provider == "auto" else [provider])
    failures = []
    for choice in choices:
        try:
            entries = {ticker: _entry(ticker, choice, refresh) for ticker in clean}
            # Provider histories are aligned only after every selected security succeeds.
            cutoff = date(date.today().year - years, date.today().month, 1)
            monthly = {}
            for ticker, entry in entries.items():
                series = pd.Series(entry["adjusted_closes"],
                                   index=pd.DatetimeIndex(entry["dates"]), dtype=float)
                monthly[ticker] = series[series.index.date >= cutoff]
            retrieved = max(date.fromisoformat(entry["retrieved_at"]) for entry in entries.values())
            history, provenance = align_monthly_adjusted(monthly,
                source=entries[clean[0]]["source"], retrieved_at=retrieved)
            return {"history": history, "provenance": provenance,
                    "references": {ticker: item["reference"] for ticker, item in entries.items()},
                    "provider": choice, "retrieved_at": retrieved.isoformat(),
                    "cache": "private local; 24-hour TTL; raw provider observations are not distributed"}
        except (DataProviderError, ValueError, OSError) as exc:
            failures.append(f"{choice}: {type(exc).__name__}")
    raise DataProviderError("Market history unavailable (" + "; ".join(failures) + "). Use Demo or a validated upload.")
