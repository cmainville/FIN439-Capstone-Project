AI-use disclosure: Codex/ChatGPT assisted development, independent-code-path verification and drafting; Purdue GenAI Studio produced the identified recorded or Live research. The student reviewed the historical analysis and owns the investment and system-use judgments. Educational use only; not investment advice.

# FIN43900 Investment Workbench

A local FastAPI website for building a portfolio, researching a company, reviewing a DCF, and testing an investment against portfolio risk and mandatory decision gates.

**Final non-video submission status, December 2, 2026:** The student's investment recommendation is **Watch/Defer IBM**; the separate system-use recommendation is **DEFER live investment decisions**. Educational research and hypothetical analysis remain appropriate. The historical IBM/Portfolio D verification, Boeing AI challenge and Locked Changed-Input record are complete and linked from the [required Validation and AI-Use Record](docs/validation-and-ai-use.md). The [decision memo](docs/decision-memo.md), [launch post](docs/launch-post.md), [manifest](docs/submission-manifest.md), [rubric audit](docs/final-rubric-audit.md) and [release record](docs/release-readiness.md) give the current submission position. Data redistribution rights, full personal browser acceptance and final video/access submissions remain outstanding; no current IBM investment or live system use is approved.

## Launch

With Python **3.14** installed, run from this repository's root:

```bash
./run.sh
```

Open **http://127.0.0.1:8765**. The launcher creates and reuses an isolated virtual environment in your local user cache, outside the iCloud-synced project folder. It installs the pinned requirements on first use and prints the URL **only after Uvicorn and both `/api/health` and `/api/demo` are ready**. First-time installation can take several minutes; later launches reuse the environment. A stalled isolated environment is preserved and rebuilt automatically. The old project `.venv`, `.env`, private caches and saved valuations are untouched. Demo needs no credentials or external connection after installation. If port 8765 is occupied, run `FIN439_PORT=8766 ./run.sh`. Stop with Ctrl+C. Dependency installation is bounded to five minutes and server readiness to 45 seconds, with a failure message if either does not complete.

Windows PowerShell manual launch:

```powershell
py -3.14 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn webapp.server:app --host 127.0.0.1 --port 8765 --no-access-log
```

## Use the workbench

Home is the first page in a fresh browser session. **Explore Demo** opens Portfolio D immediately. Its calculated historical return, volatility, drawdown, holdings and benchmark chart are frozen reference results. Research → IBM shows the inherited detailed DCF and **recorded**, dated AI evidence. Simulation can test IBM allocation changes and export a decision report. The original five-ETF mandate and **REVIEW HOLD** remain; the IBM valuation and portfolio sample do not form a current decision-ready case. [Visible executed reference output](output/reference-case.md) is available without running the site.

**Build My Portfolio** opens the short Live investor questionnaire. Enter capital, horizon, objective, risk and ETF/stock preference. Advanced numerical constraints are optional. Purdue chooses two to four candidates from the documented 20-security starter universe; Python fetches only selected histories, validates eligibility and calculates weights. Proposals can be accepted or rejected. Holdings and allocations can be edited, saved locally, imported and exported. The approved eligible universe is separate from holdings; use **Approve eligible universe** for an explicit mandate action. An unapproved security remains available for hypothetical comparison but cannot pass the mandate gate.

Research → ticker → **Analyze** retrieves available SEC facts and disclosure passages, an unadjusted reference quote and adjusted price history. The bounded Purdue agent produces source-ID-grounded findings. Missing report sections and provider failures remain visible. When defensible inputs exist, Python calculates a **preliminary, unapproved** bear/base/bull FCFF valuation and sensitivities. Reopening the same financial snapshot reuses its forecast; **Regenerate forecast** preserves the prior result and displays changes. Review and approve material assumptions before calculating a decision-use DCF. **Evaluate in Portfolio** carries the ticker and reviewed valuation to Simulation. A favorable score cannot override a failed mandate, data, valuation, AI or implementation gate.

The **AI Assistant** is a conversation: ask a question, choose an optional suggested question, or start a new conversation. Recent user questions provide bounded follow-up context; earlier AI answers are never treated as verified facts. The primary answer includes supported findings and Python-formatted metrics. Collapsed **Sources** and **Validation and review** panels retain source IDs, dates, exact responses, rejected claims, evidence export and case-bound human dispositions. An unresolved material finding remains a decision blocker. Manual exact-prompt AI response entry is an advanced fallback. No AI action can approve a trade or change policy.

For Live, copy [.env.example](.env.example) to ignored `.env` and set existing `ALPHA_VANTAGE_API_KEY`, `GENAI_API_KEY` and a descriptive `SEC_USER_AGENT`. Credentials stay server-side; Settings reports configured status and separately tests supported price endpoints. Live services can be rate limited or unavailable; Demo is independent. The prior Streamlit app remains a backup and can use the same isolated launcher environment.

## Financial and evidence boundaries

Adjusted monthly prices support historical simple-return, sample-covariance, volatility, wealth and drawdown estimates; an unadjusted quote is used separately for valuation comparison. DCF upside is not an annual return. Reported SEC facts, constructed estimates and forward assumptions are labeled separately. Financial institutions are excluded from the standardized operating-company DCF. Inherited IBM and Portfolio D calculations are preserved by regression tests. The original IBM/ETF information-vintage mismatch and REVIEW HOLD remain. Rights to redistribute the inherited monthly Yahoo CSVs and Alpha-derived sufficient statistics are **unresolved**; the removed raw Yahoo ZIP remains reachable in Git history. See the [focused rights review](docs/data-rights-review.md). Private provider/AI caches remain ignored.

The inspected original capstone brief and rubric specify seven base requirements and six criteria totaling 400 points; the later submission architecture establishes Markdown and the 14-row capstone manifest. The exact load-bearing AI component is [workbench/research_agent.py](workbench/research_agent.py), function `run_research_agent`; Python validates tool requests and source-cited findings. The [rubric audit](docs/final-rubric-audit.md), [requirements tracker](docs/requirements-tracker.md) and [student acceptance checklist](docs/user-acceptance-checklist.md) explain evidence and remaining limits. The deadline and final instructional-team access details must be verified in Brightspace.

Repository map: `webapp/` contains the FastAPI site; `model/` retains the detailed IBM DCF; `portfolio_engine.py` retains Project 2 calculations; `workbench/` contains data, research, portfolio and decision-gate logic; `data/` holds frozen inputs; `output/` holds visible executed results; and `docs/` holds the submission record.

## Developer checks

```bash
"$(python3.14 -c 'from scripts.launch import python_in,runtime_path; print(python_in(runtime_path()))')" -m unittest discover -s tests -q
node --check webapp/static/app.js
node tests/frontend_smoke.js
```

The older `.venv` may stall under iCloud; it is intentionally not used by `./run.sh`. Node is needed only for the lightweight frontend harness. These checks and the local FastAPI endpoint tests in [release readiness](docs/release-readiness.md) are **not** personal browser acceptance. The student must complete the checklist and separate academic requirements before claiming release or submission readiness.
