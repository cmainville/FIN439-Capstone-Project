# Phase 01 financial architecture

**Scope:** A general Python/Streamlit investment workbench with IBM and Portfolio D as the frozen, graded reference case. This broader product scope was directed by the student on 2026-11-30. The deterministic engines exist; the Streamlit UI, live data retrieval, and Purdue GenAI Studio calls belong to Phase 02. The [consolidated requirements](../requirements/capstone-requirements.md) govern the build.

## Modes and data flow

```text
Investor mandate + aligned adjusted prices -> portfolio estimates/optimizer -> original portfolio
Manual company facts + analyst drivers -> IBM or standard FCFF DCF -> per-share range
Original portfolio + funded trade + DCF result -> same-sample comparison -> decision gates
Phase 02: one shared AI interface -> validated finding -> AI evidence gate
All gates + human judgment -> investment action AND system-use recommendation
```

**Example mode** calls the copied Project 1 IBM model and original Project 2 five-ETF engine. It reproduces IBM $145.13/$182.29/$224.28 and Portfolio D 13.74% arithmetic return/13.27% volatility with `REVIEW HOLD`. Example IBM 0%, 5%, 10% direct weights are funded from VTI and are **hypothetical allocations only**. No aligned IBM price history is supplied by the frozen Project 2 CSV, so their risk/return comparison is unavailable until validated data arrive. The September 1 IBM valuation, September 30 ETF observation cutoff, and October 22 retrieval are separate dates. The combined inherited case is illustrative and **not decision-ready**.

**Custom mode** accepts a user mandate, complete monthly adjusted-price table, manual operating-company DCF inputs, and an explicit funding trade. `workbench/portfolio.py` uses the Project 2 annual arithmetic mean and sample-covariance conventions; SciPy's constrained optimizer replaces grid enumeration for flexible universes. The original `portfolio_engine.py` grid remains unchanged for regression. `workbench/dcf.py` calculates a year-end FCFF DCF and bear/base/bull cases from explicitly supplied assumptions. It is **not** an integrated three-statement model and rejects financial institutions. Phase 02 will add retrieval and a usable interface; no live company facts are invented in Phase 01.

## Mandate and finance rules

`InvestorMandate` contains capital, objective, horizon, qualitative risk tolerance, annual return objective, eligible tickers, named stock tickers, optional stock/position/volatility caps, and benchmark. Capital determines illustrative dollar transaction costs; the return objective, universe, and explicit caps affect feasibility. Objective, horizon, and risk tolerance are disclosed context only until the investor sets numerical rules. No hidden risk-tolerance mapping or policy relaxation occurs. Custom mandates are independent of Project 2's approved five-ETF mandate.

Price input must have at least 13 consecutive monthly observations and more return observations than assets, one price per month, no gaps, duplicate dates, nonpositive prices, zero-volatility series, or silent filling. Every series must declare the same investor currency; no hidden FX conversion occurs. Returns and covariance use the same aligned rows for original/proposed comparisons; annual arithmetic return is **historical**, not forward expected return. Historical wealth uses monthly constant-weight rebalancing and monthly-observed maximum drawdown. The optimizer is long-only, fully invested, minimum variance subject to the explicit historical-return objective and position bounds; infeasible mandates are reported. Stress changes to estimated returns or volatility are hypothetical and preserve covariance correlations; they do not invent a stressed wealth/drawdown path. Turnover charges both buys and sells. ETF issuer look-through is unverified and never claimed as exact.

The custom DCF requires declared monetary and share units. It uses revenue growth, EBIT margin, tax, D&A, capex, and working-capital investment to derive FCFF. It discounts each year-end FCFF, grows final FCFF by `g` for terminal value, then bridges EV to equity with **cash above an explicit operating reserve**, debt, and optional other claims. It rejects missing/nonfinite inputs, nonpositive shares/price, unsupported business types, nonpositive terminal FCFF/equity value, and `g >= WACC`. Upside is `value/price - 1`; margin of safety is `1 - price/value`. Neither is an annual return estimate. IBM retains its separate, more detailed Financing/stub/share-count conventions and qualified assumptions.

## Material integration and decision gates

The equity DCF result (`ticker`, date, reference price, value per share, margin of safety) enters `workbench/decision.py` as a **material financial input**. The gate recomputes margin of safety to catch inconsistent values. An explicit editable minimum threshold changes fundamental eligibility. The simulator adds/increases/decreases/removes a position by transferring weight to/from a named funding asset; it never normalizes an invalid allocation. It compares both portfolios using one aligned sample and reports return-estimate, volatility, drawdown, concentration, turnover, mandate, and illustrative dollar-cost changes.

Separate gates cover data/date integrity, fundamental valuation, portfolio impact, mandate compliance, inherited implementation hold, and AI evidence review. An increased volatility estimate is disclosed but is **not** a hard failure without an explicit limit. Favorable valuation cannot override an invalid input, an unapproved IBM universe expansion, a mandate breach, or `REVIEW HOLD`. An actionable common analysis date requires independently verified data and matching valuation/reference-price dates; Phase 01 has no such IBM dataset. The gates return review posture, **not a final trade or system approval**.

`workbench/ai_contract.py` reserves one request/finding shape for Phase 02 strategist, equity-research, and synthesis roles. Purdue GenAI Studio will interpret source prose; Python retains all financial calculations and gate authority. Unsupported material AI findings block decision-ready status. No API call or AI output exists yet.

## Financial decisions still pending

1. Whether direct IBM or other individual stocks may amend the five-ETF example mandate; Portfolio D's conditional pilot and `REVIEW HOLD` remain unresolved.
2. An actionable common decision date, source/vintage of IBM and ETF adjusted prices, and policy for stale or revised data.
3. IBM valuation assumptions: WACC, cash reserve, Financing treatment, terminal drivers, share count, and updated filings/prices. The frozen Project 1 result remains a historical reference.
4. IBM annual return method distinct from DCF upside; sleeve funding other than the explicit example VTI cases; maximum stock allocation, concentration/volatility limits, transaction costs, and margin-of-safety threshold.
5. The student's eventual investment and system-use recommendations, and validation of Phase 02 AI findings. No student approval of these financial choices is recorded.
