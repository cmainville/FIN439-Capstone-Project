# Requirements tracker — Phase 00.1

**Governing reference:** [consolidated capstone requirements](../requirements/capstone-requirements.md), transcribed from the student's 2026-11-30 instruction, **not an original instructor file**. Requirement text and 400-point values are recorded; original-source comparison, deadline, and any later ruling remain pending. **Status below describes delivered evidence, not whether a requirement was transcribed.** `Planned` means no capstone implementation/test evidence yet. Phase 00 only verified the two source projects (see [audit](repository-audit.md)).

## Seven base requirements

| ID | Deliverable | Acceptance test | Evidence location | Status |
| --- | --- | --- | --- | --- |
| B1 Working app | Python/Streamlit app, dependencies, README | Stranger installs, launches, operates, reproduces visible result | Future README, app, cold-run record | Planned |
| B2 Material integration/reuse | Project 1 DCF value range and dated price passed to Project 2 portfolio decision gate; reuse inventory | Gate output changes on a justified DCF input change; zero-IBM identity; source model replay | [architecture](architecture-proposal.md), future code/tests, README reuse map | Design proposed; implementation pending |
| B3 Load-bearing GenAI | Purdue GenAI Studio source-grounded challenge call; guarded output; exact-prompt manual fallback | AI finds a source-prose issue not encoded in deterministic rules; unsupported citation/numeric claim blocked; student records one challenged/corrected case | Future AI function, prompt log, [validation record](validation-and-ai-use.md), manifest row 14 | Planned; access and actual output pending |
| B4 Locked record | Student's AI-off prediction, pre-run GitHub commit, AI-off execution, full before/after record | Verify commit predates run and every required input, unit, direction, decision effect and reconciliation field | Future locked record in validation file plus commit SHA | **Student action pending; no prediction generated** |
| B5 Cross-component test | Conflicting price/as-of ID or failed shared input at valuation gate | Reject valuation-supported recommendation; preserve D and `REVIEW HOLD` | Future integration test and validation record | Planned |
| B6 Two-part recommendation | Decision view and `docs/decision-memo.md` | Investment action **and** approve/revise/defer/reject system; conditions, limits, reversal triggers, committee ask agree | Future app, memo, visible output, Video 3 | Planned |
| B7 Opening disclosures | README, memo, launch-post draft, Videos 1–3 | Inspect first lines/spoken opening for AI tool/purpose, student ownership, education/not advice | Future six surfaces and transcripts | Planned |

## Six rubric criteria — 400 points

| Criterion | Points | Concrete deliverable | Acceptance test | Evidence location | Status |
| --- | ---: | --- | --- | --- | --- |
| Problem definition and decision usefulness | 60 | README, memo, app Decision view, Video 3 | Intended user, action, horizon, constraints, two committee asks, AI/research boundary, material decision effect | Future README/memo/output/transcript | Planned |
| Data integrity and traceability | 60 | Frozen input/provenance table and source IDs | Each material value has source, definition, observation/retrieval/decision date and lineage; check revisions, exclusions, licensing/privacy | Future data notes, input files, validation record | Planned |
| Financial soundness and judgment | 80 | DCF range + bridge; D and hypothetical D+IBM risk/mandate cases; memo | Independent conventions/units checks; same-window comparisons; DCF upside kept separate from annual return; limits and reversal triggers alter action | Future engines, decision output, memo, tests | Planned; source-engine replay only |
| Technical execution and usability | 60 | Small Streamlit app, README, environment file, `.env.example` | Clean install/run; error/credential handling; reproducible visible output and clear flow | Future app/README/cold-run evidence | Planned |
| Validation, sensitivity and reproducibility | 100 | Independent tests, sensitivities, locked record, cross-component test, AI challenge | Known answers; student pre-run prediction/commit and AI-off result; high-risk failures; AI correction; clean run; decision effects | Future tests, [validation record](validation-and-ai-use.md), source commit | Planned; 35+43 source tests passed, capstone tests pending |
| Professional communication | 40 | README, memo, 14-row manifest, launch post, three videos/transcripts | Accurate, concise, mutually consistent; distinct videos, access, corrected captions, timestamp evidence | Future submission package | Planned |
| **Total** | **400** | Full credit target | Row-by-row final audit | Future Phase 09 | Not yet satisfied |

Performance-level scores by criterion are in the [governing reference](../requirements/capstone-requirements.md). Overall Decision-ready starts at 360; that is below the **400/400** target.

## Submission and latest rulings

| Required surface or ruling | Acceptance evidence | Status |
| --- | --- | --- |
| Repository, Python source, environment file, README, conditional empty `.env.example` | Accessible GitHub links; clean run; no committed secrets | Planned |
| Visible executed output (50% cap risk if absent) | Included artifact shows material inputs, as-of date and actual result without execution | Planned; mandatory |
| `docs/decision-memo.md`, `docs/validation-and-ai-use.md`, `docs/launch-post.md` (~800 words) | Markdown copies match Brightspace attachments; publication optional/ungraded | Planned |
| Videos 1/2/3 ≤6/10/8 minutes and corrected transcripts | Distinct content per reference; Video 3 opens live; webcam or accommodation, captions, accessible Public/Unlisted links | Planned; student recording required |
| 14-row manifest | Correct row locations, N/A research evolution, optional deployment, exact AI file/function/evidence, video IDs/titles/durations/timestamps, access confirmation | Planned; row order subject to later template verification |
| Latest ruling: no Edition A/B submission; written work Markdown, not PDF | Manifest row 2 N/A; no PDF substitute | Requirement transcribed; submission pending |
| Individual ownership and AI disclosures | Student-created locked prediction, video presence, opening statements, AI log/dispositions | Planned; student actions required |

**Open verification:** The student's transcription governs development; original instructor documents and manifest template are not present in this repository. Do not claim external-authenticity verification, deadline verification, implementation, student approval, or rubric points earned.
