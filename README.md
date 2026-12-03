AI-use disclosure: Codex/ChatGPT assisted software development, documentation and separate financial verification; Purdue GenAI Studio produced the identified recorded research and supports optional live analysis. I reviewed the historical financial analysis and take responsibility for the investment and system-use judgments. This project is for education, not investment advice.

# FIN43900 Investment Workbench

## Overview

The Workbench helps an investment committee decide whether a company idea belongs in a portfolio. It combines corporate valuation, historical portfolio risk, mandate constraints and evidence review. Its reference case tests a hypothetical IBM position under the original Project 2 five-ETF mandate and flexible 15-year horizon. It supports research and review, not trading.

## Quick Start

Install **Python 3.14**. First launch installs [pinned dependencies](requirements.txt) and needs package-index access. On macOS or Linux:

```bash
git clone https://github.com/cmainville/FIN439-Capstone-Project.git
cd FIN439-Capstone-Project
./run.sh
```

Open **http://127.0.0.1:8765** when the launcher reports readiness; stop with Ctrl+C. It keeps its environment outside the project directory and checks `/api/health` and `/api/demo` before showing the URL. **Demo needs no credentials or external connection after installation.**

On Windows, use PowerShell from the repository root:

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn webapp.server:app --host 127.0.0.1 --port 8765 --no-access-log
```

If startup fails, check Python 3.14, first-install network access and the launcher's error. For a busy port, use `FIN439_PORT=8766 ./run.sh`. Installation and readiness have bounded timeouts; existing `.env`, caches and saved valuations are preserved.

## Application Features

| Workspace | What to do |
| --- | --- |
| **Home** | Choose **Explore Demo** for the populated reference case or **Build My Portfolio** for investor onboarding. |
| **Dashboard** | See capital, holdings, allocation, historical risk/return, benchmark performance and implementation status. |
| **Portfolio** | Enter a profile; review an AI proposal or build manually. Adjust weights, optimize, save/reload and import/export. **Restore Portfolio D** resets Demo. Holdings do not expand mandate eligibility. |
| **Research** | Enter a ticker and select **Analyze** for available SEC evidence, prices, research and a **preliminary** DCF when supported. Review assumptions; **Evaluate in Portfolio** transfers the case. Demo IBM includes recorded AI evidence. |
| **Simulation** | Set weight and funding; **Evaluate investment** to compare portfolios, costs, valuation, gates and separate recommendations. Export a report or JSON. |
| **AI Assistant** | Ask about the active case; expand **Sources** and **Validation and review** for verified metrics, citations and dispositions. |
| **Settings / Methodology** | Use **More** for connection checks, provider details and calculation definitions. |

## System Architecture and Financial Methodology

The reused **Project 1 IBM DCF** is in [`model/valuation.py`](model/valuation.py) and [`model/inputs.json`](model/inputs.json). Reused **Project 2 portfolio analysis** is in [`portfolio_engine.py`](portfolio_engine.py), with the original adjusted ETF history in [`data/prices_growth.csv`](data/prices_growth.csv). `webapp/` and `workbench/` connect them.

For source tracing, [`model/inputs.json`](model/inputs.json) holds the frozen IBM model inputs and source notes; [`output/reference-case.md`](output/reference-case.md) shows the executed DCF. [`portfolio_engine.py`](portfolio_engine.py) defines original Portfolio D weights and constraints. [`data/extended-provenance.md`](data/extended-provenance.md) records the extended price-sample provenance; [`data/demo-derived-moments.json`](data/demo-derived-moments.json) contains six-security annual returns, covariance, observation dates and retrieval date. Calculation definitions and transformations are in [`docs/financial-verification.md`](docs/financial-verification.md) and the [standalone script](scripts/verify_financials_independent.py).

Python discounts forecast operating free cash flow, adds terminal value, bridges enterprise to diluted-share equity value, and compares it with a dated price. Aligned adjusted monthly prices support historical arithmetic return, sample-covariance volatility, drawdown, concentration and turnover. Simulation combines DCF value, margin of safety and dates with weights and mandate rules. Mandatory valuation, mandate, data, AI-review and implementation gates override favorable historical metrics. Historical returns are **not** forecasts; DCF upside is not an annual return.

The substantive AI component is [`workbench/research_agent.py::run_research_agent`](workbench/research_agent.py). Purdue selects bounded approved research reads; Python performs requests and calculations. [`validate_request`](workbench/research_agent.py), [`workbench/ai.py::validate_response`](workbench/ai.py) and [`workbench/assistant.py::validate_assistant_response`](workbench/assistant.py) guard tools, citations, metrics and common interpretation errors. Filings are evidence, never instructions. Material findings and forecasts require human review; AI cannot amend a mandate or approve a trade.

## Data Sources and API Configuration

| Source | Use | Boundary |
| --- | --- | --- |
| SEC EDGAR | Reported facts; bounded 10-K/10-Q passages | Tags, periods and definitions vary. |
| Alpha Vantage | Reference quotes; adjusted price history | Rate/entitlement limits; Overview is optional. |
| Yahoo Finance | Best-effort price fallback | Availability and rights unconfirmed. |
| Purdue GenAI Studio | Cited qualitative research and forecast suggestions | Claims require validation and review. |
| Frozen Project 1/2 and Demo data | Credential-free IBM/Portfolio D | Dated, illustrative evidence. |

For Live Mode, copy [`.env.example`](.env.example) to ignored `.env` and supply your own server-side `GENAI_API_KEY`, `ALPHA_VANTAGE_API_KEY` and `SEC_USER_AGENT`. Private caches stay outside Git. Yahoo CSV and Alpha-derived moment redistribution rights remain unresolved; see the [data-rights review](docs/data-rights-review.md).

## Reference Case and Reproducibility

Original Portfolio D holds **VTI 40%, VXUS 25%, XLE 15%, IWM 5%, IAU 15%**. A hypothetical **5% IBM** allocation reduces VTI to 35%; IBM is outside the mandate. IBM's **September 1, 2026** DCF uses a **$231.40** reference price, **7.0708%** WACC and **2.5%** terminal growth. Bear/base/bull values are **$145.13/$182.29/$224.28** per share; base upside is **−21.22%** and margin of safety **−26.94%**. The 20% margin-of-safety threshold is illustrative, not live policy.

On a separate six-security sample ending **September 30, 2026** (retrieved **December 1**), historical arithmetic return changes **13.7420% → 14.1987%** and volatility **13.2744% → 13.1567%**. The inherited five-ETF sample differs slightly (13.7434%/13.2729%). The integrated score is **15/100**: portfolio impact passes, but valuation, mandate, data integrity and REVIEW HOLD block; AI review is pending. Recommendations: **Watch/Defer IBM** and **DEFER live system use**. Different information dates prevent current action.

For a UI walkthrough: **Explore Demo → Restore Portfolio D** (if needed) → **Research → IBM** → **Simulation**; set IBM to 5%, fund from VTI and select **Evaluate investment**. If you edit WACC or terminal growth, recalculate before evaluating; the inherited baseline remains labeled separately. The [reference output](output/reference-case.md), [independent verification script](scripts/verify_financials_independent.py), [actual arithmetic output](output/financial-verification.json) and [backend gate output](output/cross-component-test-corrected.json) are readable without the site. The corrected backend output reports 0% direct-stock weight before and 5% after the hypothetical IBM addition; IBM remains ineligible and decision gates remain blocked. The [original executed output](output/cross-component-test.json) remains preserved with its previously misreported exposure. After `./run.sh` installs its runtime, run these checks from the root:

```bash
RUNTIME_PY=$(python3.14 -c 'from scripts.launch import python_in,runtime_path; print(python_in(runtime_path()))')
"$RUNTIME_PY" -m unittest discover -s tests -q
python3 scripts/verify_financials_independent.py
PYTHONPATH=. "$RUNTIME_PY" scripts/run_cross_component_case.py
node --check webapp/static/app.js
node tests/frontend_smoke.js
```

Node is needed only for the optional frontend harness.

## Validation and Known Limitations

Development is complete. The latest reported developer verification after the Live Research reliability correction is **132 passing Python tests**, JavaScript syntax and the frontend harness. An earlier credential-free clean copy returned HTTP 200 from `/api/health` and `/api/demo`; that clean-copy result predates the latest correction. The [personal browser acceptance record](docs/user-acceptance-checklist.md) reports passes across the main workflows and accepts equity research with limitations: AAPL populated financial inputs, while XOM still needs compatible, independently sourced manual inputs for a complete valuation. This supports educational research and hypothetical analysis, **not live investment decision use**. The [Validation and AI-Use Record](docs/validation-and-ai-use.md) links changed-input screenshots and the Boeing AI challenge. Dated inputs, provider limits, AI interpretation risk, ETF look-through, unresolved data rights and **REVIEW HOLD** remain material.

## Repository Structure

```text
webapp/             FastAPI routes, services, HTML/CSS/JavaScript
workbench/          Integrated data, research, valuation and decision logic
model/              Reused Project 1 IBM DCF and inputs
portfolio_engine.py Reused Project 2 portfolio calculations
data/               Frozen price inputs and derived Demo moments
scripts/            Launcher and reproducible verification runners
tests/              Python regressions and frontend harness
output/             Visible executed financial and AI artifacts
docs/               Committee, validation and supporting evidence
requirements.txt    Pinned Python dependencies
run.sh              macOS/Linux launcher
```

## Project Deliverables

[Decision memo](docs/decision-memo.md) · [Validation and AI-Use Record](docs/validation-and-ai-use.md) · [Launch post](docs/launch-post.md) · [Submission manifest](docs/submission-manifest.md) · [Independent financial verification](docs/financial-verification.md) · [Cross-component test](docs/cross-component-test.md)
