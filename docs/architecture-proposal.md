# Architecture — Phase 03 implemented foundation

The student-authorized product is one Streamlit workbench with **Demo** (default, offline) and **Live** (optional external services). Four workspaces—Overview, Portfolio, Research, Investment Lab—share deterministic engines. Settings and Data and Methodology are secondary. The governing requirements are the [student-supplied consolidated transcription](../requirements/capstone-requirements.md).

```text
Mandate + aligned adjusted monthly prices → portfolio estimates / optimizer
Sourced operating-company inputs + editable drivers → FCFF DCF / IBM detailed DCF
Original weights + funded trade + valuation → same-sample comparison → deterministic gates
Dated source excerpt → Purdue or exact-prompt manual output → source/numeric validation
Validated finding + case-bound human disposition → AI gate
Gates + student judgment → separate investment and system-use report fields
```

`app.py` calls `workbench/ui.py:main`. `workbench/config.py` loads ignored local `.env`; Settings shows only configured/connection status. `workbench/data.py` retrieves Alpha Vantage monthly adjusted prices (primary), Yahoo adjusted prices (secondary), SEC companyfacts and uploads, with explicit common-month alignment, bounded Alpha retry/rate-limit errors and no gap filling. Price retrieval is cached for one hour. Custom SEC annual prefills select one 10-K accession and fiscal period; missing categories remain manual. Adjusted portfolio prices and unadjusted valuation reference prices are distinct. `workbench/portfolio.py` retains long-only, fully invested arithmetic-return/sample-covariance conventions and constrained minimum-volatility optimization. `workbench/dcf.py` is a standard operating-company FCFF model, while `model/` retains Project 1's detailed IBM model. `portfolio_engine.py` retains Project 2 regression behavior. `workbench/decision.py` applies data, valuation, portfolio, mandate, hold and AI gates; system reliability has its own posture.

Demo uses the inherited IBM and Portfolio D source results plus `data/demo-derived-moments.json`: six-security annual means/covariance and exact 0/5/10 scenario results derived from one 60-month Alpha Vantage sample. No raw Alpha series is committed. Arbitrary Demo weights can compute return/volatility from moments, but no offline drawdown path; only fixed 0/5/10 drawdowns were computed from the private actual series. This remains **illustrative**: IBM's 2026-09-01 DCF and prices retrieved 2026-12-01 have different information vintages. The original five-ETF mandate, approved 15-year horizon and REVIEW HOLD remain. IBM is a hypothetical amendment, not an eligible holding.

`workbench/ai.py:call_purdue` is the shared substantive AI call. `validate_response` checks structure, source IDs, exact excerpts, numbers and eligible tickers. `context_fingerprint` binds research to mode, ticker, source, valuation and portfolio case; stale reviews cannot clear a new case. Demo's actual IBM research record is historical, source checked and still pending **student** disposition. Live offers an exact-prompt manual fallback. Python alone calculates all financial figures and controls gates. A favorable DCF cannot override a mandate breach or hold.

**Open financial decisions:** student approval of any direct-stock amendment to Portfolio D; maximum stock/position and margin-of-safety thresholds (currently editable illustration values); a documented point-in-time common analysis date and refreshed IBM assumptions; return-forecast method if needed beyond historical estimates; source/licensing review; final investment and system-use judgment. No student approval is inferred from scenario exploration. The locked AI-off prediction, independent challenge and final submission evidence remain student-owned.
