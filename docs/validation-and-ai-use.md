# Validation and AI use — Phase 01 working record

The [student-supplied consolidated requirements](../requirements/capstone-requirements.md) govern development. Original instructor files, deadline, and manifest-template order were not independently inspected. Phase 01 implements deterministic engines, not the full capstone application or final investment judgment.

## Completed checks

On 2026-11-30, Codex read source commits `39dca7350a321e8d98c057d10888d3657193324c` (IBM Project 1) and `762b00c14cb777e5845f84f5dbe9e578f681ec08` (Project 2) from temporary clones. Project 1's 35 tests and Project 2's 43 tests passed. The direct IBM valuation import initially failed because `ibm_phase3_model` was not on the Python import path; `PYTHONPATH=model` allowed a successful replay. Project 2 emitted Streamlit bare-mode warnings but no test failure. Reproduced numerical outputs and exact commands are in [repository-audit.md](repository-audit.md). These tests do not validate a capstone integration.

## Pending validation

- Original instructor files, deadline, and any later ruling: **PENDING**; the current governing file is the student's consolidated transcription.
- Clean installation, live UI run, source data refresh/point-in-time checks, IBM monthly data, ETF issuer overlap, and Purdue GenAI Studio access: **PENDING**.
- Material DCF-to-portfolio gate, zero-sleeve identity, same-sample arithmetic, mandate/hold, date/price contradiction, and independent standard DCF fixture: **TESTED with synthetic or frozen reference inputs**. These are not a current actionable IBM case.
- Real-data common-date integration, external valuation-input verification, AI citation checks/adversarial outputs and human AI-output challenge: **PENDING**.
- Student-authored AI-off Locked Changed-Input prediction and immutable pre-run record: **PENDING**. Codex has not written or simulated that prediction.

## AI disclosure and boundaries

Codex assisted the Phase 00 audit, code inspection, test execution, architecture proposal, requirements transcription, and drafting. The exact Codex model/version exposed to the student in this session is **not independently verified here**; record it from the product interface before final submission. No Purdue GenAI Studio call was made. No AI output is accepted as a source of market facts, a valuation input, a mandate amendment, or the student's investment decision. Material future AI claims require source and calculation checks plus an explicit student disposition in this record. The student's AI-off Locked Changed-Input prediction and execution remain wholly pending. Never store API keys or credentials in the repository.

## Phase 01 execution — 2026-11-30

Source code copied without modifying either original repository: IBM `model/` and its 35 regression tests from commit `39dca7350a321e8d98c057d10888d3657193324c`; Project 2 `portfolio_engine.py`, price snapshots/provenance, analytics helpers, and 19 non-UI regression tests from `762b00c14cb777e5845f84f5dbe9e578f681ec08`. The IBM `model/valuation.py` import was repaired to work both as a package and under original standalone tests. Project 2's grid optimizer, mandate and `REVIEW HOLD` logic were copied unchanged. Its remaining UI/policy/sensitivity tests were run in the original temporary source snapshot during Phase 00 (43 passed); they were not migrated because the Phase 02 UI is not built.

The copied Project 2 CSVs match their source snapshot bytes: `prices_growth.csv` SHA-256 `9b8d269bddae60e67548ae9f68f71429a4eab001b67cb7efb03e14082cd2609d`; `prices_growth_extended.csv` SHA-256 `d011f64fddc6c3d68ce6301a655375563875fc7272b3e28f76f37d9092b93c34`. `.gitattributes` preserves their line endings across checkouts.

Command: `PYTHONPATH=/tmp/fin439-phase01-deps python3 -m unittest discover -s tests -q` (temporary installed SciPy environment: NumPy 2.5.5, pandas 3.0.6, SciPy 1.18.1). **63 tests passed**: 35 IBM, 19 Project 2 engine/data, 9 new `tests/test_workbench.py`. The first copied-suite run had one import error because `scripts/high_risk_diagnostics.py` had not been copied; after adding the original helper, the 63-test run passed. No model calculation was changed to hide the failure.

A direct `python3 -c 'from workbench.reference import ...'` without the temporary dependency path failed with `ModuleNotFoundError: scipy`; this is expected until `requirements.txt` is installed. The same reference command with `PYTHONPATH=/tmp/fin439-phase01-deps` reproduced IBM $145.13/$182.29/$224.28, D return 0.137434, D volatility 0.132729, and `REVIEW HOLD`. A clean install from `requirements.txt` remains **PENDING**.

Independent fixtures check monthly arithmetic returns/sample covariance, constrained optimization and infeasibility, a two-year FCFF DCF derived directly from $15 annual FCFF, invalid weights/data/currency/DCF assumptions, scenario ordering, funded-trade turnover/cost, valuation-threshold movement, favorable-valuation/stock-cap contradiction, stale valuation date, reference-price mismatch, AI-review pending gate, zero-allocation identity, and preserved IBM/Portfolio D figures. Synthetic `ai_review_status="accepted"` is a **unit-test gate input only**, not evidence of an actual AI call or accepted finding.

**Decision limits:** The IBM DCF is dated 2026-09-01; Project 2 ETF observations end 2026-09-30 and the snapshot was retrieved 2026-10-22. No aligned IBM monthly price series, refreshed DCF, verified common analysis date, student-approved IBM mandate amendment, annual IBM return estimate, or accepted AI finding exists. Therefore the integrated IBM example cannot be called decision-ready. The custom DCF requires manual inputs and a source note but does not independently verify those sources; Phase 02 data/provenance controls and Phase 03 clean-run validation remain necessary.
