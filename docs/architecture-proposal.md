# Architecture proposal — approval requested before Phase 01

Governing specification: [consolidated requirements](../requirements/capstone-requirements.md). This is a proposed design, not implemented or student-approved.

## Decision and simplest flow

The proposed question is whether a **hypothetical direct IBM sleeve** improves fixed Portfolio D enough to justify a mandate amendment and clearance of the existing `REVIEW HOLD`. No IBM trade or mandate change is approved. A thin Streamlit app should call two deterministic Python engines: (1) the Project 1 IBM statement/DCF engine and (2) the Project 2 portfolio estimator/constraint engine. One small integration function produces a common, dated decision record; the UI renders it. Preserve source calculations, baseline A/B/C/D, and existing tests before changing finance logic.

**Material input transfer:** pass the DCF's dated IBM value range and market price into the portfolio candidate decision gate. The gate labels each D+IBM sleeve as valuation-supported, valuation-conflicted, or unresolved under a student-approved margin-of-safety rule. Changing a justified DCF input must change that gate when it crosses the threshold; this makes the transfer material. It does not turn value/price upside into annual expected return. The portfolio engine still computes risk and mandate checks from its own aligned data. The final recommendation must state both the proposed investment action and whether the **integrated system itself** should be approved, revised, deferred, or rejected for decision use.

```text
Frozen IBM filings/assumptions -> IBM statements -> DCF cases and checks --+
                 dated value/price + evidence -> portfolio decision gate
Frozen ETF + aligned IBM prices -> return/covariance -> D vs D+IBM --+
Mandate + hold + human approvals -------------------------------> gates -> decision record -> Streamlit
Purdue GenAI Studio -> cited challenge/claim check -> human review --+
```

For an approved hypothetical, fund IBM by reducing one named existing holding (proposed default: VTI) by the same weight; keep all other D weights fixed and total weight at 100%. Show a small predeclared sleeve grid including 0%, compare each case with D using the **same monthly dates**, covariance, estimated annual arithmetic return, volatility, concentration, and implementation cost. Carry forward the Project 2 process `REVIEW HOLD` independently of hypothetical portfolio feasibility. Do not optimize the IBM sleeve by DCF upside or silently add IBM to the approved universe. If IBM return evidence is weak, report break-even IBM annual return and risk sensitivity instead of a spurious point forecast.

The IBM DCF retains its source valuation date and FCFF/Financing bridge. Either refresh all inputs to a mutually supportable decision date, or explicitly present the historical DCF and later portfolio estimates as separate dated evidence. No look-ahead claim. DCF upside remains a value-to-price gap; any annual return model requires its own horizon, dividends, price path, and uncertainty. Check IBM ownership already embedded in VTI and any other ETF before interpreting incremental issuer exposure.

## Load-bearing GenAI proposal

Use [Purdue GenAI Studio's free API](https://www.rcac.purdue.edu/knowledge/genaistudio/api) as a **source-grounded decision challenger** inside the app. It interprets selected unstructured source excerpts against compact, versioned engine output and proposes a decision-relevant contradiction or sensitivity that fixed code cannot reliably identify from prose. Its structured output must cite supplied evidence IDs and name the numerical claim it challenges. Deterministic code checks citations, dates, numeric references, and mandate status; unsupported claims are flagged. The analyst records accept/qualify/reject and runs the chosen deterministic sensitivity. The final decision view requires that disposition, making the AI step substantive while leaving calculations and investment judgment with the student. Document at least one actual challenged/corrected AI case. Log exact prompt, exposed tool/model/version, inputs, raw output, checks, failures, and disposition. If the API fails, use the exact-prompt/pasted-response/manual-validation protocol under the same scoring standard. API access, credential handling, permitted data, and actual AI behavior are **PENDING**.

Predeclare one cross-component test: feed a valid DCF result paired with a conflicting price/as-of identifier into the portfolio gate and verify it refuses a valuation-supported recommendation while retaining the original portfolio result and `REVIEW HOLD`. A second useful identity check is a 0% IBM sleeve, which must equal D exactly. The student's Locked Changed-Input Record is separate from these automated checks.

Keep a source/as-of/definition table for every material input, including observation, retrieval, and decision dates; record transformations, exclusions, revisions, licensing, and privacy constraints. Produce visible executed output with material inputs, dates, and results. The README, memo, launch-post draft, and three video openings require the student's AI-use, ownership, and education/not-advice disclosures. The student must author and commit the AI-off Locked Changed-Input prediction before the AI-off run; no automated test or AI draft substitutes for it.

## Approval gates

1. Concept and committee question: direct IBM in Portfolio D, or a different integrated decision.
2. Whether to amend the five ETF eligible universe; who may authorize it; whether Portfolio D's conditional pilot and `REVIEW HOLD` remain prerequisites (recommended: yes).
3. Common decision/as-of date and whether to refresh IBM valuation and portfolio inputs; data vendor and frozen adjusted-price convention.
4. IBM valuation assumptions to retain or update: FCFF horizon, H2 stub, Financing sidecar, cash floor, tax rates, WACC inputs, diluted shares, terminal growth/ROIC, and any new filings.
5. IBM sleeve funding source, allowed weight grid/max, 6% floor treatment, issuer concentration/ETF overlap rule, and transaction-cost rate. Proposed VTI funding is **not approved**.
6. How to estimate IBM annual return, or whether to show break-even/scenario-only analysis until supportable evidence exists.
7. Purdue GenAI Studio access, model/interface, permitted source material, and student review of AI outputs.
8. Margin-of-safety rule for the valuation-to-portfolio gate, and the proposed investment/system-use stances. The two-part recommendation itself is mandatory.
