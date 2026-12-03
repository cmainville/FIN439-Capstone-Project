# Personal AI-output challenge — Boeing (BA)

**Student review:** The student confirmed this rejection after the December 2, 2026 interaction. The screenshots show the application's individual dispositions as **pending**. This subsequent human rejection is documented here; it was not saved as a rejection in the application during the original interaction. ChatGPT/Codex assisted with organizing this record and verifying the recovered evidence, not with making the student's financial judgment.

## Context and original output

| Item | Recovered or observed detail |
| --- | --- |
| Date | December 2, 2026 |
| Provider and model | Purdue GenAI Studio, `gpt-oss:120b` — confirmed in the recovered API record |
| Selected security | Boeing (`BA`) |
| Existing portfolio | VTI, VXUS and IBM; Boeing was not a holding |
| Research task | Identify material risks |
| Question displayed | “What evidence would affect this investment?” |
| Simulation case | `e713234faa1f5900f451e030a73c9247ec1ae44a43b675e2cb1f6388a12d7831` |
| Recovered record time | `2026-12-02T19:21:48.083444+00:00`; individual attempt times were not recorded |

The AI's original, challenged finding was:

> Historical portfolio analysis shows a significant drawdown and steady volatility, underscoring the downside risk of holding BA stock.

It cited `METRIC-portfolio-drawdown`, `METRIC-portfolio-volatility` and `METRIC-portfolio-annual_return`:

| Existing-portfolio metric | Displayed value | Exact recovered value and period |
| --- | ---: | --- |
| Historical maximum drawdown | -24.83% | -0.2482525439181199 fraction; period ended 2026-11-30 |
| Annualized volatility | 14.6% | 0.14609466944785718 fraction; period ended 2026-11-30 |
| Historical annual return | 10.2% | 0.10245310296092285 fraction; period ended 2026-11-30 |

These are Python-calculated historical **portfolio** metrics based on Alpha Vantage adjusted monthly observations. They are not Boeing standalone metrics or measured incremental effects of adding Boeing.

## Challenge, disposition and corrected interpretation

**Student challenge and financial reasoning:** I challenged the AI's interpretation because it used existing portfolio-level risk metrics to support a conclusion about Boeing's individual investment risk. The existing portfolio consisted of VTI, VXUS and IBM, not Boeing. Although the underlying portfolio metrics may be accurate, they do not establish Boeing's standalone risk or its contribution to portfolio drawdown. The AI incorrectly connected aggregate portfolio statistics to an individual security.

**Subsequent student disposition:** Rejected the interpretation while retaining the underlying portfolio statistics. The application screenshot and recovered record both show that no rejection disposition was saved in the original interaction.

**Corrected interpretation:** The existing portfolio experienced a historical maximum drawdown of approximately 24.83%, demonstrating historical downside exposure at the portfolio level. Boeing-specific risk should be evaluated separately using its historical returns, volatility, drawdown and incremental impact on portfolio risk.

**Investment decision impact:** The original AI interpretation should not be used as evidence for approving or rejecting an investment in Boeing. Further security-specific and incremental portfolio analysis is necessary before reaching an investment conclusion.

## Validation outcome and resulting safeguard

The original application accepted this material finding during the second AI attempt because its cited metric IDs existed; the first attempt had seven numerical-prose rejections and the second had one. The recovered case retained `unresolved_material=true`, and the finding's disposition remained pending in the application. Citation validity did not make the interpretation financially sound.

This example informed Phase 03.6 commit [`eef1732`](https://github.com/cmainville/FIN439-Capstone-Project/commit/eef1732). [`validate_assistant_response`](../workbench/assistant.py#L14) now calls [`_unsupported_interpretation`](../workbench/assistant.py#L55), which checks metric scope and rejects common claims that attribute existing portfolio drawdown or volatility to a named individual security. [`ai_interaction`](../webapp/service.py#L1155) labels portfolio and simulation metric scopes and passes the selected ticker to validation. [`test_portfolio_drawdown_does_not_prove_boeing_risk`](../tests/test_phase036.py#L11) is fixture-based regression coverage for this attribution error, including a before-case portfolio metric. A read-only validation of the recovered second response against the current function rejected the exact challenged finding (zero-based finding index 4) as “metric scope or financial interpretation is unsupported”; the original saved validation had accepted it. No AI call was made for that check. This safeguard handles tested patterns; it does not establish the correctness of every qualitative financial interpretation, so human review remains required.

## Original evidence

- [Question and active context screenshot](evidence/ai-output-challenge/boeing-ai-prompt.png)
- [Findings, cited metrics and pending dispositions screenshot](evidence/ai-output-challenge/boeing-ai-findings.png)
- [Sanitized recovered interaction](evidence/ai-output-challenge/boeing-ai-interaction.json): exact prompts and model responses for both attempts, cited metric IDs, validation outcomes, case ID and recorded UTC timestamp. The artifact omits unrelated private records, duplicate evidence storage, raw market series and credentials.

The screenshots are the student's original images, copied without alteration. The recovered interaction is an actual prior API record from ignored local cache; no AI call or browser interaction was rerun for this closeout. Raw provider observations and the broader private cache remain outside Git.
