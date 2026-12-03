# Requirements tracker — current status, December 3, 2026

Application development is complete. The [student-reported browser checklist](user-acceptance-checklist.md) records acceptance for educational research and hypothetical analysis: the listed core workflows passed, while Live equity research is **accepted with limitations**. After the targeted recovery correction, AAPL populated financial inputs; XOM still needs compatible, independently sourced manual inputs for a complete valuation. Latest reported developer checks: **132 Python tests passing**, JavaScript syntax and frontend harness. These results do not authorize live investment decisions. The original **Watch/Defer IBM** and **DEFER live system use** judgments, mandate, REVIEW HOLD, unresolved AI review and [data-rights limitations](data-rights-review.md) remain. Recordings, corrected transcripts, final access checks and submission are pending. Historical status entries below are preserved as dated development checkpoints.

---

# Requirements tracker — final non-video status, December 2, 2026

The [memo](decision-memo.md) records the student's final **Watch/Defer IBM** investment action and separate **DEFER live system-use** judgment, with conditions and reversal triggers. The [AI-assisted standalone financial verification](financial-verification.md) and [original Portfolio D cross-component test](cross-component-test.md) have [executed arithmetic](../output/financial-verification.json) and [actual backend gate output](../output/cross-component-test.json). Codex/ChatGPT performed the separate calculations; the student reviewed and accepted their **historical illustrative** results and assumptions, not the IBM investment or live system use. The [original instructor sources and six-criterion audit](final-rubric-audit.md), [rights review](data-rights-review.md), [clean-run record](release-readiness.md) and [manifest](submission-manifest.md) now distinguish completed non-video work from remaining blockers. Technical release remains **NOT READY** for live decision use. Entries below retain prior checkpoint wording and are historical where superseded.

---

# Requirements tracker — Phase 04.2 closeout

**Historical Phase 04.2 checkpoint, 2026-12-02:** The student documented the [personal Boeing AI-output challenge](ai-output-challenge.md), with [two original screenshots](ai-output-challenge.md#original-evidence), a [sanitized recovered API interaction](evidence/ai-output-challenge/boeing-ai-interaction.json), and a subsequent human **rejection** of the interpretation. Screenshot dispositions were pending in the original application. The [Locked Changed-Input Record](locked-changed-input-record.md) and prediction commit `c1b3832b7ee28aaa93b5976145238cf0b1d8a3a6` were also documented. Later Phase 04.3 verification, acceptance and final committee judgments supersede this checkpoint's pending-status statements.

---

# Requirements tracker — Phase 03.1 (2026-12-01)

**Current Phase 03.4 status (2026-12-02): technical NOT READY.** The tables below preserve earlier phase assessments; their 88-test and browser-pending statements are historical. The current test count and actual browser acceptance results are in [release readiness](release-readiness.md). NVDA recovery, preliminary valuation and narrative research passed a later browser retest; other core Live workflows remain unverified. No rubric points are claimed.

Governing reference: [student-supplied consolidated transcription](../requirements/capstone-requirements.md), not original instructor files. **Implemented** means code exists; **tested** cites actual checks. Neither means a rubric criterion is fully satisfied. Original Project 2 mandate, 15-year horizon and REVIEW HOLD remain.

## Seven mandatory requirements

| ID | Deliverable | Acceptance / evidence | Status |
| --- | --- | --- | --- |
| B1 Working app | `webapp/server.py`, `webapp/static/`, `run.sh`, pinned `requirements.txt`, `.env.example`, README; Streamlit backup | 88 Python tests, seven-route DOM smoke, local HTTP 200, no-key proxy-blocked Demo copy; browser visual and outside-machine reproduction pending | Implemented and locally tested |
| B2 Material integration and reuse | Original `model/`, `portfolio_engine.py`, `workbench/portfolio.py`, `dcf.py`, `decision.py`; [audit](repository-audit.md) | Original outputs unchanged; 0/5/10 IBM funded from VTI on same sample; DCF margin-of-safety enters investment eligibility | Implemented and tested; actionable case blocked |
| B3 Load-bearing GenAI | `workbench/research_agent.py::run_research_agent`; `webapp/service.py::ai_interaction`; [recorded IBM AI evidence](../output/ai-ibm-research.json) | Actual Purdue research plus the student's [Boeing challenge and rejection](ai-output-challenge.md), original screenshots and recovered exact interaction; app dispositions were pending | Implemented and API-tested; documented personal challenge complete, broader human review pending |
| B4 Locked Changed-Input Record | Prediction, pre-run commit, execution and reconciliation | [Complete original record in required validation document](validation-and-ai-use.md), [standalone WACC record](locked-changed-input-record.md), pre-run commit `c1b3832b7ee28aaa93b5976145238cf0b1d8a3a6` and [four screenshots](locked-changed-input-record.md#supporting-screenshots); additional [terminal-growth V2](locked-changed-input-v2.md), pre-run commit `79176692bc03fff26c069935bfe2db8b54ce5955` and [five original V2 images](locked-changed-input-v2.md) | **Original record fully screenshot-supported; V2 is student-reported AI-off with a retrospective recalculated Research baseline and changed-case images. No contemporaneous V2 baseline Simulation image is available. Both use an active Demo allocation different from frozen Portfolio D.** |
| B5 Cross-component test | [Actual original Portfolio D case](cross-component-test.md), [backend output](../output/cross-component-test.json), [independent arithmetic](financial-verification.md) | Favorable historical portfolio metrics cannot override unfavorable DCF, mandate, dated data, AI review or REVIEW HOLD | Executed; student reviewed and accepted the illustrative contradiction; final judgments are in the memo |
| B6 Two recommendations | [Final student decision memo](decision-memo.md) and [validation record](validation-and-ai-use.md) | Separate Watch/Defer IBM and DEFER live system use, conditions/triggers and committee ask | **Written student judgments complete; no live authorization** |
| B7 Opening disclosures | [README](../README.md), [memo](decision-memo.md), [launch post](launch-post.md) | Opening lines name actual AI tools/purposes, student ownership and educational/not-advice status | **Written disclosures complete; recording disclosures pending** |

## Six rubric criteria — target 400/400, no point estimate yet

| Criterion | Points | Concrete deliverables and validation evidence | Status |
| --- | ---: | --- | --- |
| Problem/decision usefulness | 60 | [Memo](decision-memo.md), original mandate, executed contradiction, explicit committee ask and two decisions | Written decision complete; actual presentation pending |
| Data integrity/traceability | 60 | `workbench/data.py`, `webapp/market.py`, private bounded cache, frozen provenance, [derived moments](../data/demo-derived-moments.json), SEC accession/period checks and provider-rights boundary | Actual Alpha/SEC retrieval and alignment tested; point-in-time IBM refresh and final license review pending |
| Financial soundness/judgment | 80 | IBM model/regression, FCFF bridge, [independent IBM/portfolio arithmetic](financial-verification.md), [contradiction test](cross-component-test.md), [student decision](decision-memo.md) | Historical illustrative assumptions accepted; current valuation and live policy not approved |
| Technical usability | 60 | Five-page browser UI, offline Demo, optional Live, local `run.sh`, README, `.env` isolation; Streamlit backup | DOM harness, local HTTP, clean no-key Demo; actual browser visual and independent grader run pending |
| Validation/reproducibility | 100 | [Validation record](validation-and-ai-use.md), [visible output](../output/reference-case.md), completed [changed-input record](locked-changed-input-record.md), [personal AI challenge](ai-output-challenge.md), [standalone verification](financial-verification.md) and [cross-component test](cross-component-test.md) | AI-assisted separate calculations executed and student-reviewed; broader browser acceptance remains pending |
| Communication | 40 | [README](../README.md), [visible output](../output/reference-case.md), [memo](decision-memo.md), [launch post](launch-post.md), [14-row manifest](submission-manifest.md) | Written non-video package complete; actual videos, transcripts and final access pending |
| **Total** | **400** | Full-credit objective across all criteria | **Not yet satisfied** |

## Submission and latest ruling

| Required artifact/ruling | Location / acceptance evidence | Status |
| --- | --- | --- |
| GitHub, Python source, dependency file, README, empty credential example | Repository; check pushed SHA, clean install and no tracked secrets | Local code complete; final push/access check pending |
| Visible executed results (missing may cap total at 50%) | [output/reference-case.md](../output/reference-case.md) has dates, inputs, inherited and illustrative actual results | Present; non-actionable status explicit |
| Markdown memo, validation record, ~800-word launch post; Brightspace content-equivalent copies | [Memo](decision-memo.md), [record](validation-and-ai-use.md), [post](launch-post.md) | Repository Markdown complete; Brightspace attachment pending |
| Videos 1/2/3, ≤6/10/8 min, webcam or accommodation, corrected captions/transcripts, accessible Public/Unlisted links | Three actual recording links and corrected transcripts | Student recording/submission pending; no placeholders committed |
| 14-row manifest with research-evolution N/A, AI source/function/evidence pointer, video titles/durations/IDs/timestamp index, access confirmation | [Manifest](submission-manifest.md), verified against later instructor architecture | Non-video rows complete; video and access entries pending |
| Edition A/B personal retention only; Markdown, not PDF | No Edition A/B submission; attach matching Markdown | Governing ruling recorded; final audit pending |

The original brief, later architecture/checklist and rubric PDF were inspected locally. The deadline and instructional-team access details remain to be verified in Brightspace. No test or live connection substitutes for a student-owned approval, which is limited here to the stated historical illustrative analysis.


## Phase 03.2 focused correction

Live AAPL/MSFT SEC facts, Alpha quotes and adjusted price histories were retrieved; Alpha Overview returned a limit/entitlement response. Automatic Purdue research was attempted but rejected by source/numeric validation, so no AI report is counted as passed. See [actual provider record](phase032-data-check.md). Partial-data isolation and consolidated diagnostics are implemented; verified narrative disclosure retrieval and accepted AI evidence remain unresolved.
# Phase 03.2 status (2026-12-01)

- Implemented: native Purdue API function calls with account-visible `gpt-oss:120b`; bounded allowlisted local execution and structured-request fallback; SEC 10-K/10-Q passages; source IDs; automatic Analyze research; explicit DCF assumption approval; server-recomputed Live valuation; explicit new-security mandate amendment; policy-complete case fingerprint and case-bound data attestation.
- Verified: live AAPL and MSFT source-grounded reports, SEC annual facts, quotes and adjusted histories. Findings remain pending human disposition. The existing 88 tests plus five new tests pass (93 total).
- At this earlier Phase 03.2 checkpoint, outstanding grading work included original instructor artifact comparison, the student AI challenge and dispositions, independent financial verification, approved mandate amendments, the then-unwritten AI-off prediction, and final committee/system judgments. The student completed the changed-input exercise in Phase 04.1 as documented above.
- Live DCF prefill uses reported SEC facts and historical growth/margin benchmarks. WACC, terminal growth, working capital and cash reserve defaults are explicitly illustrative and still need independent support and user approval; no source-supported AI forecast recommendation is represented as verified.

## Phase 03.3 status (2026-12-01)

- Implemented same-period alternative XBRL recovery, original-filing D&A extraction with strict matching, labeled constructed D&A and partial working-capital proxies, source-cited Purdue forecasts, and automatic preliminary bear/base/bull DCF with sensitivities.
- AAPL and MSFT generated preliminary valuations from cached provider evidence and previously live, revalidated Purdue forecasts. Both remain unapproved; MSFT's $39.0 billion D&A is constructed from two reported components, not a single reported D&A line. The original filing's broader $38.534 billion adjustment is shown separately.
- The 93-test baseline plus four focused tests pass (97). Material evidence, assumption approval, valuation recency, mandate and decision gates remain in force. Student-owned validation and Phase 04 artifacts remain pending.
