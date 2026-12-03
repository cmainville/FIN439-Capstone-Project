# Prompt log

| ID | Date | Actor/tool | Request and outcome | Student disposition |
| --- | --- | --- | --- | --- |
| 001 | 2026-11-30 | Student → Codex (this interaction) | Phase 00 repository audit and project planning. Exact prompt below. Codex audited two read-only source snapshots and drafted Phase 00 docs; official capstone files were absent. | Concept, mandate, dates, model assumptions, allocation, AI design, and any later phase: **PENDING**. |
| 036 | 2026-12-02 | Student → Codex; Codex → Purdue GenAI Studio | Phase 03.6 targeted Assistant/UI refinement. One actual MSFT Assistant question, “What material business risks should be monitored?”, used `gpt-oss:120b`. Two attempts produced eight accepted final findings and an unresolved material rejection from the earlier attempt. Exact model prompts, responses and validation are in ignored server-held private cache; they are not claimed as submitted evidence. | **PENDING**; no human disposition or investment approval. |
| 041 | 2026-12-02 | Student → Codex, documentation closeout only | Student supplied the completed IBM WACC prediction, execution record and screenshots. Codex verified that the prediction commit preceded the documented execution and checked result/screenshot consistency. [Record](locked-changed-input-record.md) and [required validation entry](validation-and-ai-use.md) preserve the result and limits. | Locked Changed-Input exercise documented; unrelated AI challenge, approvals and final judgments were pending at this checkpoint. |
| 042 | 2026-12-02 | Student → ChatGPT/Codex, documentation closeout only | Student supplied two original Boeing Assistant screenshots and personally confirmed rejection of a portfolio-risk interpretation. Codex copied the images unchanged, matched the prior `gpt-oss:120b` private-cache interaction, exported exact prompts/responses and validation in a [sanitized artifact](evidence/ai-output-challenge/boeing-ai-interaction.json), and organized the [challenge record](ai-output-challenge.md). No new AI call or browser interaction occurred. | **Subsequent human rejection confirmed by student**; application screenshot dispositions remained pending. Other approvals and judgments pending. |
| 043 | 2026-12-02 | Student → ChatGPT/Codex, financial verification request | Codex wrote and ran a [standalone standard-library calculation](financial-verification.md) from committed IBM inputs and portfolio moments, checked the locally available private raw series by hash and independently recomputed drawdowns, then ran the [original Portfolio D contradiction](cross-component-test.md) through the deterministic Demo backend. [Arithmetic output](../output/financial-verification.json) and [backend output](../output/cross-component-test.json) preserve actual results. No production code change, browser automation or external API call. | **PENDING student financial confirmation, assumptions approval and final investment/system-use judgments**. AI-assisted verification is not presented as student-performed. |
| 044 | 2026-12-02 | Student → ChatGPT/Codex, financial verification acceptance | Student stated that they reviewed and accepted the Phase 04.3 reproduced IBM DCF, portfolio calculations, margin-of-safety threshold and cross-component contradiction, and accepted the documented assumptions for historical illustrative analysis subject to data limits. Codex updated the submission records only; it did not repeat calculations or change application code. | **Student review and acceptance recorded.** Student expressly withheld IBM investment approval and authorization for live system decisions. Codex/ChatGPT performed the calculation verification; final committee judgments remain pending. |
| 045 | 2026-12-02 | Student → ChatGPT/Codex, final non-video closeout | Student accepted **Watch/Defer IBM** and separate **DEFER live system-use** recommendations, with the original mandate, REVIEW HOLD and illustrative-only 20% threshold preserved. Codex/ChatGPT drafted the final memo, launch post, consolidated validation record, rights/rubric reviews and manifest; inspected available original instructor brief, architecture, checklist and rubric; ran a credential-free clean-copy launcher, 116 regression tests, frontend checks and deterministic financial cases. No application feature or production financial engine changed. | Student owns the stated judgments; Codex performed the documented verification and drafting. Broader browser acceptance, provider rights, actual recordings/transcripts, access and Brightspace submission remain open. |
| 046 | 2026-12-02 | Student → Codex, final submission revision | Student directed a focused financial presentation of the Locked Changed-Input evidence and final non-video closeout. Codex left the standalone record and immutable prediction untouched, revised the submission documents, reran the credential-free clean-copy launcher and HTTP checks, 116 tests, JavaScript and frontend harness, separate arithmetic and deterministic backend contradiction. No production application code or external provider request changed the case. | Watch/Defer IBM and DEFER live system use remain the student's judgments; remaining rights, broader personal acceptance, recordings and access checks remain open. |

## Phase 03.6 AI interaction and preservation

`webapp/service.py::ai_interaction` preserves exact question, bounded recent user questions, evidence IDs, metric IDs, prompts, raw responses, model, validation and corrective attempts in a private server record. The question above was a developer API check, not a student's AI-output challenge. A sandboxed connection failed during Purdue model discovery; a permitted network call succeeded. The response is not reproduced here because the exact trace is in ignored private cache, and no shareable Live evidence artifact was prepared. The shareable historical IBM record remains separately labeled as recorded. At the Phase 03.6 checkpoint, the AI-off prediction and final judgment were still pending; the student subsequently completed the AI-off exercise documented in entry 041.

## Interaction 001 — exact user prompt

```text
# Phase 00 — Repository Audit and Project Planning

## Objective

We are building my FIN43900 Capstone at Purdue University, targeting 400/400 on the official grading rubric.

Follow the KISS principle throughout development. Prioritize financial accuracy, simplicity, usability and reproducibility. Avoid unnecessary features, dependencies and engineering complexity.

## Project requirements

Read all assignment documents in the `requirements/` folder. Identify all mandatory requirements, grading criteria and submission deliverables. Apply the latest instructor rulings where requirements conflict.

## Previous projects

Inspect my two completed projects:

- Project 1: https://github.com/cmainville/ibm-project-1.git
- Project 2: https://github.com/cmainville/FIN43900-Project2.git

Treat these repositories as read-only. Record their source commit SHAs. Do not modify either repository.

## Proposed capstone concept

Build a unified Python/Streamlit financial analysis application that integrates the IBM corporate valuation model from Project 1 with the portfolio management system from Project 2.

The proposed investment decision is whether introducing a direct IBM position into Portfolio D is justified based on fundamental valuation, portfolio risk and investment constraints.

The application must also incorporate a load-bearing generative AI component using Purdue GenAI Studio, with appropriate validation and safeguards.

This concept is provisional and subject to my approval.

## Tasks

1. Review both repositories and identify reusable financial models, functions, data, tests and documentation.
2. Attempt to reproduce existing financial outputs and run existing tests. Document actual results and failures.
3. Identify financial, technical and data-related limitations that could affect integration.
4. Propose the simplest financially sound method of integrating the corporate valuation and portfolio engines.
5. Identify decisions requiring my approval, including mandate changes, data dates, valuation assumptions and allocation rules.
6. Propose a substantive generative AI component that satisfies the capstone requirements.
7. Map every assignment requirement and rubric criterion to a planned deliverable and validation method.

## Development roadmap

- Phase 00: Repository audit and planning
- Phase 01: Financial architecture
- Phase 02: Corporate finance engine
- Phase 03: Portfolio engine
- Phase 04: System integration
- Phase 05: Generative AI implementation
- Phase 06: Application and UI
- Phase 07: Validation and testing
- Phase 08: Documentation
- Phase 09: Final submission audit

## Deliverables

Create:

- `docs/repository-audit.md`
- `docs/requirements-tracker.md`
- `docs/architecture-proposal.md`
- `docs/development-roadmap.md`
- `docs/prompt-log.md`
- `docs/validation-and-ai-use.md`

Keep these documents concise, practical and easy to maintain. Record this prompt as the first Codex interaction in the prompt log, and leave unverified evidence explicitly marked as pending.

## Rules

- Do not fabricate data, sources, test results or student approvals.
- Preserve existing financial conventions unless a correction is justified.
- Do not silently change the Project 2 mandate or remove its Review Hold.
- Do not confuse DCF valuation upside with annual expected return.
- Do not generate my required human-authored Locked Changed-Input prediction.
- Never commit API keys or credentials.
- Do not modify the original project repositories.
- Do not implement the application during this phase.

## Completion

Provide a concise summary of:

1. Reusable components
2. Reproduction and test results
3. Identified problems
4. Recommended integration architecture
5. Decisions requiring my approval
6. Files created

Stop after Phase 00 and await my approval before proceeding.
```

Future material AI interactions should append date, tool/model/version, exact input or stable prompt reference, output reference, independent check, and the student's accept/qualify/reject decision. Do not backfill an unobserved interaction or student approval.

## Phase 03.4 developer audit (2026-12-02)

The student requested a release-readiness audit, actual browser acceptance, material corrections, dependency/security review and commit/push while preserving student-owned validation. Chrome Live AAPL and MSFT Analyze generated unapproved preliminary DCF values and limited source-bound risk findings; NVDA disclosed a stale revenue-tag selection and a blocked forecast. Codex corrected the SEC annual-tag selection, same-period capex recovery, optional Alpha Overview connection-test handling and Assistant evidence validation. A live NVDA free-form Assistant question generated source/metric-ID findings, then motivated stricter rejection of unsupported magnitude prose and stock claims citing portfolio metrics. The exact live model prompts/responses and failure attempts remain in ignored private cache. This log is a developer audit record, not a student AI-output challenge, human disposition, or financial approval. See [release readiness](release-readiness.md) for test and browser status.

| ID | Date | Actor/tool | Request and outcome | Student disposition |
| --- | --- | --- | --- | --- |
| 002 | 2026-11-30 | Student → Codex | Requested Phase 00.1 verification from four files said to be in `requirements/`, plus push. Local folder and fetched GitHub `main` lacked the files. Codex identified a material-input-transfer architecture gap and made a local proposal; no rubric verification or push occurred. | No concept or financial approval recorded. |
| 003 | 2026-11-30 | Student → Codex | Supplied the consolidated seven requirements, six-criterion 400-point rubric, submission/video/manifest rules, and Phase 00.1 instructions in the conversation. Codex transcribed them to `requirements/capstone-requirements.md`, reconciled planning records, and marked future implementation/tests pending. No Purdue GenAI Studio call or student AI-off prediction occurred. | Governing transcription authorized; IBM mandate, dates, assumptions, allocation and system-use stance remain pending approval. |
| 004 | 2026-11-30 | Student → Codex | Directed Phase 01 broader investment workbench and deterministic engines, with IBM/Portfolio D frozen references. Codex copied source models, implemented custom mandate/portfolio/DCF/simulation/gates and an AI interface only, and ran 63 passing capstone tests. Full instruction is the Phase 01 user message in this conversation. No Purdue GenAI Studio call or student AI-off changed-input work occurred. Exposed Codex model/version and student acceptance of financial decisions remain unverified. | Broader product scope authorized; IBM mandate amendment, common date, valuation inputs, return method and allocation rules remain pending. |
| 005 | 2026-11-30 | Student → Codex | Directed Phase 02 app, data, Purdue AI integration, tests, visible output, docs, commit/push. Codex built the Streamlit app and guarded API/manual path; local clean-venv tests passed (75), but no successful live Yahoo six-security data or Purdue response exists. Exact request is the Phase 02 user message in this conversation. Codex model/version exposed to the student remains unverified. | Phase 02 implementation authorized. IBM policy/date/valuation choices, AI finding dispositions, Locked Changed-Input exercise and final judgments remain pending student action. |
| 006 | 2026-12-01 | Student → Codex | Directed Phase 03 redesign, live provider/Purdue tests, IBM integration, security, validation and push; then twice asked Codex to continue interrupted work. Exact instructions are the Phase 03 user message in this conversation. Codex model/version as exposed in the product remains unverified. | Product scope authorized; student-owned prediction, AI challenge, IBM mandate amendment and final judgments remain pending. |
| 007 | 2026-12-01 | Codex → Purdue GenAI Studio `gpt-oss:120b` | Two actual IBM SEC-excerpt prompts/responses and exact validation results are preserved in [`output/ai-ibm-research.json`](../output/ai-ibm-research.json). First failed unsupported converted unit; second passed source/numeric checks after a stricter prompt. This developer validation is **not** the student's required challenge or accepted finding. | Pending student disposition; no investment or system approval. |
| 008 | 2026-12-01 | Student → Codex | Requested targeted Live AAPL retrieval and Research AI integration correction, provider diagnosis, partial-data behavior and commit/push. Implemented provider isolation, SEC filing metadata, automatic Purdue analysis against verified SEC evidence, one strict validation retry, consolidated status UI and provider report. Actual AAPL/MSFT sources succeeded for SEC/quote/monthly history; Alpha Overview limited; AI output validation failed and was not accepted. Details in `docs/phase032-data-check.md`. | No student disposition or AI challenge recorded. |
# Phase 03.2 live AI test record (2026-12-01)

- Minimal API call: `gpt-oss:120b` returned native `ping` arguments `{"value":7}` (HTTP 200). No credentials or response headers were recorded.
- AAPL and MSFT research: an initial research validation failed because a numerical claim was absent from its cited source. A later bounded correction produced 8 and 5 validated findings respectively. A final retained run produced 3 and 4 findings respectively, with native company-information and SEC-filing tool requests. Original source passages were attached by Python. Exact final prompts, responses and traces are in ignored `.private-cache` and available in an in-app export when Analyze is run; failed attempts also remain private. Finding counts vary by run. This log does not constitute student approval of findings or investments.

## Phase 03.3 AI forecast development record (2026-12-01)

The student requested automatic missing-input recovery, source-supported forecast proposals and preliminary valuation. Codex used existing Purdue access to request nine forecast drivers for AAPL and MSFT from verified SEC evidence and historical benchmarks. Python validated source IDs, numeric bounds and historical consistency before DCF calculation. A later MSFT proposal and corrective retry both failed bounded validation when the evidence set expanded; exact private failure traces were retained. A prior successful MSFT response was revalidated against the current evidence and used from private cache. Final cached-data preliminary valuation values and caveats are in `docs/validation-and-ai-use.md`. These developer runs are not the student's AI challenge, approval or final decision.

## Phase 03.5 implementation record — 2026-12-02

The student requested final application preparation while expressly reserving interactive browser acceptance and prohibiting all browser automation. Codex changed Home/navigation, mandate persistence, forecast snapshot reuse/regeneration, Assistant case binding, cache pruning, import/slider rollback and report-gap labeling; prepared submission templates and the student checklist; ran fixture and local FastAPI tests; and made two actual bounded Purdue narrative reruns for AAPL/MSFT. Exact Live prompts, responses and validation are in ignored private cache, not in this repository. The student has made no AI finding disposition, financial approval, AI-off prediction or final committee judgment in this phase. Consult `docs/release-readiness.md` for measured results, limits and source-rights blocker.
