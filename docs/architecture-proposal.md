# Architecture — Phase 03.1 local product

The governing [student-supplied requirements transcription](../requirements/capstone-requirements.md) applies. The primary app is a local FastAPI server (`webapp/server.py`) serving buildless HTML/CSS/JavaScript and a bundled Plotly browser library. `webapp/service.py` adapts the existing Python engines to JSON. The prior Streamlit `app.py` stays as a backup; no financial engine was replaced. Demo is the initial mode and makes no provider or AI request on startup. Live requests data or AI only after a user action.

```text
Browser: Dashboard | Portfolio | Research | Simulation | AI Assistant
         Settings and Methodology in secondary navigation
  ↓ JSON, no credentials
FastAPI routes → workflow service → existing Python engines and decision gates
                      ↘ private bounded market/SEC cache, on-demand providers
                      ↘ shared Purdue client and evidence validation
```

`workbench/portfolio.py` calculates aligned monthly historical means, sample covariance, volatility, growth, drawdown and constrained minimum-volatility weights. `workbench/dcf.py` values supported operating companies; `model/` retains detailed IBM valuation. `workbench/decision.py` controls valuation, data, mandate, portfolio impact, implementation-hold and AI gates and separates investment eligibility from system reliability. `portfolio_engine.py` and Project 2 snapshots preserve regression results. All client inputs are revalidated in Python. Unknown securities receive conservative direct-stock treatment until server-held SEC or Alpha evidence verifies their type; a browser classification claim cannot relax a constraint. Benchmarks can sit outside the eligible holding universe.

`webapp/market.py` fetches completed monthly adjusted Alpha observations on demand, with one-provider Yahoo fallback, common-date alignment and no gap filling. `webapp/cache.py` stores at most 40 private JSON entries with 24-hour market/SEC and four-hour overview/quote lifetimes. It is ignored by Git and is not a distributed data source. `workbench/data.py` selects SEC annual items from one 10-K accession and fiscal period, including same-period diluted shares when available. Incomplete facts remain incomplete. The browser requires an explicit analyst approval before a custom DCF runs. The Research screen displays source periods and separates reported facts from assumptions. Live valuation remains unavailable for unsupported financial institutions.

Demo uses inherited Portfolio D prices and IBM DCF plus [derived six-security moments](../data/demo-derived-moments.json) for illustrative IBM 0/5/10 comparisons. Raw Alpha series are not committed. Exact reconstructed IBM scenario drawdowns exist only for 0/5/10 when funded from VTI; arbitrary weights use derived moments without a historical path. The original five-ETF mandate, 15-year horizon and REVIEW HOLD remain. The inherited September IBM DCF and December-retrieved market series do not form an actionable common-date case.

`workbench/ai.py:call_purdue` remains the substantive AI call. `webapp/service.py:propose_portfolio` validates a Purdue candidate list, fetches prices, then delegates final allocation to Python optimization. `ai_interaction` grounds research in dated SEC facts; `validate_response` checks source IDs, exact excerpts, numeric claims and tickers. The browser can export the actual prompt/response and record human dispositions. A pending or incompatible review cannot clear the investment gate. Historical Demo AI evidence is visibly recorded and never treated as a new Live review. Credentials are loaded server-side from ignored `.env`; no browser route returns them.

**Pending financial decisions:** any IBM direct-stock mandate amendment; direct-stock and position caps; final margin-of-safety and return rules; a supported common point-in-time IBM valuation/market case; source licensing review; student disposition of AI findings; and final two-part committee judgment. Student-owned AI-off prediction and independent validation remain untouched.
# Implemented Phase 03.2 extension

`webapp/service.py::research_lookup` orchestrates Live research. `workbench/research_agent.py::run_research_agent` is the load-bearing AI tool loop: Purdue requests only five allowlisted read functions; Python executes and caches them. `webapp/sec_filings.py::filing_passages` extracts bounded 10-K/10-Q narrative with accession, filed date, URL and retrieval date. `workbench/ai.py::validate_response` checks source IDs and rejects numerical qualitative claims; Python attaches original passages. The browser receives a report and editable DCF inputs, never credentials. `calculate_custom_dcf` remains the sole Live FCFF calculator; `simulate` recomputes it from approved inputs and binds funding, mandate, data dates and policy to a case ID.

The Research page groups findings by business, thesis, risk, catalyst and valuation topic, and shows when a category lacks source-supported evidence. Illustrative DCF defaults are labeled and require user approval; they are not reported facts or verified AI forecasts.

## Phase 03.3 valuation extension

`workbench/valuation_prepare.py::recover_inputs` searches same-accession and same-duration SEC XBRL alternatives before attempting a component estimate. `extract_filing_da` uses Purdue solely to locate a line in a bounded SEC cash-flow passage; Python verifies the source, period, USD millions, definition and exact amount. `propose_assumptions` is the load-bearing forecast AI component: one source-cited JSON proposal and at most one correction, checked by `validate_assumptions` against numerical bounds and historical benchmarks. Exact prompts, responses and failed attempts remain in private cache. `webapp/service.py::_prepare_preliminary` orchestrates this during Analyze and calls the existing DCF engine with revenue-scaled drivers. A preliminary record is explicitly unapproved and cannot satisfy Simulation's server-recomputed approved valuation gate. The user can edit advanced inputs and approve assumptions for decision-use analysis. Data and model uncertainty remain visible.
