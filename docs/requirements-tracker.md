# Requirements tracker — Phase 02

Governing source: [student-supplied consolidated transcription](../requirements/capstone-requirements.md), not an original instructor-issued file. **Implemented** means code exists; **tested** means the cited automated check passed; neither means the full capstone criterion is satisfied or rubric points earned. The original Project 2 mandate and `REVIEW HOLD` remain in force in example mode.

## Seven mandatory requirements

| ID | Deliverable | Acceptance check and evidence | Current status |
| --- | --- | --- | --- |
| B1 Working app | `app.py`, `README.md`, pinned `requirements.txt`, `.env.example`, `output/reference-case.md` | Clean local venv install; 7 screens plus Data/Methodology via AppTest; local server HTTP 200; frozen output regeneration | **Implemented and locally tested**; independent new-user reproduction pending |
| B2 Material integration/reuse | Copied IBM `model/` and Project 2 `portfolio_engine.py`; general `workbench/portfolio.py`, `dcf.py`, `decision.py` | `tests/test_workbench.py`: DCF margin-of-safety changes fundamental eligibility; original IBM/D values reproduce; zero/5/10 IBM weight scenarios | **Implemented and tested as engine logic**; actionable IBM data/policy pending |
| B3 Load-bearing GenAI | `workbench/ai.py:call_purdue`, `validate_response`, `process_response`; app research panel, exact-prompt manual fallback, human dispositions | Mocked malformed/source/number/API-failure/manual checks in `tests/test_phase02.py`; actual in-app response and student-challenged case | **Implemented and fixture-tested**; no credential, real API response or human challenge yet |
| B4 Locked Changed-Input Record | Student AI-off prediction/pre-run commit, AI-off run, full reconciliation | Verify commit predates execution and all required fields/decision effects | **Reserved for Phase 03; untouched** |
| B5 Cross-component test | Date/price contradiction and favorable DCF vs stock-cap breach | `tests/test_workbench.py` integration gate tests reject decision-ready status | **Implemented and tested with synthetic fixtures** |
| B6 Two-part recommendation | `app.py` Decision Report/export; future student-authored `docs/decision-memo.md` | Verify investment action, system-use recommendation, conditions/triggers/committee ask against actual results and Video 3 | **UI fields/gates implemented**; final student judgments pending |
| B7 Opening disclosures | README, future memo, launch post, three videos | Check first text/spoken lines for actual AI tools/purpose, student ownership and education/not advice | **README opening implemented with pending ownership verification**; other surfaces pending |

## Rubric — full-credit target, 400 points

| Criterion | Points | Deliverable and acceptance evidence | Status |
| --- | ---: | --- | --- |
| Problem definition and decision usefulness | 60 | README and app mandate/decision workflow identify analyst, objective, horizon, constraints, AI boundary and two asks; final memo/action | **UI and README implemented**; final committee recommendation pending |
| Data integrity and traceability | 60 | `PriceHistory`, `workbench/data.py`, frozen CSV/provenance, SEC fact dates/units, live alignment reductions, app Methodology; source/availability/permissions review | **Validation code and UI tested**; live Yahoo failed, SEC requires student contact, common IBM date and independent fact checks pending |
| Financial soundness and judgment | 80 | Original IBM model and editable bounded overrides; standardized DCF; portfolio and trade gates; independent numerical fixture and regressions | **Engines/UI tested**; current aligned IBM valuation, annual IBM estimate and final judgment pending |
| Technical execution and usability | 60 | Pinned requirements, 7-screen Streamlit app, README, missing-key/manual/error handling, local clean venv and HTTP 200 | **Implemented and locally tested**; outside-machine user run and visual accessibility review pending |
| Validation, sensitivity and reproducibility | 100 | 75 passing tests (63 prior + 12 Phase 02), [validation record](validation-and-ai-use.md), visible frozen output; future locked record, real AI challenge, common-date tie-out | **Partial**; high-stakes student and live-data evidence pending |
| Professional communication | 40 | README, app/report export, architecture/roadmap; future memo, 14-row manifest, launch post, three distinct videos/transcripts | **Partial**; final submission artifacts pending |
| **Total** | **400** | Full-credit objective; no point estimate assigned | **Not yet satisfied** |

## Submission and ruling check

| Surface | Acceptance evidence | Status |
| --- | --- | --- |
| Accessible repository, source, environment file, README, conditional empty `.env.example` | GitHub/clean-install check; no secrets | Local package exists; GitHub push/access and outside-machine run to verify |
| Visible executed output; absence may cap score at 50% | Material inputs, as-of date and actual result readable without running code | `output/reference-case.md` generated from actual frozen engines; actionable combined case still blocked |
| Markdown memo, validation record, ~800-word launch post; Brightspace copies | Content-equivalent repository and attached files; publication optional/ungraded | Validation working record exists; others planned |
| Videos 1/2/3 ≤6/10/8 min, webcam or accommodation, captions and corrected transcripts | Distinct content, Video 3 live app opening, Public/Unlisted accessible URLs | Planned; student recording required |
| 14-row manifest including research-evolution N/A and exact AI file/function/evidence | GitHub links, video IDs/titles/durations/timestamp index, access confirmation | Planned; row order pending original template check |
| Latest ruling: no Edition A/B submission; Markdown, not PDF | N/A manifest row and Markdown attachments | Governing requirement recorded; final package pending |

The student's requirements transcription governs development. Original instructor files, due date, and manifest template were not independently inspected. No capstone requirement is claimed fully satisfied merely because a deterministic Phase 01 engine passes tests.
