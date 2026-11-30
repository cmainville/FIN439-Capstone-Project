# Requirements tracker — Phase 01

Governing source: [student-supplied consolidated transcription](../requirements/capstone-requirements.md), not an original instructor-issued file. **Implemented** means code exists; **tested** means the cited automated check passed; neither means the full capstone criterion is satisfied or rubric points earned. The original Project 2 mandate and `REVIEW HOLD` remain in force in example mode.

## Seven mandatory requirements

| ID | Deliverable | Acceptance check and evidence | Current status |
| --- | --- | --- | --- |
| B1 Working app | Streamlit example/custom workflows, README, dependencies | New-user install, launch, operate and reproduce visible output | **Planned Phase 02**; deterministic engines only |
| B2 Material integration/reuse | Copied IBM `model/` and Project 2 `portfolio_engine.py`; general `workbench/portfolio.py`, `dcf.py`, `decision.py` | `tests/test_workbench.py`: DCF margin-of-safety changes fundamental eligibility; original IBM/D values reproduce; zero/5/10 IBM weight scenarios | **Implemented and tested as engine logic**; actionable IBM data/policy pending |
| B3 Load-bearing GenAI | Shared `workbench/ai_contract.py`, future Purdue API and manual fallback | Actual in-app call, guarded output, student-challenged/corrected case and logged prompt/model | **Interface only**; no call or response |
| B4 Locked Changed-Input Record | Student AI-off prediction/pre-run commit, AI-off run, full reconciliation | Verify commit predates execution and all required fields/decision effects | **Reserved for Phase 03; untouched** |
| B5 Cross-component test | Date/price contradiction and favorable DCF vs stock-cap breach | `tests/test_workbench.py` integration gate tests reject decision-ready status | **Implemented and tested with synthetic fixtures** |
| B6 Two-part recommendation | Decision view and memo: investment action plus system-use action, limits/triggers | Verify both committee asks match executed results and Video 3 | **Gate posture only**; final judgments pending |
| B7 Opening disclosures | README, memo, launch post, three videos | Check first text/spoken lines for actual AI tools/purpose, student ownership and education/not advice | **Planned**; student-owned statements not drafted |

## Rubric — full-credit target, 400 points

| Criterion | Points | Deliverable and acceptance evidence | Status |
| --- | ---: | --- | --- |
| Problem definition and decision usefulness | 60 | Mandate model in `workbench/portfolio.py`; future README/memo/Decision view identify user, horizon, action, constraints, research/AI boundary and two asks | **Partial engine**; decision artifacts pending |
| Data integrity and traceability | 60 | `PriceHistory` rejects gaps/invalid prices; copied frozen CSV/provenance and IBM input ledger; future per-input source/date/definition/revision/licensing/privacy table | **Partial and tested**; custom input sources and common date not independently verified |
| Financial soundness and judgment | 80 | Original IBM model plus standardized `workbench/dcf.py`; portfolio convention, mandate, scenario and trade gates; independent DCF fixture, source regressions | **Engines tested**; annual IBM return, current valuation and committee judgment pending |
| Technical execution and usability | 60 | `requirements.txt`, modular Python engines; future Streamlit UI, README, credential/error flows and clean run | **Engine only**; no app or cold run |
| Validation, sensitivity and reproducibility | 100 | 63 capstone tests (35 IBM, 19 Project 2 engine/data, 9 new); [validation record](validation-and-ai-use.md); future locked record, AI challenge, clean UI run | **Partial tests passed**; major student/AI evidence pending |
| Professional communication | 40 | [architecture](architecture-proposal.md) and roadmap; future README, memo, 14-row manifest, launch post, three distinct videos/transcripts | **Planning only** |
| **Total** | **400** | Full-credit objective; no point estimate assigned | **Not yet satisfied** |

## Submission and ruling check

| Surface | Acceptance evidence | Status |
| --- | --- | --- |
| Accessible repository, source, environment file, README, conditional empty `.env.example` | GitHub/clean-install check; no secrets | Source/dependencies present; rest planned |
| Visible executed output; absence may cap score at 50% | Material inputs, as-of date and actual result readable without running code | Planned Phase 02/04 |
| Markdown memo, validation record, ~800-word launch post; Brightspace copies | Content-equivalent repository and attached files; publication optional/ungraded | Validation working record exists; others planned |
| Videos 1/2/3 ≤6/10/8 min, webcam or accommodation, captions and corrected transcripts | Distinct content, Video 3 live app opening, Public/Unlisted accessible URLs | Planned; student recording required |
| 14-row manifest including research-evolution N/A and exact AI file/function/evidence | GitHub links, video IDs/titles/durations/timestamp index, access confirmation | Planned; row order pending original template check |
| Latest ruling: no Edition A/B submission; Markdown, not PDF | N/A manifest row and Markdown attachments | Governing requirement recorded; final package pending |

The student's requirements transcription governs development. Original instructor files, due date, and manifest template were not independently inspected. No capstone requirement is claimed fully satisfied merely because a deterministic Phase 01 engine passes tests.
