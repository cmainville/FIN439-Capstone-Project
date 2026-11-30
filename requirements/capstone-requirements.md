# Capstone requirements — consolidated transcription

**Status and authority:** This is a consolidated transcription of the instructor assignment requirements supplied by the student in the 2026-11-30 Phase 00.1 conversation. It is **not an original instructor-issued document**. Use it as the governing development reference. If an original assignment page, rubric, manifest template, or later instructor ruling becomes available and conflicts with this transcription, verify the source and record the controlling ruling before changing the plan. The deadline and any undisclosed access details remain unverified.

## Objective and decision

Build an integrated financial analysis system as a lead investment analyst advising an investment committee. Recommend **(1) an investment action with conditions and reversal triggers** and **(2) approval, revision, deferral, or rejection of the system for decision use**. Target 400/400 with a simple, accurate, usable, reproducible design.

## Seven mandatory base requirements

1. **Working application:** A new user can install, launch, and operate the Python web app from the README without assistance.
2. **Integration:** At least one corporate finance component and one investment management component exchange at least one **material financial input**. Reuse and repair prior project code, disclose reuse, and do not build an unrelated third system.
3. **Generative AI:** At least one load-bearing call inside the system performs substantive work deterministic code cannot do alone. Guard its output and document one student-challenged or corrected case. Use [Purdue GenAI Studio's free API](https://www.rcac.purdue.edu/knowledge/genaistudio/api). If the API fails, preserve the exact prompt, pasted response, and validation under the documented manual protocol; the scoring standard is unchanged.
4. **Locked Changed-Input Record:** The student independently writes an AI-off prediction and commits it to GitHub **before** the AI-off run. Record exact input, old/new values and units, predicted output direction and decision effect, actual results and decision effect, and reconciliation. AI must not generate the prediction or fabricate evidence.
5. **Cross-component test:** Test a contradiction between the corporate and investment components or failure of a shared input.
6. **Two-part recommendation:** State the investment action and system-approval recommendation, what the system cannot establish, and reversal triggers.
7. **Opening disclosures:** README, decision memo, launch-post draft, and each of three videos open with statements naming AI tools and purposes, affirming student ownership of analysis and decision, and saying the work is educational, not investment advice.

## Official 400-point analytic rubric

| Criterion | Points | Full-credit evidence standard |
| --- | ---: | --- |
| Problem definition and decision usefulness | 60 | Intended user, action, horizon, constraints, committee ask, research/AI boundary, and material decision use. |
| Data integrity and traceability | 60 | Each material input has source, as-of date, definition, and lineage; transformations, exclusions, assumptions, revisions, licensing, privacy, and observation/retrieval/decision dates are addressed. |
| Financial soundness and judgment | 80 | Correct conventions, units, valuation bridges, benchmarks, constraints and scenarios; defensible ranges/action; risks, assumptions, reversal triggers, and coherent integration. |
| Technical execution and usability | 60 | New-user reproduction; coherent architecture/data flow; safe errors, dependencies, credentials and outputs; working, understandable app. |
| Validation, sensitivity and reproducibility | 100 | Independent known answers; complete human-authored Locked Changed-Input Record with predicted/actual decision effects; robustness and failure tests, cross-component test, AI challenge/validation, clean run, high-risk focus, and decision-relevant limitations. |
| Professional communication | 40 | Accurate, concise, consistent, accessible README, memo, manifest, transcripts and three distinct videos appropriate to the audience. |
| **Total** | **400** | Full credit across all six criteria is the goal. |

| Criterion | Decision-ready | Strong | Developing | Minimal | Absent |
| --- | ---: | ---: | ---: | ---: | ---: |
| Problem definition | 60 | 51 | 42 | 24 | 0 |
| Data integrity | 60 | 51 | 42 | 24 | 0 |
| Financial soundness | 80 | 68 | 56 | 32 | 0 |
| Technical execution | 60 | 51 | 42 | 24 | 0 |
| Validation | 100 | 85 | 70 | 40 | 0 |
| Communication | 40 | 34 | 28 | 16 | 0 |

Overall thresholds: Decision-ready **360**, Strong **340**, Developing **280**, Minimal **160**, Absent/unusable **0**. Aim for full criterion scores, not merely the Decision-ready threshold. Edition A and B are retained privately for comparison; neither is submitted under the latest ruling.

## Submission package and format

Submit an accessible GitHub repository with runnable Python source, dependency/environment file, README (installation, map, data sources, intended user, decision, limits), empty-variable `.env.example` when credentials are needed, and **visible executed output** showing inputs, as-of date, and actual results without running the app. Missing visible output can cap the total score at **50%**. Each student supplies individual submission and ownership evidence. Never commit credentials.

Repository and Brightspace must contain content-equivalent copies of required Markdown: `docs/decision-memo.md`, `docs/validation-and-ai-use.md`, and `docs/launch-post.md` (about 800 words, Substack-ready; publication optional and ungraded). Include corrected `docs/transcript-video-1.txt`, `docs/transcript-video-2.txt`, `docs/transcript-video-3.txt`, plus a submission manifest. Written submissions use **Markdown, not PDF**. Neither Edition A nor B is submitted.

## Videos

| Video | Maximum | Distinct required content |
| --- | ---: | --- |
| 1 — Research evolution and AI development | 6:00 | How system and analysis developed; show a checked AI claim/suggestion/result and explain accept, qualify, correct, or reject. |
| 2 — Technical walkthrough | 10:00 | Architecture, data flow, key functions, finance logic and reproduction; demonstrate highest-risk validation and identify a failure/limitation. |
| 3 — Investment committee | 8:00 | **Open with app running live**, lead with investment decision, defend evidence/assumptions/risks/triggers, state system-approval recommendation and explicit committee ask. |

Each opens with the disclosures in requirement 7, includes webcam unless an approved accommodation applies, uses its own Public or Unlisted YouTube link (never Private) or approved Purdue-hosted equivalent, has enabled captions/transcripts and a corrected plain-text transcript, and remains accessible to the instructional team.

## Submission manifest — 14 rows

1. GitHub repository
2. Research evolution — **not required** under latest ruling
3. Decision memo
4. Validation and AI-use record
5. Video 1
6. Video 1 transcript
7. Video 2
8. Video 2 transcript
9. Video 3
10. Video 3 transcript
11. Visible executed output
12. Deployed application — optional
13. Launch-post draft
14. AI-component pointer — exact file, function, and validation evidence location

Use GitHub links for repository artifacts and video URLs for recordings. Include video titles, durations, stable identifiers, timestamped evidence indices, and repository-access confirmation. **This row ordering is the student's working interpretation** of the published architecture; verify it against any later official manifest template.

## AI-use record

Maintain a prompt log and validation record. For each material AI interaction, record date, actual tool and exposed model/version, purpose and contribution, validation, accept/qualify/correct/reject disposition, and remaining limitations. Never invent student approval, test execution, AI responses, or independent verification.
