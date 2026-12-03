"""Bounded SEC filing passage retrieval. Filing text is evidence, never instructions."""
from __future__ import annotations

from datetime import date
from html.parser import HTMLParser
import re

import requests

from . import cache


class _Text(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts: list[str] = []
        self.skip = 0

    def handle_starttag(self, tag, attrs):
        if tag in {"script", "style"}:
            self.skip += 1
        if tag in {"p", "div", "h1", "h2", "h3", "tr"}:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag in {"script", "style"} and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


HEADINGS = {
    "business": r"(?:item\s*1\.?\s*business|business overview)",
    "risk_factors": r"item\s*1a\.?\s*risk factors",
    "mda": r"item\s*7\.?\s*management.s discussion and analysis",
    "segments": r"(?:segment information|operating segments)",
    "developments": r"(?:recent developments|business developments)",
    "balance_sheet": r"(?:consolidated balance sheets|consolidated statements of financial position)",
    "income_statement": r"consolidated statements of (?:income|operations|earnings)",
    "cash_flow_statement": r"adjustments to reconcile net income to net cash from operations",
    "depreciation_footnote": r"during fiscal years \d{4}, \d{4}, and \d{4}, depreciation expense",
}


def filing_passages(sec: dict, user_agent: str, *, max_filings: int = 2,
                    timeout: int = 18, session=requests) -> list[dict]:
    """Read at most a recent 10-K and 10-Q; keep short, attributable excerpts."""
    recent = sec.get("submissions", {}).get("filings", {}).get("recent", {})
    if not recent:
        stored = cache.read("submissions", sec["cik"], ttl_seconds=86400)
        if stored is None:
            response = session.get(f"https://data.sec.gov/submissions/CIK{sec['cik']}.json",
                headers={"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"}, timeout=timeout)
            response.raise_for_status()
            stored = response.json()
            cache.write("submissions", sec["cik"], stored)
        recent = stored.get("filings", {}).get("recent", {})
    chosen = []
    for index, form in enumerate(recent.get("form", [])):
        if form not in {"10-K", "10-Q"} or form in {item["form"] for item in chosen}:
            continue
        try:
            accession = recent["accessionNumber"][index]
            filed = recent["filingDate"][index]
            document = recent["primaryDocument"][index]
            if (not re.fullmatch(r"\d{10}-\d{2}-\d{6}", accession) or
                    not re.fullmatch(r"[\w.\-]+", document) or
                    date.fromisoformat(filed) > date.today()):
                continue
            url = f"https://www.sec.gov/Archives/edgar/data/{int(sec['cik'])}/{accession.replace('-', '')}/{document}"
            chosen.append({"form": form, "accession": accession, "filed": filed, "url": url})
        except (KeyError, IndexError, ValueError, TypeError):
            continue
        if len(chosen) >= max_filings:
            break
    passages = []
    for filing in chosen:
        identity = filing["accession"] + ":v5"
        stored = cache.read("filing", identity, ttl_seconds=7 * 86400)
        if stored is not None:
            passages.extend(stored.get("passages", []))
            continue
        response = session.get(filing["url"], headers={"User-Agent": user_agent,
            "Accept-Encoding": "gzip, deflate"}, timeout=timeout)
        response.raise_for_status()
        if len(response.content) > 12_000_000:
            raise ValueError("SEC filing exceeded the retrieval size limit.")
        parser = _Text()
        parser.feed(response.text)
        text = re.sub(r"[ \t\xa0]+", " ", "".join(parser.parts))
        text = re.sub(r"\n{3,}", "\n\n", text)
        rows = []
        for section, heading in HEADINGS.items():
            matches = list(re.finditer(heading, text, re.I))
            match = next((item for item in matches if item.start() > 10000 and
                          len(re.findall(r"\bitem\s+\d", text[item.end():item.end()+1000], re.I)) < 4), None)
            if not match:
                continue
            excerpt = (text[max(0, match.start()-350):match.end()+2100] if section == "cash_flow_statement"
                       else text[match.end():match.end() + 2600]).strip()
            if len(excerpt) < 100:
                continue
            rows.append({"id": f"SEC-{sec['ticker']}-{filing['accession']}-{section}",
                "ticker": sec["ticker"], "section": section, "form": filing["form"],
                "accession": filing["accession"], "filed": filing["filed"], "url": filing["url"],
                "retrieved_at": date.today().isoformat(), "passage": excerpt})
        cache.write("filing", identity, {"passages": rows})
        passages.extend(rows)
    return passages
