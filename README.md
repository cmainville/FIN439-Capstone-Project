AI tools and purposes: Codex assisted implementation, documentation and test execution; Purdue GenAI Studio `gpt-oss:120b` produced the dated IBM research responses recorded in `output/ai-ibm-research.json` and can support optional live research. The student owns the analysis and all final investment and system-use decisions; independent student review is pending. This project is for education, not investment advice.

# FIN43900 Investment Decision Workbench

A Streamlit system for an investment committee analyst to examine a mandate, portfolio, operating-company valuation, funded trade and two separate decisions: investment action and whether the system merits use. **Demo** starts by default and works offline without credentials. **Live** supports custom portfolios, SEC facts, Alpha Vantage primary or Yahoo secondary prices, manual CSVs and guarded Purdue research. Calculated gates do not enter the student's final judgment.

## Launch

Use Python **3.14** (the pinned dependencies were tested on 3.14.7). On macOS/Linux, from a fresh clone:

```bash
./run.sh
```

The script checks Python, creates/reuses `.venv`, installs the exact pinned versions if needed and launches Demo. No keys or network are needed after dependencies are installed. Manual equivalent:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Windows PowerShell equivalent (install Python 3.14 first):

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL Streamlit displays, usually `http://localhost:8501`. Select **Demo** or **Live** in the sidebar. The primary workspaces are Overview, Portfolio, Research and Investment Lab; Settings and Data and Methodology are under More.

## Use the reference case

1. **Overview** shows original Portfolio D and the inherited IBM valuation. **Portfolio** preserves the approved 15-year, five-ETF mandate and REVIEW HOLD; edit illustrative weights or restore Portfolio D.
2. **Research** adjusts IBM WACC and terminal growth while keeping its September 1, 2026 valuation date. It displays the actual historical Purdue response and deterministic validation. The student has not disposed of the finding; edited valuation/portfolio inputs invalidate the recorded review.
3. **Investment Lab** sets 0–10% direct IBM funded by VTI. The 0/5/10 cases have actual monthly drawdowns; other weights use the same derived annual means/covariance but have no reconstructable offline drawdown. Review the separate valuation, mandate, date, hold and AI gates. Export Markdown and JSON; student judgment fields start pending.
4. [Visible executed output](output/reference-case.md) gives the inherited values and 0/5/10 illustrative comparison without running the app. It does **not** present an approved investment.

## Live workflow

Set an independent investor mandate in **Portfolio**, with eligible tickers, stock classification, benchmark and explicit numerical caps. Qualitative tolerance and horizon do not silently create numerical limits. Fetch monthly adjusted Alpha Vantage prices, use Yahoo as a secondary provider, or upload a sourced adjusted-price CSV (`Date` plus ticker columns). The benchmark may be outside the eligible universe. Save fully invested manual weights or inspect a feasible minimum-volatility alternative. Optional Purdue candidates are checked against eligible tickers and the aligned price sample; Python optimizes weights, and the user elects whether to apply them.

In **Research**, load optional SEC companyfacts/Alpha overview and quote for an operating stock. Same-accession, same-period annual SEC items can prefill available reported values; missing inputs and forecast assumptions need review. The standardized FCFF DCF is not IBM's detailed three-statement model. Financial institutions are rejected. Supply a dated disclosure excerpt for AI risk analysis, then review every material finding. The manual fallback preserves the exact displayed prompt, pasted actual response, model label and deterministic validation. **Investment Lab** moves weight between aligned securities and shows both portfolios on the same sample. Adding a ticker requires refreshing the price set first. Data attestation, valuation, classification, AI review and student decisions are bound to the current case; changed inputs invalidate them.

For optional local connections, copy [.env.example](.env.example) to `.env` and fill `ALPHA_VANTAGE_API_KEY`, `GENAI_API_KEY`, and a descriptive `SEC_USER_AGENT` with your contact. The app loads `.env` automatically; never commit it. Settings displays only configured status and connection-test results. [Purdue API](https://docs.rcac.purdue.edu/services/genai/api/), [Alpha Vantage API](https://www.alphavantage.co/documentation/) and [SEC APIs](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) are the official references.

## Methods and limits

Adjusted monthly prices are aligned to completed common months without filling. Annual return is the arithmetic monthly simple-return mean ×12; sample covariance ×12 gives annualized volatility. Wealth/drawdown are historical constant-weight reconstructions, not out-of-sample tests. DCF upside and margin of safety are not annual expected returns. Alpha monthly **adjusted** closes drive portfolio analytics; unadjusted quotes/reference closes are separately identified. ETF issuer look-through is unknown. Market history may be revised after its observation date.

The 2026-12-01 Alpha retrieval produced 60 common months (2021-10 to 2026-09), 59 returns and derived six-asset moments. Raw Alpha observations were kept outside this repository because API access does not establish redistribution permission. The inherited Project 1 IBM DCF and Project 2 ETF results remain separate regression references. The September 1 valuation and December-retrieved market sample do not create an actionable common point-in-time case. IBM is outside the five-ETF mandate; REVIEW HOLD persists. Yahoo VTI retrieval failed again in an authorized network test. SEC annual facts were retrieved, but omitted facts remain manual and require analyst review. No refreshed IBM DCF has been asserted.

The actual Purdue response initially failed a numerical-source check after unit conversion; a stricter retry passed structural and excerpt checks. This is developer validation, **not** the student's required AI-output challenge or accepted finding. Human disposition, financial policy approval, independent changed-input record, final committee decision, three videos/transcripts, manifest and outside-machine grader reproduction remain pending. See [validation and AI use](docs/validation-and-ai-use.md) and the [requirements tracker](docs/requirements-tracker.md).

## Verify and repository map

```bash
.venv/bin/python -m unittest discover -s tests -q
.venv/bin/python -m scripts.build_reference_output
```

On Windows, use `.venv\Scripts\python.exe`. The test suite has 80 local passes as of 2026-12-01. [app.py](app.py) enters the UI in [workbench/ui.py](workbench/ui.py); [workbench/](workbench/) houses financial, data, AI and decision logic; [model/](model/) is reused Project 1 IBM logic; [portfolio_engine.py](portfolio_engine.py) and inherited [data/](data/) are Project 2 references; [tests/](tests/) contain regressions; [repository audit](docs/repository-audit.md) records source commits. [Requirements](requirements/capstone-requirements.md) are the student-supplied consolidated transcription, not original instructor-issued files.
