AI tools and purposes: Codex assisted implementation, documentation and test execution; Purdue GenAI Studio `gpt-oss:120b` produced recorded IBM research and supports optional live portfolio and company research. The student owns the analysis and all final investment and system-use decisions; independent student review is pending. This project is for education, not investment advice.

# FIN43900 Investment Decision Workbench

A local, browser-based research and portfolio platform for an investment committee analyst. It connects fundamental valuation to portfolio risk and explicit policy gates, then separates the suggested investment action from the system-use assessment. The [governing requirements](requirements/capstone-requirements.md) are a student-supplied consolidated transcription.

**Phase 03.4 technical release status: NOT READY (2026-12-02).** Actual Chrome testing found incomplete Live research coverage and untested core Live workflows. NVDA's stale SEC annual-tag selection and missing capex path were corrected; a later browser run produced an unapproved preliminary DCF and SEC narrative report. The clean-copy offline Demo path passed. See the [release acceptance record](docs/release-readiness.md). A passing test suite does not imply financial or academic approval.

## Launch

Use Python **3.14** (tested with 3.14.7). On macOS or Linux:

```bash
./run.sh
```

Open **http://127.0.0.1:8765**. The script creates or reuses `.venv`, installs pinned packages only when versions differ, then starts the FastAPI server on localhost. Demo needs no credentials or network after installation. If port 8765 is occupied, use `FIN439_PORT=8766 ./run.sh` and open the printed URL. Stop with Ctrl+C.

Manual equivalent:

```bash
python3.14 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m uvicorn webapp.server:app --host 127.0.0.1 --port 8765 --no-access-log
```

Windows PowerShell:

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn webapp.server:app --host 127.0.0.1 --port 8765 --no-access-log
```

The previous Streamlit UI remains available as a backup: `.venv/bin/python -m streamlit run app.py` (Windows: `.venv\Scripts\python.exe`).

## Start with Demo

Choose **Explore the demo** on the welcome panel. The Dashboard already contains Portfolio D capital, five holdings, historical return, volatility, drawdown, allocation and benchmark growth. Portfolio lets you inspect or change allocations and restore the original mandate. Research shows the inherited IBM detailed DCF and dated, **recorded** Purdue evidence. Simulation compares 0%, 5% and 10% direct IBM sleeves funded by VTI, plus proportional reductions or additional capital. The IBM sleeve is hypothetical: the original five-ETF mandate and **REVIEW HOLD** remain, and the September valuation does not share a decision-ready information vintage with the later market sample. The 20% margin-of-safety threshold is illustrative and editable.

[Visible executed output](output/reference-case.md) gives actual inherited and integrated illustrative results without running the app. Demo uses permitted frozen Project 2 prices and derived six-security moments; raw external Alpha prices are not distributed. Exact drawdowns are available for inherited Portfolio D and the fixed 0/5/10 IBM scenarios. Arbitrary Demo IBM weights have return/volatility estimates from moments but no reproducible offline drawdown path.

## Use Live research

Switch to **Live** for custom portfolios. The onboarding/profile asks only for capital, horizon, qualitative risk, objective and ETF/stock preference. Numerical limits are optional and become enforceable only after explicit approval. Generate Portfolio asks Purdue to select 2–4 names from the documented seven-security starter universe (VTI, VXUS, XLE, IWM, IAU, IBM, MSFT); Python validates candidates and aligned prices, then solves the constrained minimum-volatility allocation. Accept, edit or reject the result. Holdings can be searched, reallocated, saved in browser storage, imported and exported as credential-free JSON. Custom tickers are allowed after source confirmation; the seven names are the AI starter universe, not a hardcoded portfolio limit.

In Research, search a ticker and select **Analyze**. SEC companyfacts and filing metadata, Alpha quotes and adjusted historical prices are requested independently on demand. Provider failures are summarized together, and available SEC evidence can still be sent to Purdue for qualitative review; failed source validation is explicitly shown as unavailable. Available same-period facts suggest historical benchmarks; source periods and gaps remain visible. Confirm or edit all reported inputs and analyst forecast assumptions before calculating the standardized operating-company FCFF DCF. The model blocks missing inputs and financial institutions. Manual sourced entry remains available when providers omit categories. **Evaluate in Portfolio** carries the selected company to Simulation. A stock increase cannot clear without a valid, sufficiently recent valuation, an eligible mandate, data review and resolved AI evidence. AI findings are source/excerpt/number checked and bound to the exact security and case. The exact prompt, response, validation and human dispositions can be exported. A manual AI fallback accepts an actual pasted response only against the exact current prompt.

For Live, copy [.env.example](.env.example) to ignored `.env` and set `ALPHA_VANTAGE_API_KEY`, `GENAI_API_KEY` and a descriptive `SEC_USER_AGENT`. The app loads it automatically. Settings displays configured status and explicit connection tests, never credential values. [Purdue](https://docs.rcac.purdue.edu/services/genai/api/), [Alpha Vantage](https://www.alphavantage.co/documentation/) and [SEC](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) document the services. External retrieval may be slow, rate limited or incomplete; the app never substitutes invented facts.

## Methods and boundaries

Adjusted monthly closes are aligned to consecutive common dates without filling. Annual historical return is mean monthly simple return ×12; covariance is sample monthly covariance ×12; volatility is its square root. Wealth and drawdown are historical constant-weight reconstructions, not out-of-sample tests or return forecasts. Unadjusted reference quotes are separate from adjusted return series. DCF upside is not an annual expected return. Direct single-stock weight does not measure ETF issuer look-through. Live provider cache is private, bounded and ignored by Git; refresh is explicit. Market observations retrieved after an analysis date do not establish point-in-time availability.

The IBM Project 1 valuation and Project 2 five-ETF results remain regression references. The later six-security Alpha sample supports an **illustrative** same-sample comparison, not an approved current IBM trade. Any IBM mandate amendment, refreshed DCF assumptions, final policy limits, student AI-output challenge, AI-off Locked Changed-Input record, independent verification and final committee judgments remain student-owned. See [validation and AI use](docs/validation-and-ai-use.md) and the [requirements tracker](docs/requirements-tracker.md).

## Verify and repository map

```bash
.venv/bin/python -m unittest discover -s tests -q
node --check webapp/static/app.js       # optional developer check; Node is not needed to run the app
node tests/frontend_smoke.js             # optional DOM smoke harness
.venv/bin/python -m scripts.build_reference_output
```

The final isolated test count and actual Chrome acceptance results are in [release readiness](docs/release-readiness.md). Chrome clicks confirmed the Demo dashboard, IBM research, selected portfolio edits and two simulation funding modes, plus partial Live AAPL/MSFT/NVDA and Assistant behavior. Interactive acceptance remains incomplete. [webapp/server.py](webapp/server.py) serves the custom HTML/CSS/JS and JSON API; [webapp/service.py](webapp/service.py) orchestrates workflows; [workbench/](workbench/) contains portfolio, DCF, data, AI and decision controls; [model/](model/) retains the Project 1 IBM engine; [portfolio_engine.py](portfolio_engine.py) retains the Project 2 reference engine; [app.py](app.py) is the Streamlit backup.
# Phase 03.2 research workflow (2026-12-01)

From the repository root, run `./run.sh`, then open `http://127.0.0.1:8765` (or use `FIN439_PORT` to change the port). Demo needs no credentials. For Live, place existing `GENAI_API_KEY`, `SEC_USER_AGENT`, and optional `ALPHA_VANTAGE_API_KEY` in ignored `.env`. Use Research → ticker → Analyze. Purdue chooses bounded read tools; SEC facts and 10-K/10-Q passages are primary evidence. Review AI findings and DCF assumptions before calculation; Simulation requires an explicit new-security mandate amendment and all mandatory gates.

The load-bearing AI component is `workbench/research_agent.py::run_research_agent`. It validates tool names and ticker-only arguments, limits calls and time, caches duplicate calls, and keeps data retrieval in Python. `webapp/service.py::research_lookup` binds sources and validation. Live AAPL/MSFT results on 2026-12-01 passed source-ID validation after one corrective prompt; they remain pending human review. Recorded IBM Demo is historical, and its original REVIEW HOLD remains.

## Phase 03.3 preliminary valuation

Live Research → Analyze now attempts a preliminary DCF automatically. `workbench/valuation_prepare.py::recover_inputs` checks same-accession, same-period SEC XBRL alternatives and labels constructed estimates; `extract_filing_da` can locate a direct D&A line in an original SEC cash-flow passage, subject to exact unit, date and line validation. `propose_assumptions` requests nine source-cited forecast drivers from Purdue with one corrective retry, and Python checks bounds and historical consistency. `webapp/service.py::_prepare_preliminary` calls the existing DCF engine for revenue-scaled bear/base/bull values and sensitivities. Review and approve material assumptions in Research before the valuation can support Simulation. Partial or unsupported inputs remain blocked.

On 2026-12-01, cached Live SEC and quote evidence produced unapproved preliminary base values of **AAPL $211.16** versus a $351.19 quote and **MSFT $241.27** versus a $475.46 quote. MSFT D&A is a labeled $39.0 billion estimate from same-filing depreciation ($34.3 billion) plus intangible amortization ($4.7 billion); the filing's $38.534 billion “depreciation, amortization, and other” adjustment is a separate cross-check. Forecast responses were retrieved live earlier in this development run and revalidated from the private cache for the final check. Values are model outputs, not approved investment recommendations. See [validation and AI use](docs/validation-and-ai-use.md).
