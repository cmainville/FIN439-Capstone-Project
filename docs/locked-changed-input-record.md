# Locked Changed-Input Record — student completion template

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
