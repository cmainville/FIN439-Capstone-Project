# Architecture proposal — approval requested before Phase 01

## Decision and simplest flow

The proposed question is whether a **hypothetical direct IBM sleeve** improves fixed Portfolio D enough to justify a mandate amendment and clearance of the existing `REVIEW HOLD`. No IBM trade or mandate change is approved. A thin Streamlit app should call two deterministic Python engines: (1) the Project 1 IBM statement/DCF engine and (2) the Project 2 portfolio estimator/constraint engine. One small integration function produces a common, dated decision record; the UI renders it. Preserve source calculations, baseline A/B/C/D, and existing tests before changing finance logic.

```text
Frozen IBM filings/assumptions -> IBM statements -> DCF cases and checks --+
                                                                   decision record -> Streamlit views
Frozen ETF + aligned IBM prices -> return/covariance -> D vs D+IBM --+
Mandate + hold + human approvals -------------------------------> gates
Purdue GenAI Studio -> cited challenge/claim check -> human review --+
```

For an approved hypothetical, fund IBM by reducing one named existing holding (proposed default: VTI) by the same weight; keep all other D weights fixed and total weight at 100%. Show a small predeclared sleeve grid including 0%, compare each case with D using the **same monthly dates**, covariance, estimated annual arithmetic return, volatility, concentration, and implementation cost. Carry forward the Project 2 process `REVIEW HOLD` independently of hypothetical portfolio feasibility. Do not optimize the IBM sleeve by DCF upside or silently add IBM to the approved universe. If IBM return evidence is weak, report break-even IBM annual return and risk sensitivity instead of a spurious point forecast.

The IBM DCF retains its source valuation date and FCFF/Financing bridge. Either refresh all inputs to a mutually supportable decision date, or explicitly present the historical DCF and later portfolio estimates as separate dated evidence. No look-ahead claim. DCF upside remains a value-to-price gap; any annual return model requires its own horizon, dividends, price path, and uncertainty. Check IBM ownership already embedded in VTI and any other ETF before interpreting incremental issuer exposure.

## Load-bearing GenAI proposal

Use Purdue GenAI Studio as a **source-grounded decision challenger**. Given only a compact, versioned engine output and selected source excerpts, it generates candidate objections: assumption vulnerability, conflicting dates/units, mandate breach, double counting, and the single most decision-relevant sensitivity to inspect. Its structured output must cite the supplied evidence IDs and name the numerical claim it challenges. Deterministic code checks citations, dates, numeric references, and mandate status; unsupported claims are flagged. The analyst records accept/qualify/reject and runs the chosen deterministic sensitivity. The final decision view requires that disposition, making the AI step substantive while leaving calculations and investment judgment with the student. Log prompts, model/access details, inputs, raw outputs, checks, failures, and dispositions. Access route, allowed data, and exact capstone AI rubric remain **PENDING**.

## Approval gates

1. Concept and committee question: direct IBM in Portfolio D, or a different integrated decision.
2. Whether to amend the five ETF eligible universe; who may authorize it; whether Portfolio D's conditional pilot and `REVIEW HOLD` remain prerequisites (recommended: yes).
3. Common decision/as-of date and whether to refresh IBM valuation and portfolio inputs; data vendor and frozen adjusted-price convention.
4. IBM valuation assumptions to retain or update: FCFF horizon, H2 stub, Financing sidecar, cash floor, tax rates, WACC inputs, diluted shares, terminal growth/ROIC, and any new filings.
5. IBM sleeve funding source, allowed weight grid/max, 6% floor treatment, issuer concentration/ETF overlap rule, and transaction-cost rate. Proposed VTI funding is **not approved**.
6. How to estimate IBM annual return, or whether to show break-even/scenario-only analysis until supportable evidence exists.
7. Purdue GenAI Studio access, approved model/interface, permitted source material, and student review of AI outputs.
