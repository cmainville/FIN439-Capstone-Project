"""Explicit provenance and strict common-month price preparation."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
import re
import time

import pandas as pd
import requests

from .portfolio import PriceHistory


TICKER = re.compile(r"^[A-Z][A-Z0-9.\-]{0,9}$")


class DataProviderError(RuntimeError):
    """Provider error with no credential-bearing URL or response body."""


def _alpha_json(function: str, ticker: str, key: str, *, session=requests,
                timeout: int = 25, retries: int = 2) -> dict:
    if not key:
        raise DataProviderError("Alpha Vantage key is unavailable.")
    if function not in {"TIME_SERIES_MONTHLY_ADJUSTED", "OVERVIEW", "GLOBAL_QUOTE"}:
        raise ValueError("Unsupported Alpha Vantage function.")
    for attempt in range(retries + 1):
        try:
            response = session.get("https://www.alphavantage.co/query",
                                   params={"function": function, "symbol": ticker, "apikey": key},
                                   timeout=timeout)
            if response.status_code == 429 or response.status_code >= 500:
                if attempt < retries:
                    time.sleep(min(2 ** attempt, 2))
                    continue
                raise DataProviderError("Alpha Vantage is rate limited or temporarily unavailable.")
            response.raise_for_status()
            body = response.json()
            if not isinstance(body, dict):
                raise DataProviderError("Alpha Vantage returned malformed JSON.")
            if "Note" in body or "Information" in body:
                raise DataProviderError("Alpha Vantage limit or entitlement message; check plan and retry later.")
            if "Error Message" in body:
                raise DataProviderError(f"Alpha Vantage does not recognize {ticker} for {function}.")
            return body
        except DataProviderError:
            raise
        except (requests.RequestException, ValueError) as exc:
            if attempt == retries:
                raise DataProviderError(f"Alpha Vantage connection failed ({type(exc).__name__}).") from None
            time.sleep(min(2 ** attempt, 2))
    raise DataProviderError("Alpha Vantage request failed.")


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


def align_monthly_adjusted(monthly: dict[str, pd.Series], *, source: str,
                           retrieved_at: date, currency: str = "USD") -> tuple[PriceHistory, PriceProvenance]:
    if not monthly:
        raise ValueError("At least one monthly adjusted series is required.")
    series = {}
    counts = {}
    last_dates = {}
    last_complete = pd.Timestamp(retrieved_at).to_period("M") - 1
    for raw_ticker, raw in monthly.items():
        ticker = validate_ticker(raw_ticker)
        if ticker in series or not isinstance(raw.index, pd.DatetimeIndex) or raw.index.has_duplicates:
            raise ValueError("Monthly series need unique tickers and dates.")
        s = raw.sort_index()
        if s.index.to_period("M").has_duplicates:
            raise ValueError("More than one monthly observation per ticker/month.")
        s = pd.to_numeric(s, errors="raise")
        s = s[s.index.to_period("M") <= last_complete]
        if s.empty or s.isna().any() or (s <= 0).any():
            raise ValueError(f"Incomplete or invalid adjusted monthly prices for {ticker}.")
        last_dates[ticker] = s.index[-1].date().isoformat()
        s.index = s.index.to_period("M").to_timestamp("M")
        series[ticker] = s
        counts[ticker] = len(s)
    aligned = pd.concat(series, axis=1, join="inner").sort_index()
    history = PriceHistory(aligned, source, retrieved_at,
                           {ticker: currency for ticker in aligned.columns})
    return history, PriceProvenance(source, retrieved_at, last_dates, counts, len(aligned),
                                    {t: n - len(aligned) for t, n in counts.items()},
                                    "Provider monthly adjusted close; common completed months only, no filling. "
                                    "Historical revisions possible; currency must be independently checked.")


def fetch_alpha_monthly_adjusted(tickers: tuple[str, ...], key: str, *,
                                 retrieved_at: date, start: date | None = None,
                                 end: date | None = None, session=requests,
                                 pause_seconds: float = 12.0) -> tuple[PriceHistory, PriceProvenance, dict]:
    """Alpha Vantage monthly adjusted close; reference prices are unadjusted closes."""
    clean = tuple(validate_ticker(t) for t in tickers)
    if not clean or len(set(clean)) != len(clean):
        raise ValueError("Unique tickers are required.")
    monthly, references = {}, {}
    for position, ticker in enumerate(clean):
        if position and pause_seconds:
            time.sleep(pause_seconds)
        try:
            body = _alpha_json("TIME_SERIES_MONTHLY_ADJUSTED", ticker, key, session=session)
        except DataProviderError as exc:
            raise DataProviderError(f"{ticker}: {exc}") from None
        data = body.get("Monthly Adjusted Time Series")
        if not isinstance(data, dict) or not data:
            raise DataProviderError(f"Monthly adjusted series unavailable for {ticker} under this entitlement.")
        try:
            rows = [(pd.Timestamp(day), float(values["5. adjusted close"]),
                     float(values["4. close"])) for day, values in data.items()]
        except (KeyError, ValueError, TypeError) as exc:
            raise DataProviderError(f"Malformed adjusted price fields for {ticker}.") from None
        rows.sort()
        if start is not None:
            rows = [row for row in rows if row[0].date() >= start]
        if end is not None:
            rows = [row for row in rows if row[0].date() <= end]
        if not rows:
            raise DataProviderError(f"No monthly observations in the requested window for {ticker}.")
        final_complete = pd.Timestamp(retrieved_at).to_period("M") - 1
        rows = [row for row in rows if row[0].to_period("M") <= final_complete]
        if not rows:
            raise DataProviderError(f"No completed monthly observations for {ticker}.")
        dates, adjusted, closes = zip(*rows)
        monthly[ticker] = pd.Series(adjusted, index=pd.DatetimeIndex(dates))
        references[ticker] = {"price": closes[-1], "as_of": dates[-1].date().isoformat(),
                              "source": "Alpha Vantage monthly unadjusted close"}
    history, provenance = align_monthly_adjusted(monthly, source="Alpha Vantage TIME_SERIES_MONTHLY_ADJUSTED",
                                                  retrieved_at=retrieved_at)
    return history, provenance, references


def fetch_alpha_overview(ticker: str, key: str, *, session=requests) -> dict:
    ticker = validate_ticker(ticker)
    body = _alpha_json("OVERVIEW", ticker, key, session=session)
    if body.get("Symbol", "").upper() != ticker:
        raise DataProviderError(f"Alpha Vantage overview unavailable for {ticker}.")
    return {"ticker": ticker, "name": body.get("Name", ""),
            "description": body.get("Description", ""), "sector": body.get("Sector", ""),
            "industry": body.get("Industry", ""), "currency": body.get("Currency", ""),
            "asset_type": body.get("AssetType", ""),
            "exchange": body.get("Exchange", ""), "source": "Alpha Vantage OVERVIEW",
            "retrieved_at": date.today().isoformat()}


def fetch_alpha_quote(ticker: str, key: str, *, session=requests) -> dict:
    ticker = validate_ticker(ticker)
    body = _alpha_json("GLOBAL_QUOTE", ticker, key, session=session)
    item = body.get("Global Quote", {})
    try:
        if item.get("01. symbol", "").upper() != ticker:
            raise ValueError("symbol mismatch")
        price = float(item["05. price"])
        as_of = date.fromisoformat(item["07. latest trading day"])
        if price <= 0:
            raise ValueError("nonpositive quote")
    except (ValueError, TypeError, KeyError):
        raise DataProviderError(f"Unadjusted reference quote unavailable for {ticker}.") from None
    return {"ticker": ticker, "price": price, "as_of": as_of.isoformat(),
            "source": "Alpha Vantage GLOBAL_QUOTE, unadjusted market price",
            "retrieved_at": date.today().isoformat()}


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
    payload_cik = payload.get("cik")
    if (isinstance(payload_cik, bool) or not str(payload_cik).isdigit() or
            int(payload_cik) != int(cik) or not isinstance(payload.get("facts"), dict)):
        raise ValueError("Malformed SEC companyfacts response.")
    try:
        submissions_response = requests.get(f"https://data.sec.gov/submissions/CIK{cik}.json", headers=headers, timeout=timeout)
        submissions_response.raise_for_status()
        submissions = submissions_response.json()
    except Exception:
        submissions = {}
    return {"ticker": ticker, "cik": cik, "company": payload.get("entityName", matches[0].get("title")),
            "source": f"SEC companyfacts CIK{cik}", "url": facts_response.url,
            "retrieved_at": date.today().isoformat(), "facts": payload["facts"],
            "submissions": submissions}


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


def annual_sec_operating_inputs(payload: dict, *, available_by: date) -> dict:
    """One 10-K accession and period; only unambiguous reported facts are suggested.

    Forecast growth, WACC, working-capital investment, reference price and
    operating cash reserve remain analyst inputs.
    """
    us = payload.get("facts", {}).get("us-gaap", {})
    revenue_tags = ("RevenueFromContractWithCustomerExcludingAssessedTax", "Revenues",
                    "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet")
    def candidates(tag: str, unit: str = "USD") -> list[dict]:
        return [x for x in us.get(tag, {}).get("units", {}).get(unit, [])
                if x.get("form") == "10-K" and x.get("fp") == "FY" and x.get("accn")
                and x.get("filed") and x["filed"] <= available_by.isoformat()
                and x.get("end") and x.get("val") is not None]
    revenue_items = [(item, tag) for tag in revenue_tags for item in candidates(tag)]
    if not revenue_items:
        raise ValueError("No filed annual revenue fact available by this analysis date.")
    # Choose the newest compatible filing across tags. A preferred legacy tag can
    # disappear after an issuer changes its presentation (NVDA did in FY 2023).
    anchor, revenue_tag = max(revenue_items, key=lambda pair: (pair[0]["end"], pair[0]["filed"]))
    accession, period_end = anchor["accn"], anchor["end"]
    if not anchor.get("start"):
        raise ValueError("Annual revenue must declare a fiscal period start.")
    def same(tag: str, *, instant: bool = False, unit: str = "USD") -> dict | None:
        matches = [x for x in candidates(tag, unit) if x["accn"] == accession and x["end"] == period_end
                   and ((not x.get("start")) if instant else x.get("start") == anchor["start"])]
        return max(matches, key=lambda x: x.get("start", "")) if matches else None
    chosen = {"revenue": (anchor, revenue_tag)}
    mapping = {"operating_income": "OperatingIncomeLoss",
               "depreciation_amortization": "DepreciationDepletionAndAmortization",
               "capital_expenditures": "PaymentsToAcquirePropertyPlantAndEquipment",
               "tax_expense": "IncomeTaxExpenseBenefit",
               "pretax_income": "IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest"}
    for label, tag in mapping.items():
        item = same(tag)
        if item:
            chosen[label] = (item, tag)
    diluted = same("WeightedAverageNumberOfDilutedSharesOutstanding", unit="shares")
    if diluted:
        chosen["diluted_shares"] = (diluted, "WeightedAverageNumberOfDilutedSharesOutstanding")
    for label, tag in (("cash", "CashAndCashEquivalentsAtCarryingValue"),
                       ("debt_current", "LongTermDebtCurrent"),
                       ("debt_noncurrent", "LongTermDebtNoncurrent")):
        item = same(tag, instant=True)
        if item:
            chosen[label] = (item, tag)
    # These are observed facts, not a complete company-specific forecast.
    return {"ticker": payload.get("ticker"), "company": payload.get("company"),
            "period_end": period_end, "filed": anchor["filed"], "accession": accession,
            "retrieved_at": payload.get("retrieved_at"), "source": payload.get("url"),
            "unit": "USD", "facts": {name: {"value": item["val"], "tag": tag,
                                     "unit": "shares" if name == "diluted_shares" else "USD",
                                     "start": item.get("start"), "end": item["end"]}
                                for name, (item, tag) in chosen.items()}}
