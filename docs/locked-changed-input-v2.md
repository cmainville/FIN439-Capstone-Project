# Terminal Growth Sensitivity Analysis

## Pre-Execution Analysis

- Date and time: December 2nd 2026 @ 10:59pm
- Application version / commit: 11323ad0bae546098c6acda320fb6241f79c18f2
- Selected financial scenario: IBM's base-case DCF integrated with a hypothetical 5% IBM portfolio allocation funded by reducing VTI.
- Material input being changed: Terminal growth rate.
- Original input value: 2.5%.
- New input value: 2.0%.
- Expected output direction: IBM's intrinsic value, valuation upside and margin of safety are expected to decrease. Historical portfolio return and volatility should remain unchanged.
- Financial reasoning: Reducing terminal growth decreases the estimated value of future cash flows beyond the explicit forecast period. Holding other assumptions constant, this should reduce enterprise value and intrinsic value per share.
- Expected investment decision effect: Watch/Defer should remain unchanged because the lower intrinsic value further weakens the fundamental investment case without resolving the existing decision restrictions.

## Post-Execution Results

- **Execution date and time:** December 2, 2026 @ 11:09pm
- **Pre-execution prediction commit:** `79176692bc03fff26c069935bfe2db8b54ce5955`
- **Original output:** The previously documented baseline terminal growth rate of 2.5% produced an intrinsic value of $182.29 per share, valuation upside of -21.22% and margin of safety of -26.94%.
- **Changed output:** Reducing terminal growth to 2.0% decreased IBM's intrinsic value to $170.18 per share, calculated valuation upside to -26.46% and margin of safety to -35.97%. The proposed portfolio displayed a historical annual return of 14.68% and annualized volatility of 13.39%.
- **Actual output direction:** Intrinsic value decreased by $12.11 per share, representing a 6.64% reduction. Valuation upside and margin of safety deteriorated. Portfolio metrics matched the previously documented active Demo portfolio results.
- **Actual investment decision effect:** The investment recommendation remained Watch/Defer, with a decision score of 15/100. The system-use recommendation remained DEFER.
- **Reconciliation:** The observed valuation results matched the predicted direction. Reducing terminal growth decreased terminal value and consequently IBM's intrinsic value. Historical portfolio statistics remained consistent with prior results because the valuation assumption does not directly determine historical portfolio returns or covariance.
- **Explanation of unchanged decision:** The reduced intrinsic value further weakened IBM's fundamental investment case without resolving the existing mandate, data integrity, implementation hold or AI evidence restrictions.
- Supporting screenshots:
