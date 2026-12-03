# Cross-component contradiction — original Portfolio D and hypothetical 5% IBM

**Executed 2026-12-02 by Codex/ChatGPT as a deterministic backend test.** This is the **original** Portfolio D allocation, not the modified active Demo allocation used in the student's [Locked Changed-Input exercise](locked-changed-input-record.md). The [reproducible runner](../scripts/run_cross_component_case.py) calls `webapp.service.simulate` with Demo mode, IBM at 5%, selected-holding funding from VTI, and the original five ETF weights. It made no external request and did not change production code. The [actual full response](../output/cross-component-test.json) is the executed evidence. Reproduce from the repository root with `PYTHONPATH=. /tmp/fin439-phase02-venv/bin/python scripts/run_cross_component_case.py > output/cross-component-test.json`, substituting any compatible environment with installed requirements.

## Inputs and independent tie-out

The frozen IBM DCF is dated **2026-09-01**, with a **$231.40/share** reference price, **7.07078194%** calculated WACC, **$182.28763/share** base intrinsic value, **−21.2240%** valuation upside and **−26.9422%** margin of safety. The six-security Alpha Vantage-derived moments use monthly adjusted closes from **2021-10-31 through 2026-09-30**, retrieved **2026-12-01**. Independent calculations and the private-series provenance are in [financial verification](financial-verification.md).

| Allocation / output | Original Portfolio D | Proposed, 5% IBM from VTI |
| --- | ---: | ---: |
| VTI / VXUS / XLE / IWM / IAU / IBM | 40 / 25 / 15 / 5 / 15 / 0% | 35 / 25 / 15 / 5 / 15 / 5% |
| Capital / IBM position | $100,000 / $0 | $100,000 / $5,000 |
| Annual arithmetic historical return | 13.7420% | 14.1987% |
| Annualized historical volatility | 13.2744% | 13.1567% |
| Monthly maximum drawdown | −17.2197% | −16.4669% |
| HHI concentration | 0.270 | 0.235 |
| Gross turnover / one-way trade | — | 10% / 5% |

The historical portfolio component favors the hypothetical change on all four shown risk/return/concentration measures: +0.4567 percentage points in arithmetic return, −0.1177 points in volatility, +0.7528 points in drawdown (less negative), and −0.035 HHI. These are **historical observations, not forward return forecasts**. The corporate finance component points the other way: the dated IBM intrinsic value is **$49.11/share below** the dated reference price and **$106.96/share below** the $289.25 intrinsic value needed for an illustrative 20% margin of safety. The DCF therefore materially changes the integrated result: a portfolio-only assessment would miss the unfavorable purchase-price gate.

## Actual backend gate result

The deterministic run returned a **15/100 review-readiness score**, with portfolio impact and diversification points only. The score is not a success probability. Mandatory gates overrode the favorable historical metrics:

| Gate | Actual result |
| --- | --- |
| Portfolio impact | PASS |
| Fundamental valuation | **BLOCK: insufficient margin of safety** |
| Mandate | **BLOCK: IBM is outside the eligible universe** |
| Data integrity | **BLOCK: unverified or incompatible dates/data/classification** |
| AI evidence | **PENDING: AI evidence review** |
| Implementation hold | **BLOCK: REVIEW HOLD** |

Integrated investment suggestion: **“Watch/defer pending failed gates.”** Candidate status: **NOT DECISION-READY**. Separate system-use posture: **“DEFER: system validation incomplete.”** The original approved universe remains VTI, VXUS, XLE, IWM and IAU; hypothetical analysis did not amend it. The run supplied no AI approval and reported AI review `pending`. The 2026-09-01 IBM valuation and 2026-09-30 historical observation end are not a common current information date; the later retrieval date does not refresh the valuation. REVIEW HOLD remains in force.

Limitations: The numerical case uses committed derived moments, while the independent arithmetic check separately verified the available private raw series; the raw provider CSV is not redistributed. The student accepted the documented assumptions for **historical illustrative analysis**, subject to these limitations; this is not an endorsement of their current market validity. Beta and the debt-yield proxy remain qualified inputs, ETF issuer overlap is unverified, and the information dates are incompatible for current action. On 2026-12-02, the student accepted this contradiction test, then confirmed **Watch/Defer IBM** and **DEFER live system use** in the [final memo](decision-memo.md). Neither recommendation approves an IBM investment or live implementation. Codex/ChatGPT executed and documented the test; the student reviewed it but did not independently run the calculations.
