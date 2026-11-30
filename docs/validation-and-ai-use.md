# Validation and AI use — Phase 00.1 working record

The [student-supplied consolidated requirements](../requirements/capstone-requirements.md) now govern planning. This transcribes the seven base requirements, six rubric criteria totaling 400 points, video/submission rules, and latest stated Edition A/B and Markdown rulings. Original instructor files, deadline, and manifest-template order were not independently inspected. This is **requirements capture**, not evidence that the capstone app satisfies them.

## Completed checks

On 2026-11-30, Codex read source commits `39dca7350a321e8d98c057d10888d3657193324c` (IBM Project 1) and `762b00c14cb777e5845f84f5dbe9e578f681ec08` (Project 2) from temporary clones. Project 1's 35 tests and Project 2's 43 tests passed. The direct IBM valuation import initially failed because `ibm_phase3_model` was not on the Python import path; `PYTHONPATH=model` allowed a successful replay. Project 2 emitted Streamlit bare-mode warnings but no test failure. Reproduced numerical outputs and exact commands are in [repository-audit.md](repository-audit.md). These tests do not validate a capstone integration.

## Pending validation

- Original instructor files, deadline, and any later ruling: **PENDING**; the current governing file is the student's consolidated transcription.
- Clean installation, live UI run, source data refresh/point-in-time checks, IBM monthly data, ETF issuer overlap, and Purdue GenAI Studio access: **PENDING**.
- Independent integration arithmetic, material DCF-to-portfolio gate change, zero-IBM identity, mandate/hold preservation, cross-component contradiction, stale-date rejection, DCF/return separation, AI citation checks and adversarial outputs: **PENDING**.
- Student-authored AI-off Locked Changed-Input prediction and immutable pre-run record: **PENDING**. Codex has not written or simulated that prediction.

## AI disclosure and boundaries

Codex assisted the Phase 00 audit, code inspection, test execution, architecture proposal, requirements transcription, and drafting. The exact Codex model/version exposed to the student in this session is **not independently verified here**; record it from the product interface before final submission. No Purdue GenAI Studio call was made. No AI output is accepted as a source of market facts, a valuation input, a mandate amendment, or the student's investment decision. Material future AI claims require source and calculation checks plus an explicit student disposition in this record. The student's AI-off Locked Changed-Input prediction and execution remain wholly pending. Never store API keys or credentials in the repository.
