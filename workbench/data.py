"""Explicit provenance and strict common-month price preparation."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import re

import pandas as pd

from .portfolio import PriceHistory


TICKER = re.compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")


def validate_ticker(value: str) -> str:
    ticker = value.strip().upper()
    if not TICKER.fullmatch(ticker):
        raise ValueError(f"Invalid ticker: {value!r}")
    return ticker


@dataclass(frozen=True)
class PriceProvenance:
    source: str
    retrieved_at: date
    last_trading_dates: dict[str, str]
    individual_months: dict[str, int]
    aligned_months: int
    dropped_months: dict[str, int]
    note: str


def align_daily_adjusted(daily: dict[str, pd.Series], *, source: str,
                         retrieved_at: date, currency: str = "USD") -> tuple[PriceHistory, PriceProvenance]:
    """Use each security's final observed trading close in every *completed* month.

    Inner alignment is explicit. Missing interior months are rejected by PriceHistory.
    No forward filling or synthetic price observations occur.
    """
    if not daily or not source.strip() or not currency.strip():
        raise ValueError("Daily prices, source and currency are required.")
    series = {}
    last_dates = {}
    counts = {}
    final_complete_month = (pd.Timestamp(retrieved_at).to_period("M") - 1)
    for raw_ticker, raw in daily.items():
        ticker = validate_ticker(raw_ticker)
        if ticker in series or not isinstance(raw, pd.Series) or not isinstance(raw.index, pd.DatetimeIndex):
            raise ValueError("Each ticker needs one dated price series.")
        s = raw.sort_index()
        if s.index.has_duplicates or s.empty or s.index.tz is not None:
            raise ValueError("Price dates must be unique, nonempty and timezone-naive.")
        s = pd.to_numeric(s, errors="raise")
        if (s <= 0).any() or s.isna().any():
            raise ValueError("Adjusted prices must be positive and complete.")
        s = s[s.index.to_period("M") <= final_complete_month]
        if s.empty:
            raise ValueError("No completed monthly observations.")
        last_dates[ticker] = s.index[-1].date().isoformat()
        monthly = s.groupby(s.index.to_period("M")).last()
        monthly.index = monthly.index.to_timestamp("M")
        series[ticker] = monthly
        counts[ticker] = len(monthly)
    aligned = pd.concat(series, axis=1, join="inner").sort_index()
    history = PriceHistory(aligned, source, retrieved_at,
                           {ticker: currency for ticker in aligned.columns})
    provenance = PriceProvenance(source, retrieved_at, last_dates, counts, len(aligned),
                                 {t: n - len(aligned) for t, n in counts.items()},
                                 "Secondary adjusted daily prices; final trading close per completed month. "
                                 "Common months only; no filling. Historical revisions are possible.")
    return history, provenance


def uploaded_monthly_prices(frame: pd.DataFrame, *, source: str,
                            retrieved_at: date, currency: str = "USD") -> PriceHistory:
    if "Date" not in frame or frame.columns.duplicated().any():
        raise ValueError("CSV must contain one Date column and unique ticker columns.")
    prices = frame.drop(columns="Date").copy()
    prices.columns = [validate_ticker(x) for x in prices.columns]
    prices.index = pd.to_datetime(frame["Date"], errors="raise")
    return PriceHistory(prices, source, retrieved_at, {t: currency for t in prices.columns})


def fetch_yahoo_adjusted(tickers: tuple[str, ...], start: date, end: date,
                         *, retrieved_at: date) -> tuple[PriceHistory, PriceProvenance]:
    """Yahoo Finance via yfinance; secondary and revisable, never point-in-time."""
    try:
        import yfinance as yf
    except ImportError as exc:
        raise RuntimeError("Install the listed yfinance dependency for live prices.") from exc
    clean = tuple(validate_ticker(t) for t in tickers)
    if not clean or len(set(clean)) != len(clean) or end <= start:
        raise ValueError("Unique tickers and a valid date range are required.")
    daily = {}
    for ticker in clean:
        security = yf.Ticker(ticker)
        result = security.history(start=start.isoformat(), end=end.isoformat(),
                                           auto_adjust=False, actions=False)
        if result.empty or "Adj Close" not in result:
            raise ValueError(f"No adjusted price history for {ticker}; ticker may be invalid or unsupported.")
        currency = security.fast_info.get("currency")
        if currency != "USD":
            raise ValueError(f"{ticker} has currency {currency!r}; USD is required for this portfolio without an explicit FX series.")
        s = result["Adj Close"]
        s.index = pd.DatetimeIndex(s.index).tz_localize(None).normalize()
        daily[ticker] = s
    return align_daily_adjusted(daily, source="Yahoo Finance via yfinance", retrieved_at=retrieved_at)


def fetch_sec_companyfacts(ticker: str, user_agent: str, *, timeout: int = 20) -> dict:
    """Return dated SEC XBRL facts; do not guess missing DCF inputs or assumptions."""
    import requests
    ticker = validate_ticker(ticker)
    if not user_agent.strip() or "@" not in user_agent:
        raise ValueError("Set SEC_USER_AGENT to a descriptive name and real contact email.")
    headers = {"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"}
    response = requests.get("https://www.sec.gov/files/company_tickers.json", headers=headers, timeout=timeout)
    response.raise_for_status()
    matches = [x for x in response.json().values() if x.get("ticker", "").upper() == ticker]
    if len(matches) != 1:
        raise ValueError(f"{ticker} is absent from SEC's ticker mapping; manual inputs remain available.")
    cik = f"{int(matches[0]['cik_str']):010d}"
    facts_response = requests.get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json",
                                  headers=headers, timeout=timeout)
    facts_response.raise_for_status()
    payload = facts_response.json()
    if payload.get("cik") != int(cik) or "facts" not in payload:
        raise ValueError("Malformed SEC companyfacts response.")
    return {"ticker": ticker, "cik": cik, "company": payload.get("entityName", matches[0].get("title")),
            "source": f"SEC companyfacts CIK{cik}", "url": facts_response.url,
            "retrieved_at": date.today().isoformat(),
            "facts": payload["facts"]}


def recent_sec_facts(payload: dict) -> list[dict]:
    """Expose limited reported facts with filing and period dates; no DCF auto-population."""
    selected = {"Revenues": "Revenue", "RevenueFromContractWithCustomerExcludingAssessedTax": "Revenue",
                "OperatingIncomeLoss": "Operating income", "NetCashProvidedByUsedInOperatingActivities": "Operating cash flow",
                "PaymentsToAcquirePropertyPlantAndEquipment": "Capital expenditure", "CashAndCashEquivalentsAtCarryingValue": "Cash",
                "LongTermDebtCurrent": "Current long-term debt", "LongTermDebtNoncurrent": "Long-term debt"}
    us = payload.get("facts", {}).get("us-gaap", {})
    rows = []
    for tag, label in selected.items():
        for unit, items in us.get(tag, {}).get("units", {}).items():
            candidates = [x for x in items if x.get("form") in {"10-K", "10-Q"} and
                          x.get("filed") and x.get("end") and x.get("val") is not None]
            if candidates:
                x = max(candidates, key=lambda y: (y["filed"], y["end"]))
                rows.append({"metric": label, "tag": tag, "value": x["val"], "unit": unit,
                             "period_end": x["end"], "filed": x["filed"], "accession": x.get("accn", "")})
    return rows
