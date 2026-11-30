# Repository audit — Phase 00 (2026-11-30)

## Evidence boundary

The capstone repository was empty at audit start: no `requirements/` folder, commits, or application files. In Phase 00.1, the student supplied a [consolidated requirements transcription](../requirements/capstone-requirements.md) covering the brief and 400-point rubric; original instructor files remain **PENDING** for independent comparison. The read-only source snapshots below were cloned to `/tmp` for inspection; neither source repository was edited.

| Source | Audited `main` commit | Reusable material |
| --- | --- | --- |
| [IBM Project 1](https://github.com/cmainville/ibm-project-1/tree/39dca7350a321e8d98c057d10888d3657193324c) | `39dca7350a321e8d98c057d10888d3657193324c` | `model/ibm_phase3_model.py`, `model/valuation.py`, `model/inputs.json`; reported-anchor and source ledger; scenario, bridge, WACC, reverse-DCF and articulation tests. The browser workbench is useful as a behavior reference, not a Streamlit dependency. |
| [Project 2](https://github.com/cmainville/FIN43900-Project2/tree/762b00c14cb777e5845f84f5dbe9e578f681ec08) | `762b00c14cb777e5845f84f5dbe9e578f681ec08` | `portfolio_engine.py`, `dashboard_analytics.py`, `portfolio_d_sensitivity.py`, frozen price CSVs and provenance, mandate/decision records, Streamlit interaction patterns, and financial/policy tests. |

## Reproduction performed

| Check | Actual result |
| --- | --- |
| Project 1: `python3 -m unittest discover -s tests -v` | 35 tests passed. |
| Project 1: `python3 model/ibm_phase3_model.py` | FY2026 revenue $70,905.2m; ex-Financing EBIT $9,923.6m; H2 FCFF $7,285.7m; post-September 1 residual FCFF $4,791.1m; printed balance-sheet gaps zero to 4 decimals. |
| Project 1: `PYTHONPATH=model python3 -c 'from valuation import run_analysis; ...'` | Low/base/high $145.13/$182.29/$224.28 per share; base WACC 7.0708%, terminal value 78.06% of operating EV; status `WATCH / DEFER`. An initial direct package import failed with `ModuleNotFoundError: ibm_phase3_model`; setting `PYTHONPATH=model` reproduced the result. |
| Project 2: `python3 -m unittest discover -p 'test*.py' -v` | 43 tests passed. Streamlit emitted bare-mode `ScriptRunContext` warnings during tests; no failures. |
| Project 2: `portfolio_engine.analyze()` and `assess(D, full)` | Original-window optimized C: 50% VTI/10% XLE/40% IAU, 15.66% annual arithmetic estimate, 12.27% annualized volatility. Recent optimized allocation: 45% VTI/20% VXUS/20% XLE/15% IAU. Process: `REVIEW HOLD`. Fixed D: 40% VTI/25% VXUS/15% XLE/5% IWM/15% IAU; 13.7434% return estimate, 13.2729% volatility, modeled mandate pass. |

These are replay results from frozen historical inputs, not current market claims or an investment authorization. A clean environment installation and live UI cold run were not performed; both are **PENDING**.

## Integration limits

- **Mandate:** Project 2 permits only VTI, VXUS, XLE, IWM, IAU. Direct IBM needs an explicit student-approved mandate amendment. Portfolio D's committee authorization and the official `REVIEW HOLD` remain unresolved.
- **Dates:** IBM DCF is as of 2026-09-01 after close; ETF observations end 2026-09-30 and were retrieved later. Do not imply a simultaneous September 1 decision from those ETF estimates. Set and document one decision date or label a dated, non-synchronous comparison.
- **Returns:** DCF value/price upside is a valuation gap, not an annual IBM expected return. Portfolio covariance needs aligned monthly IBM total-return/adjusted-price history and a separately justified return estimate.
- **Model risk:** Project 1 uses a provisional diluted-share proxy, qualified beta/debt-cost evidence, analyst tax/cash/terminal assumptions, no Financing fair-value adjustment, and high terminal-value weight. Project 2 uses historical arithmetic estimates, in-sample optimizations, revised vendor histories, ETF/IBM issuer overlap, no taxes, and no approved concentration cap.
- **Code/data:** Project 1 imports assume `model` on the Python path; namespacing is needed before reuse. The CSV windows are distinct snapshots and must not be silently spliced. Both apps are complete interfaces; a new app should reuse calculations rather than embed two UIs.
