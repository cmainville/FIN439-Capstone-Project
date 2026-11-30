AI tools and purposes: Codex assisted code development, documentation and test execution. Purdue GenAI Studio is integrated for optional, source-checked portfolio and corporate research; no successful live Purdue response is claimed here. The student owns the analysis and investment/system-use decisions; final judgments remain pending independent review and explicit record. This is educational analysis, not investment advice.

# FIN43900 Investment Decision Workbench

A Python/Streamlit app for an investment committee analyst. It combines corporate FCFF valuation, portfolio risk and mandate checks, funded trade simulation, and guarded qualitative AI research. The primary graded reference is IBM and Portfolio D; custom mode supports other eligible stocks and ETFs when complete financial inputs are available. The app produces **calculated review posture**, while the student owns the final investment action and whether the committee should approve, revise, defer or reject the system for decision use.

## Install and launch

Python **3.14** is the tested local version. From a fresh clone:

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Open the local URL printed by Streamlit (normally `http://localhost:8501`). On Windows, activate with `.venv\Scripts\activate` and use `python` for the commands. Example mode and all deterministic calculations need no credentials. If `python3.14` is unavailable, install Python 3.14; dependency pins were verified with that version. Do not commit `.venv` or credentials.

For Purdue GenAI Studio, request an API key in account settings and set `GENAI_API_KEY` in your shell. For example, create a local `.env` from [.env.example](.env.example), enter your own values, then on macOS/Linux run `set -a; source .env; set +a` before launch. The app reads the environment directly. Discover an account-available model in the AI panel. Current official [Purdue API documentation](https://docs.rcac.purdue.edu/services/genai/api/) specifies `https://genai.rcac.purdue.edu/api/chat/completions`, Bearer key authentication and a models endpoint. The older URL in the assignment brief now returns 404. `SEC_USER_AGENT` must contain your descriptive name and real contact email to enable optional SEC requests. Leave variables empty for offline use.

## Use the app

1. In **Example**, inspect frozen IBM and Portfolio D outputs. The original five-ETF mandate and **REVIEW HOLD** remain in force. The September 1 IBM DCF and September 30 ETF price cutoff are inherited references with different dates. A direct IBM position is a hypothetical amendment. In Investment Simulator, optional live aligned IBM/ETF prices support illustrative 0%, 5%, 10% weights funded from VTI; this does not refresh the DCF or clear the hold.
2. In **Custom**, set the mandate, including eligible tickers and explicit caps. Upload a CSV with `Date` and one adjusted-price column per security (at least 13 consecutive complete months), or request Yahoo adjusted prices. Save manual weights totaling exactly 100%, or inspect and elect a constrained minimum-volatility alternative.
3. Review annual arithmetic historical return, volatility, monthly wealth/drawdown, benchmark, correlations, concentration, stress and compliance. These estimates are **historical**, not forward forecasts. Monthly wealth is a constant-weight historical reconstruction, not an out-of-sample backtest.
4. In Equity Research, inspect IBM's detailed model or enter sourced operating-company inputs for a standardized FCFF DCF. Edit assumptions and review bear/base/bull values, cash-flow bridge and WACC/terminal sensitivity. The standard DCF rejects unsupported businesses such as financial institutions. Optional SEC companyfacts show dated reported facts; they do not auto-fill assumptions.
5. Paste a dated disclosure excerpt for AI fundamental review. An API response or manual fallback must use the **exact displayed prompt**. Paste the actual JSON response in the manual field; the same structural, excerpt and numerical-claim validation runs. Review each material finding and record accepted, qualified, corrected or rejected status with a reason where applicable. An unavailable or unresolved required AI review blocks decision-ready status.
6. Simulate a funded allocation change, inspect all deterministic gates, then export the Markdown report and financial JSON. Record your own action, system-use assessment, risks, reversal triggers and committee ask after review. Export the AI prompt/response record if AI was used.

## Financial and data conventions

- Portfolio prices are adjusted closes in a declared single currency. Securities and benchmark use common monthly observations; no gap filling. Live Yahoo data are secondary, revisable and not point-in-time. The screen discloses sample reductions after alignment.
- Annual return is the **arithmetic mean of monthly simple returns ×12**; covariance is sample monthly covariance ×12. Volatility comes from that covariance. DCF upside and margin of safety are **not annual expected returns**. Direct stock weight excludes unverified ETF issuer look-through.
- Custom operating-company DCF uses year-end FCFF, explicit WACC/terminal growth, cash above an operating reserve, debt, other claims and diluted shares. Monetary and share units must match. SEC [companyfacts](https://www.sec.gov/search-filings/edgar-application-programming-interfaces) expose reported facts, filing dates and units; analyst selection and assumptions remain manual. Project 1 IBM uses its separate detailed three-statement logic.
- Decision gates require data/date integrity, valuation eligibility when a direct stock is proposed, mandate compliance, portfolio impact, no implementation hold, and reviewed AI evidence. A favorable valuation cannot override another failure. The frozen integrated IBM case is **not decision-ready** because its dates differ, IBM has no frozen aligned price series, direct IBM needs a mandate amendment, REVIEW HOLD persists, and AI research is pending.
- Live [Yahoo/yfinance](https://github.com/ranaroussi/yfinance) downloads are cached in the local session and not committed by the app. The redistribution status of inherited Yahoo snapshots still needs final review against provider terms. Public SEC facts are retrieved only when requested. Text submitted to Purdue AI leaves the local app; paste only material you are permitted to share. The app has no database or user accounts; uploaded files and AI records remain in the Streamlit session unless you export them.

## Reproduce visible output and tests

```bash
python -m scripts.build_reference_output
python -m unittest discover -s tests -q
```

The committed [executed reference output](output/reference-case.md) shows material inputs, dates and actual IBM/Portfolio D results without launching the app. No successful Purdue API call or student-owned changed-input exercise is represented by that file. The tests include original Project 1/2 numerical regressions and Phase 01/02 controls. Live data and credentials are optional and may fail independently of offline reproduction.

## Repository map

| Location | Purpose |
| --- | --- |
| [app.py](app.py) | Streamlit screens, session state and exports |
| [workbench/](workbench/) | Portfolio, DCF, decision, AI and data modules |
| [model/](model/) | Reused Project 1 IBM integrated model and frozen inputs |
| [portfolio_engine.py](portfolio_engine.py), [data/](data/) | Reused Project 2 five-ETF engine and frozen price snapshots |
| [tests/](tests/) | Numerical, integration, data, AI and UI tests |
| [docs/repository-audit.md](docs/repository-audit.md) | Source commits, copied components, actual earlier reproduction |
| [docs/validation-and-ai-use.md](docs/validation-and-ai-use.md) | Test evidence, AI boundaries and pending student validation |
| [requirements/capstone-requirements.md](requirements/capstone-requirements.md) | Student-supplied consolidated assignment transcription |

Known limits: the example joint case lacks a verified common actionable date; the Phase 02 six-security live Yahoo attempt returned no VTI history, so no aligned IBM dataset is claimed; live prices can be revised; SEC fact tags and periods require analyst interpretation; custom source notes and stock/ETF classifications are user-provided; no ETF issuer look-through; no actual Purdue response or student challenge yet; no clean external-machine reproduction or student-authored Locked Changed-Input Record yet. See the [requirements tracker](docs/requirements-tracker.md) for open submission evidence.
