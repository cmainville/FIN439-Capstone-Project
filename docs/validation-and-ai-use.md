# Validation and AI-Use Record — final non-video evidence

**Current state, December 2, 2026.** The student accepts the documented historical illustrative IBM/Portfolio D verification and recommends **Watch/Defer IBM** and **DEFER live system decision use**. These are separate judgments. The original five-ETF mandate, REVIEW HOLD, dated-data conflict and pending AI review still block investment approval. Codex/ChatGPT performed the independent-code-path arithmetic; the student subsequently reviewed and accepted its results and assumptions for the historical illustration. The student's own browser observations are scoped below. Provider-data redistribution rights and full personal browser acceptance remain unresolved. No 400-point score or current actionable IBM case is claimed.

## 1. Source provenance and information dates

| Evidence | Date, definition and location |
| --- | --- |
| IBM Project 1 DCF | [Committed model inputs](../model/inputs.json) and [frozen visible output](../output/reference-case.md); valuation/reference share price as of **2026-09-01**. Reported H1 2026 figures, provisional FY2026–2030 operating forecast and June balance-sheet inputs are distinguished in the model. |
| Original Portfolio D | [Project 2 adjusted monthly ETF CSV](../data/prices_growth.csv), retrieved **2026-10-22**; historical five-ETF sample ending **2026-09-30**. Original inherited output: 13.7434% annual arithmetic return and 13.2729% volatility. |
| Hypothetical 0/5% IBM comparison | [Six-security Alpha-derived moments](../data/demo-derived-moments.json), retrieved **2026-12-01**, with 60 adjusted monthly closes from 2021-10-31 to 2026-09-30 and 59 simple returns. The private raw series matched its committed SHA-256 during Phase 04.3 verification; it is not redistributed. This separate sample gives original Portfolio D weights 13.7420% return and 13.2744% volatility. |
| Boeing AI challenge | [SEC/verified metric IDs and exact sanitized Purdue interaction](evidence/ai-output-challenge/boeing-ai-interaction.json), recorded 2026-12-02; original screenshots linked below. |

Observation, filing, valuation and retrieval dates have different meanings. The 2026-09-01 IBM DCF and later-ended/retrieved portfolio data do not form a single current information set. Neither historical arithmetic returns nor DCF price upside are forward return forecasts. Source rights are examined in the [data review](data-rights-review.md).

## 2. Material financial assumptions and transformations

The IBM model projects operating FCFF excluding IBM Financing and adds a separate financing equity sidecar only in the enterprise-to-equity bridge. It uses H2 2026 residual FCFF after September 1, midperiod discounting, 16% normalized operating NOPAT tax, 21% marginal WACC tax shield, 15% terminal incremental ROIC, **7.0708% base WACC** and **2.5% terminal growth**. It subtracts corporate debt, declared dividend and noncontrolling interest, adds excess cash above a $7.5bn reserve, and divides by a 952.7m diluted-share proxy. The [independent verification](financial-verification.md) lists each cash flow and bridge value. Beta and debt yield are qualified proxies; historical illustrative acceptance does not approve them for live use.

For the six-security portfolio comparison, annual arithmetic return equals weights times annualized mean simple monthly returns; volatility is the square root of weights times the annual sample covariance matrix times weights; HHI is the sum of squared direct weights. Original weights VTI/VXUS/XLE/IWM/IAU/IBM are 40/25/15/5/15/0%; the hypothetical 5% IBM case lowers VTI to 35%. Gross turnover is 10%. The **20% margin-of-safety threshold** is an accepted illustrative historical policy assumption, not an approved live investment rule. Reported facts, constructed estimates, forecast assumptions and historical statistics are separate evidence types.

## 3. Technical verification and reproducibility

The final documentation revision was checked again in a fresh credential-free archive copy. The README launcher reached readiness; independent `/api/health` and `/api/demo` calls returned **HTTP 200**; **116 Python tests passed in 3.910 seconds**, as did JavaScript syntax and the eight-page frontend harness. Standalone IBM and portfolio calculations and the backend gate test reproduced the documented values and **15/100 NOT DECISION-READY** result. The [release record](release-readiness.md) gives the commands, recovered diagnostic error and limits.

The [standalone standard-library script](../scripts/verify_financials_independent.py) and [actual Phase 04.3 output](../output/financial-verification.json) independently implement IBM cash flows, terminal value, equity bridge, annual return, covariance volatility, HHI, turnover and private-series drawdown **without calling production financial functions**. [Backend runner](../scripts/run_cross_component_case.py) and [executed case output](../output/cross-component-test.json) show actual deterministic Demo gates. These calculations were executed by Codex/ChatGPT and reviewed by the student, not independently performed by the student.

For the final non-video closeout, a credential-free Git archive of the committed application was launched with the README's `./run.sh` using an existing pinned Python 3.14 environment outside the synchronized directory. The first sandboxed bind on 127.0.0.1:8779 was denied by local sandbox permissions; an authorized retry started Uvicorn, printed readiness only after checks, returned HTTP 200 for `/api/health` and `/api/demo`, and shut down cleanly. In that clean copy, **116 Python tests passed in 3.992 seconds**; `node --check webapp/static/app.js` and the eight-page frontend harness passed. IBM base DCF was $182.2876299966/share. The inherited five-ETF Portfolio D check returned **13.7434013%** annual return and **13.2729039%** volatility. The standalone script reproduced $182.287630/share, $289.25 threshold, 13.7420122%/14.1987288% same-sample returns and 13.2744488%/13.1567046% volatility. Raw-series recomputation was unavailable in that **clean** copy by design; the earlier matching private-series verification remains in the Phase 04.3 output. The backend case again returned NOT DECISION-READY with the recorded gate pattern. No browser automation, external provider call, full Live click-through or independent physical machine was used. See [release readiness](release-readiness.md) for commands and limits.

## 4. Student acceptance observations

The student reported successful application startup after the launcher hotfix, generally functional portfolio construction and research, successful essential API connections, and improved AI Assistant usability after Phase 03.6, and expressed satisfaction with the application as a stopping point for development on 2026-12-02. These statements do not imply personal testing of every workflow. Separately, the student confirmed the Boeing interpretation rejection, performed the WACC application exercise and supplied its screenshots, and accepted the Phase 04.3 historical illustrative financial verification. The [personal acceptance checklist](user-acceptance-checklist.md) is **not marked complete** on the student's behalf.

## 5. Boeing AI-output challenge

The [completed student challenge](ai-output-challenge.md) and [question/context](evidence/ai-output-challenge/boeing-ai-prompt.png) and [finding/metrics](evidence/ai-output-challenge/boeing-ai-findings.png) screenshots preserve the Boeing (BA) interaction. The [sanitized recovered exact record](evidence/ai-output-challenge/boeing-ai-interaction.json) identifies Purdue `gpt-oss:120b`, the prompts/responses and cited IDs. The AI treated existing **VTI/VXUS/IBM portfolio** drawdown (−24.83%), volatility (14.6%) and annual return (10.2%) as evidence of Boeing-specific downside risk, although Boeing was not held. The student later **rejected that interpretation** while retaining the portfolio statistics. Original screenshot dispositions were pending; the subsequent rejection was documented outside the application. Codex/ChatGPT helped organize the challenge, and Phase 03.6 semantic validation now rejects this tested portfolio-to-security attribution pattern; it does not prevent every possible interpretation error. Unsupported material findings remain unresolved for decision use.

## 6. Complete Locked Changed-Input Record

The following is copied from the [completed standalone student record](locked-changed-input-record.md), including the **pre-execution prediction verbatim**. The immutable prediction [commit `c1b3832b7ee28aaa93b5976145238cf0b1d8a3a6`](https://github.com/cmainville/FIN439-Capstone-Project/commit/c1b3832b7ee28aaa93b5976145238cf0b1d8a3a6) precedes the documented execution. Its [baseline valuation](evidence/locked-changed-input/ibm-baseline-valuation.png), [baseline simulation](evidence/locked-changed-input/ibm-baseline-simulation.png), [changed valuation](evidence/locked-changed-input/ibm-wacc-plus-1pp-valuation.png) and [changed simulation](evidence/locked-changed-input/ibm-wacc-plus-1pp-simulation.png) are original screenshots. The experiment changed IBM's WACC while holding the active Demo portfolio constant. The standalone record and immutable commit are unchanged.

# Locked Changed-Input Record

## Locked Changed-Input Record

### Pre-Execution Prediction

- Date and time: December 2nd 2026 @ 7:38pm
- Application version / commit: 50fade1d68ee0e58063787017cf59dea11c2f033
- Selected financial scenario: IBM's base-case DCF valuation integrated with Portfolio D in Demo Mode. IBM has a baseline intrinsic value of $182.29 per share and a reference market price of $231.40 as of September 1, 2026. The proposed investment is a 5% IBM allocation funded by reducing VTI.
- Material input being changed: Weighted average cost of capital (WACC)
- Original input value and units: 7.0708% WACC (0.0 percentage point shift).
- New input value and units: 8.0708% WACC (+1.0 percentage point shift).
- Expected output direction: IBM's intrinsic value per share, valuation upside and margin of safety are expected to decrease. Portfolio return and volatility estimates are expected to remain unchanged.
- Financial reasoning: Increasing WACC increases the discount rate applied to projected free cash flows and terminal value, reducing their present value and consequently IBM's intrinsic value. Portfolio return and volatility estimates should remain unchanged because the portfolio weights and historical return data are not being modified. All other valuation assumptions will remain constant.
- Expected investment decision effect: I expect the investment recommendation to remain Watch/Defer. IBM's reference price exceeds its estimated intrinsic value, and increasing WACC should further weaken the valuation case. The 20% minimum margin-of-safety requirement should remain unmet, while the existing portfolio mandate restrictions and REVIEW HOLD should remain unchanged.

### Post-Execution Results

- Execution date and time: December 2, 2026 @ 7:55pm
- Pre-execution prediction commit: c1b3832b7ee28aaa93b5976145238cf0b1d8a3a6
- Original output: At a WACC of 7.0708%, IBM's intrinsic value was $182.29 per share against a reference price of $231.40. Valuation upside was -21.22%, and the margin of safety was -26.94%. The proposed portfolio had an annual historical return of 14.68% and annualized volatility of 13.39%. The integrated decision score was 15/100, with a Watch/Defer recommendation.
- Changed output: After increasing WACC by 1.0 percentage point to 8.0708%, IBM's intrinsic value decreased to $143.10 per share. Calculated valuation upside decreased to approximately -38.16%, and the margin of safety decreased to -61.71%. The proposed portfolio's historical return and annualized volatility remained at 14.68% and 13.39%, respectively. The decision score remained 15/100.
- Actual output direction: IBM's intrinsic value decreased by $39.19 per share, representing a 21.50% reduction. Valuation upside and margin of safety also decreased, while the portfolio return and volatility estimates remained unchanged.
- Actual investment decision effect: The investment recommendation remained Watch/Defer pending failed gates. The fundamental valuation requirement remained unmet, and the existing mandate, implementation hold, data integrity and AI evidence restrictions continued to prevent investment approval.
- Reconciliation to prediction: All predicted output directions and the expected investment decision effect matched the observed results. Increasing WACC reduced the present value of projected free cash flows and terminal value. Portfolio return and volatility estimates remained unchanged because the portfolio allocations and historical return inputs were held constant between the two cases.
- Explanation of discrepancies or unchanged decision: The recommendation remained unchanged because IBM's intrinsic value was already below its reference market price before the WACC adjustment. Increasing WACC further weakened the valuation case without resolving any of the existing decision restrictions. The active Demo portfolio differed from the original frozen Portfolio D allocation described in the prediction. However, the same active portfolio was used in both simulations, allowing the isolated effect of the WACC change to be assessed. The changed-input screenshots were captured before the baseline screenshots, but both cases were documented after the prediction commit. It is also important to mention that the active Demo portfolio differed from the original Portfolio D allocation specified in the prediction, but its weights remained constant across both simulations, preserving the validity of the isolated WACC sensitivity test.
- Supporting evidence: Four application screenshots captured on December 2, 2026, documenting the original and revised IBM valuations and their corresponding portfolio simulations.

### Supporting screenshots

- [Baseline IBM valuation](evidence/locked-changed-input/ibm-baseline-valuation.png)
- [Baseline portfolio simulation](evidence/locked-changed-input/ibm-baseline-simulation.png)
- [Changed-WACC IBM valuation](evidence/locked-changed-input/ibm-wacc-plus-1pp-valuation.png)
- [Changed-WACC portfolio simulation](evidence/locked-changed-input/ibm-wacc-plus-1pp-simulation.png)

The screenshots display the WACC control as a **0 to +1.0 percentage-point shift**; the absolute 7.0708% and 8.0708% WACCs are recorded above, with the baseline also in [visible executed reference output](../output/reference-case.md). The changed valuation screenshot displays the edited $143.10 base value and -61.71% margin of safety. Its headline -21.22% upside remains the inherited base-case display; the approximately -38.16% revised upside above is calculated from $143.10 and the $231.40 reference price, not directly displayed for the changed sensitivity.

### Additional Locked Changed-Input Record (V2): terminal growth

The student states that the V2 financial prediction and application run were completed without AI. The student supplied the text below. The [standalone V2 record](locked-changed-input-v2.md) preserves it; the [pre-execution prediction commit `79176692bc03fff26c069935bfe2db8b54ce5955`](https://github.com/cmainville/FIN439-Capstone-Project/commit/79176692bc03fff26c069935bfe2db8b54ce5955) was committed at **11:08:38 p.m. EST** on December 2, 2026, before the documented **11:09 p.m.** run. The [post-execution commit `debc760805e17fcba3a6c24dd206ade9c7d75d93`](https://github.com/cmainville/FIN439-Capstone-Project/commit/debc760805e17fcba3a6c24dd206ade9c7d75d93) followed at **11:11:12 p.m. EST**. V2 is an additional sensitivity record; the original WACC record above remains the fully screenshot-supported required example. Five original V2 screenshots are preserved below. The newly supplied image shows a recalculated 2.5% Research baseline, captured at **11:36 p.m.** after the V2 run, so it is a retrospective reproduction. The two images initially described as “before” do not establish a recalculated baseline; the earlier WACC screenshots supply a prior baseline Simulation comparison with that different exercise's timing disclosed.

#### Pre-Execution Analysis

- Date and time: December 2nd 2026 @ 10:59pm
- Application version / commit: 11323ad0bae546098c6acda320fb6241f79c18f2
- Selected financial scenario: IBM's base-case DCF integrated with a hypothetical 5% IBM portfolio allocation funded by reducing VTI.
- Material input being changed: Terminal growth rate.
- Original input value: 2.5%.
- New input value: 2.0%.
- Expected output direction: IBM's intrinsic value, valuation upside and margin of safety are expected to decrease. Historical portfolio return and volatility should remain unchanged.
- Financial reasoning: Reducing terminal growth decreases the estimated value of future cash flows beyond the explicit forecast period. Holding other assumptions constant, this should reduce enterprise value and intrinsic value per share.
- Expected investment decision effect: Watch/Defer should remain unchanged because the lower intrinsic value further weakens the fundamental investment case without resolving the existing decision restrictions.

#### Post-Execution Results

- **Execution date and time:** December 2, 2026 @ 11:09pm
- **Pre-execution prediction commit:** `79176692bc03fff26c069935bfe2db8b54ce5955`
- **Original output:** The previously documented baseline terminal growth rate of 2.5% produced an intrinsic value of $182.29 per share, valuation upside of -21.22% and margin of safety of -26.94%.
- **Changed output:** Reducing terminal growth to 2.0% decreased IBM's intrinsic value to $170.18 per share, calculated valuation upside to -26.46% and margin of safety to -35.97%. The proposed portfolio displayed a historical annual return of 14.68% and annualized volatility of 13.39%.
- **Actual output direction:** Intrinsic value decreased by $12.11 per share, representing a 6.64% reduction. Valuation upside and margin of safety deteriorated. Portfolio metrics matched the previously documented active Demo portfolio results.
- **Actual investment decision effect:** The investment recommendation remained Watch/Defer, with a decision score of 15/100. The system-use recommendation remained DEFER.
- **Reconciliation:** The observed valuation results matched the predicted direction. Reducing terminal growth decreased terminal value and consequently IBM's intrinsic value. Historical portfolio statistics remained consistent with prior results because the valuation assumption does not directly determine historical portfolio returns or covariance.
- **Explanation of unchanged decision:** The reduced intrinsic value further weakened IBM's fundamental investment case without resolving the existing mandate, data integrity, implementation hold or AI evidence restrictions.
- Supporting screenshots: [reproduced 2.5% baseline Research result](evidence/locked-changed-input-v2/baseline-research-reproduced-after-run.png), [changed-growth Research result](evidence/locked-changed-input-v2/changed-growth-research.png), [changed-growth Simulation result](evidence/locked-changed-input-v2/changed-growth-simulation.png), [terminal-growth field restored without recalculation](evidence/locked-changed-input-v2/growth-field-reset-with-stale-result.png), and [second changed-growth Simulation capture](evidence/locked-changed-input-v2/changed-growth-simulation-second-capture.png).

**V2 screenshot reconciliation:** The retrospective Research baseline displays terminal growth **2.5%**, edited value **$182.29** and margin of safety **−26.94%**. The changed Research image displays terminal growth **2.0%**, edited value **$170.18** and margin of safety **−35.97%**. The changed Simulation images display **$170.18**, proposed historical return **14.68%**, volatility **13.39%**, score **15/100**, and Watch/Defer with DEFER system posture. The Research image with the field returned to 2.5% still displays **$170.18** and is not a recalculated baseline. The earlier [baseline Simulation](evidence/locked-changed-input/ibm-baseline-simulation.png) screenshot shows **$182.29** and the same active Demo portfolio statistics, but belongs to the WACC exercise. No contemporaneous V2 baseline Simulation screenshot is available. The changed Research image still has the inherited **−21.22%** headline upside; **−26.46%** is calculated from $170.18 and $231.40, not directly displayed. Image files were copied byte-for-byte; no screenshot was edited or recreated.

## 7. Independent-from-production financial verification

The [script](../scripts/verify_financials_independent.py), [full executed output](../output/financial-verification.json) and [financial verification record](financial-verification.md) reconstruct IBM's discounted FCFF ($48,280.919m explicit PV), terminal PV ($171,815.187m), operating EV ($220,096.107m), common equity ($173,665.425m) and **$182.287630/share**. Base upside is **−21.22%**, margin of safety **−26.94%** and illustrative 20% threshold value **$289.25/share**. Same-sample portfolio statistics matched committed results to floating-point precision. The private raw-series hash matched, and independent means/covariance/drawdowns matched at numerical precision. This is AI-assisted implementation of a separate method, not a student-performed calculation.

## 8. Cross-component contradiction

The [case record](cross-component-test.md), [runner](../scripts/run_cross_component_case.py) and [backend output](../output/cross-component-test.json) compare original Portfolio D with a hypothetical 5% IBM allocation from VTI. Historical annual return **13.7420%→14.1987%**, volatility **13.2744%→13.1567%**, drawdown **−17.2197%→−16.4669%** and HHI **0.270→0.235** improve; turnover is **10%**. IBM bear/base/bull **$145.13/$182.29/$224.28** are below the dated **$231.40** price. Portfolio impact passed; fundamental, mandate, data and implementation hold blocked; AI evidence remained pending. The backend returned score **15/100**, **NOT DECISION-READY**, investment **Watch/Defer**, system use **DEFER**. The score is not a probability. This is the **original** Portfolio D case; the Locked Changed-Input screenshots used a different active Demo allocation with 14.68% return and 13.39% volatility held unchanged across WACC cases.

## 9. Student financial acceptance

The student explicitly reviewed and accepted the Phase 04.3 IBM DCF, portfolio calculations, margin-of-safety threshold and cross-component contradiction, and accepted the documented assumptions **for historical illustrative analysis**, subject to data limits. This approval concerns the recorded analysis, not an IBM purchase, live policy or live decision-use authorization. The WACC and terminal assumptions are not approved as current forecasts.

## 10. Final committee judgments

The student's final investment judgment is **WATCH/DEFER IBM**: do not initiate the proposed 5% direct IBM sleeve, retain the original eligible universe and keep REVIEW HOLD. The separate system-use judgment is **DEFER live decision authorization**, while permitting educational research, preliminary analysis and hypothetical simulation. The committee ask, conditions, monitoring and reversal triggers appear in the [final decision memo](decision-memo.md). No gate has been waived or live transaction authorized.

## 11. Data, AI and system limitations

The price-series/valuation dates are incompatible for current implementation; historical statistics are not forecasts; the portfolio optimizer has sample sensitivity; ETF issuer overlap is unverified; IBM beta, debt yield and terminal reinvestment remain qualified assumptions. [Yahoo/Alpha redistribution rights](data-rights-review.md) are unresolved, including a raw Yahoo ZIP reachable in Git history. The original mandate excludes IBM. AI output can contain unsupported financial interpretations and requires source/metric validation plus human review for material decision claims. Technical release remains **NOT READY** for live investment decisions pending broader personal acceptance, rights resolution and gate clearance. The original instructor rubric and architecture were inspected; the effective later Markdown/no-Edition-A/B rulings are recorded in the [rubric audit](final-rubric-audit.md). Actual video evidence, corrected transcripts, final access checks and Brightspace submission remain outstanding.

## Archived development checkpoints

Prior Phase 02–04.3 validation notes remain unchanged in [the pre-closeout Git revision](https://github.com/cmainville/FIN439-Capstone-Project/blob/58072c6d868f0850902c0395b23abc67081fd390/docs/validation-and-ai-use.md), the chronological [prompt log](prompt-log.md) and [release-readiness history](release-readiness.md). Their time-specific pending statements are superseded by this current record; no original prompt, response, screenshot, locked prediction or executed financial output was rewritten.
