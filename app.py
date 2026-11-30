"""FIN439 investment decision workbench. Run: streamlit run app.py."""
from __future__ import annotations

from dataclasses import replace
from datetime import date
import json
import os

import pandas as pd
import streamlit as st

import portfolio_engine as project2
from model.valuation import run_analysis as run_ibm_analysis
from workbench.ai import (AIError, api_key, available_models, call_purdue,
                          make_prompt, process_response)
from workbench.data import (fetch_sec_companyfacts, fetch_yahoo_adjusted,
                            recent_sec_facts, uploaded_monthly_prices, validate_ticker)
from workbench.dcf import DCFInputs, sensitivity, value_equity, value_scenarios
from workbench.decision import (DecisionPolicy, EvidenceStatus, adjust_allocation,
                                compare_allocation, decision_gates, ibm_reference_allocations)
from workbench.portfolio import (InvestorMandate, PriceHistory, assess, estimate,
                                  optimize_min_volatility, stress_estimates, weight_vector)
from workbench.reference import ibm_portfolio_d_evidence, ibm_reference, portfolio_d_reference


NAV = ("Overview", "Investor Profile", "Portfolio Builder", "Portfolio Analytics",
       "Equity Research", "Investment Simulator", "Decision Report", "Data and Methodology")


def initial_state() -> dict:
    """Pure initialization values; Streamlit keys persist across navigation."""
    return {"mode": "Example", "section": "Overview", "capital": 100000.0,
            "objective": "Long-term growth with a 6% historical-return objective",
            "horizon": 5, "risk_tolerance": "Moderate", "return_objective": 6.0,
            "eligible": "VTI,VXUS,XLE,IWM,IAU", "stock_tickers": "",
            "max_stock_enabled": False, "max_stock_pct": 10.0,
            "max_position_enabled": False, "max_position_pct": 100.0,
            "max_vol_enabled": False, "max_vol_pct": 20.0, "benchmark": "VTI",
            "weights": dict(project2.STUDENT_PROPOSED), "selected_ticker": "IBM",
            "proposal_ticker": "IBM", "proposal_is_stock": False, "proposal_pct": 0.0, "funding": "VTI",
            "mos_pct": 20.0, "vol_increase_enabled": False, "vol_increase_pct": 5.0,
            "cost_bps": 0.0, "ai_results": [], "ai_attempts": [], "ai_model": "", "manual_response": "",
            "research_text": "", "research_id": "", "research_date": date.today(),
            "ibm_wacc_shift": 0.0, "ibm_terminal_growth": 2.5,
            "dcf_ticker": "IBM", "dcf_as_of": date.today(), "dcf_source": "",
            "dcf_currency_unit": "USD millions", "dcf_shares_unit": "million shares",
            "dcf_business": "operating_company", "dcf_revenue": 0.0,
            "dcf_growth": "5,5,4,4,3", "dcf_margins": "15,15,15,15,15",
            "dcf_tax": 21.0, "dcf_da": "0,0,0,0,0", "dcf_capex": "0,0,0,0,0",
            "dcf_nwc": "0,0,0,0,0", "dcf_wacc": 10.0, "dcf_terminal": 2.0,
            "dcf_cash": 0.0, "dcf_reserve": 0.0, "dcf_debt": 0.0,
            "dcf_claims": 0.0, "dcf_shares": 0.0, "dcf_price": 0.0,
            "data_attested": False, "student_judgment": "Pending student review",
            "system_judgment": "Pending student review"}


def initialize() -> None:
    for key, value in initial_state().items():
        if key not in st.session_state:
            st.session_state[key] = value
    # Streamlit removes hidden-page widget state. Reattach named values before
    # rendering; buttons/form submitters are read-only transient widgets.
    for key in list(st.session_state):
        if not key.startswith(("models_", "call_", "paste_submit_", "FormSubmitter:")):
            st.session_state[key] = st.session_state[key]


def reset_example() -> None:
    for key in list(st.session_state):
        if key.startswith("weight_"):
            del st.session_state[key]
    for key, value in initial_state().items():
        st.session_state[key] = value


def use_weights(weights: dict[str, float]) -> None:
    st.session_state.weights = dict(weights)
    for ticker, amount in weights.items():
        st.session_state[f"weight_{st.session_state.mode}_{ticker}"] = amount * 100


def parse_tickers(text: str) -> tuple[str, ...]:
    values = tuple(validate_ticker(x) for x in text.split(",") if x.strip())
    if not values or len(values) != len(set(values)):
        raise ValueError("Provide unique, comma-separated eligible tickers.")
    return values


def current_mandate() -> InvestorMandate:
    if st.session_state.mode == "Example":
        # Keep the five-ETF Project 2 universe fixed; IBM needs amendment.
        return InvestorMandate(st.session_state.capital, st.session_state.objective,
                               int(st.session_state.horizon), st.session_state.risk_tolerance,
                               project2.RETURN_FLOOR, project2.TICKERS,
                               frozenset(), None, None, None, "VTI")
    return InvestorMandate(st.session_state.capital, st.session_state.objective,
                           int(st.session_state.horizon), st.session_state.risk_tolerance,
                           st.session_state.return_objective / 100,
                           parse_tickers(st.session_state.eligible),
                           frozenset(parse_tickers(st.session_state.stock_tickers)) if st.session_state.stock_tickers.strip() else frozenset(),
                           st.session_state.max_stock_pct / 100 if st.session_state.max_stock_enabled else None,
                           st.session_state.max_position_pct / 100 if st.session_state.max_position_enabled else None,
                           st.session_state.max_vol_pct / 100 if st.session_state.max_vol_enabled else None,
                           validate_ticker(st.session_state.benchmark) if st.session_state.benchmark.strip() else None)


def example_history() -> PriceHistory:
    return PriceHistory(project2.load_prices(), "Frozen Project 2 Yahoo adjusted-price snapshot",
                        date(2026, 10, 22), {t: "USD" for t in project2.TICKERS})


@st.cache_data(ttl=3600, show_spinner=False)
def live_prices(tickers: tuple[str, ...], start: date, end: date):
    return fetch_yahoo_adjusted(tickers, start, end, retrieved_at=date.today())


@st.cache_data(ttl=3600, show_spinner=False)
def sec_facts(ticker: str, user_agent: str):
    return fetch_sec_companyfacts(ticker, user_agent)


def active_history() -> PriceHistory | None:
    if st.session_state.mode == "Example":
        return st.session_state.get("example_joint_history", example_history())
    return st.session_state.get("custom_history")


def active_weights(history: PriceHistory) -> dict[str, float]:
    weights = st.session_state.weights
    return {t: float(weights.get(t, 0.0)) for t in history.prices.columns}


def pct(value: float) -> str:
    return f"{value:.2%}"


def page_overview() -> None:
    st.title("Investment decision workbench")
    st.caption("FIN43900 capstone · educational analysis, not investment advice")
    st.write("Build a portfolio, inspect historical risk, evaluate a stock, and test a funded allocation change. Financial calculations and decision gates are deterministic. AI findings require source checks and human review.")
    if st.session_state.mode == "Example":
        ibm, p2 = ibm_reference(), portfolio_d_reference()
        a, b, c = st.columns(3)
        a.metric("IBM base intrinsic value", f"${ibm['value_per_share']:.2f}")
        b.metric("Portfolio D historical return", pct(p2["portfolio_d"]["return"]))
        c.metric("Portfolio D volatility", pct(p2["portfolio_d"]["volatility"]))
        st.error("Reference case: REVIEW HOLD. IBM valuation and ETF sample have different dates; direct IBM is outside the original mandate. No actionable integrated recommendation is implied.")
    else:
        st.info("Custom mode accepts your mandate, aligned adjusted prices, weights, and sourced valuation inputs. Data availability and review status remain visible in the report.")
    st.markdown("**Workflow:** Profile → Builder → Analytics → Research → Simulator → Decision Report")


def page_profile() -> None:
    st.title("Investor Profile")
    st.button("Reset to original Project 2 mandate", on_click=reset_example)
    st.number_input("Investment capital (USD)", min_value=1.0, step=1000.0, key="capital")
    st.text_input("Investment objective", key="objective")
    st.number_input("Investment horizon (years)", min_value=1, max_value=100, key="horizon")
    st.selectbox("Risk tolerance (qualitative only)", ["Low", "Moderate", "High"], key="risk_tolerance")
    if st.session_state.mode == "Custom":
        st.number_input("Annual historical-return objective (%)", min_value=-100.0, max_value=100.0, key="return_objective")
    else:
        st.write("Original Project 2 historical-return floor: 6% (fixed in example mode).")
    if st.session_state.mode == "Custom":
        st.text_input("Eligible investment universe (comma-separated tickers)", key="eligible")
        st.text_input("Direct stock tickers within the eligible universe", key="stock_tickers")
        for label, flag, value in (("Direct stock cap", "max_stock_enabled", "max_stock_pct"),
                                   ("Position cap", "max_position_enabled", "max_position_pct"),
                                   ("Annual volatility limit", "max_vol_enabled", "max_vol_pct")):
            st.checkbox(f"Enforce {label.lower()}", key=flag)
            if st.session_state[flag]:
                st.number_input(f"{label} (%)", min_value=0.01, max_value=100.0, key=value)
        st.text_input("Benchmark ticker (must be in aligned data)", key="benchmark")
    else:
        st.warning("Original Project 2 eligible universe: VTI, VXUS, XLE, IWM, IAU. IBM is an unapproved hypothetical amendment. REVIEW HOLD persists.")
    try:
        mandate = current_mandate()
        st.success(f"Mandate: ${mandate.capital:,.0f}; {mandate.horizon_years} years; {mandate.annual_return_objective:.1%} historical-return objective; benchmark {mandate.benchmark or 'none'}.")
        st.caption("Objective, horizon and qualitative risk tolerance provide context. Only explicit numeric fields constrain optimization and gates.")
    except ValueError as exc:
        st.error(str(exc))


def page_builder() -> None:
    st.title("Portfolio Builder")
    if st.session_state.mode == "Example":
        st.button("Load Portfolio D", on_click=use_weights, args=(project2.STUDENT_PROPOSED,))
        st.write("Frozen five-ETF Portfolio D. The original Project 2 optimizer and REVIEW HOLD remain preserved.")
    else:
        st.subheader("Price data")
        source_choice = st.radio("Source", ["Upload monthly adjusted-price CSV", "Yahoo Finance adjusted prices"], horizontal=True, key="price_source_choice")
        if source_choice.startswith("Upload"):
            uploaded = st.file_uploader("CSV with Date and one column per ticker; ≥13 consecutive months", type="csv")
            source_label = st.text_input("Source and transformation note", value="User-supplied adjusted monthly prices", key="upload_source_label")
            original_retrieval = st.date_input("Original source retrieval date (distinct from upload date)", date.today(), key="upload_retrieval")
            if uploaded is not None and st.button("Validate uploaded prices"):
                try:
                    st.session_state.custom_history = uploaded_monthly_prices(pd.read_csv(uploaded), source=source_label,
                                                                                retrieved_at=original_retrieval)
                    st.success("Validated complete monthly adjusted prices.")
                except (ValueError, TypeError) as exc:
                    st.error(str(exc))
        else:
            start = st.date_input("History start", date(2021, 1, 1), key="live_start")
            end = st.date_input("History end (exclusive)", date.today(), key="live_end")
            if st.button("Fetch and validate live prices"):
                try:
                    history, provenance = live_prices(parse_tickers(st.session_state.eligible), start, end)
                    st.session_state.custom_history = history
                    st.session_state.price_provenance = provenance
                    st.success(f"{provenance.aligned_months} common completed months; dropped per ticker: {provenance.dropped_months}.")
                except Exception as exc:
                    st.error(f"Price retrieval/validation failed: {exc}")
        if st.session_state.get("custom_history") is not None:
            st.caption(f"Active sample: {st.session_state.custom_history.source}; through {st.session_state.custom_history.prices.index[-1].date()}")
    history = active_history()
    if history is None:
        st.info("Load valid price history to edit portfolio weights.")
        return
    st.subheader("Manual weights")
    proposed = {}
    for ticker in history.prices.columns:
        key = f"weight_{st.session_state.mode}_{ticker}"
        if key not in st.session_state:
            st.session_state[key] = float(st.session_state.weights.get(ticker, 0) * 100)
        proposed[ticker] = st.number_input(f"{ticker} weight (%)", 0.0, 100.0,
                                            step=1.0, key=key) / 100
    if st.button("Validate and save weights"):
        try:
            weight_vector(proposed, tuple(history.prices.columns))
            st.session_state.weights = proposed
            st.success("Saved fully invested, long-only portfolio.")
        except ValueError as exc:
            st.error(str(exc))
    st.caption(f"Entered total: {sum(proposed.values()):.2%}. Invalid totals are rejected, not normalized.")
    st.subheader("Minimum-volatility alternative")
    if st.button("Calculate constrained minimum-volatility portfolio"):
        try:
            result = optimize_min_volatility(estimate(history), current_mandate())
            st.write(result if not result["feasible"] else {k: round(v, 4) for k, v in result["weights"].items()})
            if result["feasible"]:
                st.session_state.optimized_weights = result["weights"]
        except (ValueError, RuntimeError) as exc:
            st.error(str(exc))
    if "optimized_weights" in st.session_state:
        st.button("Use optimized weights", on_click=use_weights,
                  args=(st.session_state.optimized_weights,))
    ai_panel("strategist", question="Suggest a risk-aware eligible universe and qualitative risks for this investor mandate.",
             evidence={"mandate": f"Eligible tickers: {current_mandate().eligible_universe}; objective: {st.session_state.objective}; horizon: {st.session_state.horizon} years; risk tolerance: {st.session_state.risk_tolerance}"},
             eligible=set(history.prices.columns) & set(current_mandate().eligible_universe))


def page_analytics() -> None:
    st.title("Portfolio Analytics")
    history = active_history()
    if history is None:
        st.info("Provide price history in Portfolio Builder.")
        return
    try:
        estimates, mandate = estimate(history), current_mandate()
        result = assess(active_weights(history), estimates, mandate)
        a, b, c = st.columns(3)
        a.metric("Historical arithmetic return / year", pct(result["verdict"]["annual_return"]))
        b.metric("Annualized volatility", pct(result["verdict"]["annual_volatility"]))
        c.metric("Monthly-observed max drawdown", pct(result["maximum_drawdown"]))
        st.caption(f"{result['sample']['returns']} aligned monthly returns, {result['sample']['start']}–{result['sample']['end']}; source: {history.source}; retrieved {history.retrieved_at}. Historical reconstruction, not an out-of-sample backtest or forecast.")
        st.dataframe(pd.DataFrame({"weight": result["weights"], "USD exposure": result["illustrative_dollar_allocations"]}).style.format({"weight": "{:.1%}", "USD exposure": "${:,.0f}"}))
        st.line_chart(pd.Series(result["wealth_path_per_dollar"], index=result["wealth_dates"], name="Growth of $1; constant monthly weights"))
        st.write("Benchmark:", result["benchmark"])
        st.write("Largest direct position:", result["largest_position"], "· Herfindahl concentration:", f"{result['herfindahl_concentration']:.3f}")
        st.write("Correlation matrix")
        st.dataframe(pd.DataFrame(estimates.correlations, index=estimates.tickers, columns=estimates.tickers).style.format("{:.2f}"))
        st.write("Mandate:", "PASS" if result["verdict"]["pass"] else "; ".join(result["verdict"]["reasons"]))
        if st.session_state.mode == "Example":
            st.error("Project 2 implementation status: REVIEW HOLD. This remains separate from numerical mandate checks.")
        st.subheader("Illustrative estimate stress")
        shock_ticker = st.selectbox("Asset to stress", estimates.tickers)
        shock = st.slider("Annual arithmetic return shock (percentage points)", -30, 30, -10)
        factor = st.slider("Volatility multiplier", 1.0, 3.0, 1.5, 0.1)
        stressed = assess(active_weights(history), stress_estimates(estimates,
                            {shock_ticker: shock / 100}, {shock_ticker: factor}), mandate)
        st.write(f"Stressed return estimate {pct(stressed['verdict']['annual_return'])}; volatility {pct(stressed['verdict']['annual_volatility'])}. Hypothetical moment shock; no historical stressed drawdown is claimed.")
    except (ValueError, RuntimeError) as exc:
        st.error(str(exc))


def dcf_form() -> None:
    st.subheader("Standard operating-company FCFF DCF")
    st.caption("Manual reported inputs and analyst assumptions. No missing value is silently filled. Monetary amounts and shares must share a scale, e.g. USD millions / million shares.")
    with st.form("dcf"):
        ticker = st.text_input("Ticker", key="dcf_ticker")
        as_of = st.date_input("Valuation and reference-price as-of date", key="dcf_as_of")
        source = st.text_input("Source / filing / price provenance (required)", key="dcf_source")
        unit = st.text_input("Currency unit", key="dcf_currency_unit")
        shares_unit = st.text_input("Shares unit", key="dcf_shares_unit")
        business = st.selectbox("Business type", ["operating_company", "financial_institution", "other_unsupported"], key="dcf_business")
        revenue = st.number_input("Latest reported revenue", min_value=0.0, key="dcf_revenue")
        growth = st.text_input("Forecast revenue growth by year (%, comma separated)", key="dcf_growth")
        margins = st.text_input("Forecast EBIT margin by year (%, comma separated)", key="dcf_margins")
        tax = st.number_input("Tax rate (%)", min_value=0.0, max_value=100.0, key="dcf_tax")
        da = st.text_input("D&A by year", key="dcf_da")
        capex = st.text_input("Capex by year", key="dcf_capex")
        nwc = st.text_input("Working capital investment by year", key="dcf_nwc")
        wacc = st.number_input("WACC (%)", min_value=0.01, max_value=100.0, key="dcf_wacc")
        terminal = st.number_input("Terminal growth (%)", min_value=-99.0, max_value=99.0, key="dcf_terminal")
        cash = st.number_input("Cash", min_value=0.0, key="dcf_cash")
        reserve = st.number_input("Operating cash reserve", min_value=0.0, key="dcf_reserve")
        debt = st.number_input("Debt", min_value=0.0, key="dcf_debt")
        claims = st.number_input("Other claims", min_value=0.0, key="dcf_claims")
        shares = st.number_input("Diluted shares", min_value=0.0, key="dcf_shares")
        price = st.number_input("Reference share price", min_value=0.0, key="dcf_price")
        submitted = st.form_submit_button("Calculate sourced DCF")
    if submitted:
        try:
            def numbers(value: str, scale: float = 1.0):
                return tuple(float(x.strip()) / scale for x in value.split(","))
            inputs = DCFInputs(validate_ticker(ticker), as_of, source, unit, shares_unit,
                               revenue, numbers(growth, 100), numbers(margins, 100), tax / 100,
                               numbers(da), numbers(capex), numbers(nwc), wacc / 100,
                               terminal / 100, cash, reserve, debt, shares, price, claims, business)
            base = value_equity(inputs)
            # Explicit illustrative sensitivities; analyst may edit every base driver.
            cases = {"bear": replace(inputs, revenue_growth=tuple(x - .02 for x in inputs.revenue_growth),
                                     operating_margins=tuple(x - .02 for x in inputs.operating_margins)),
                     "base": inputs,
                     "bull": replace(inputs, revenue_growth=tuple(x + .02 for x in inputs.revenue_growth),
                                     operating_margins=tuple(x + .02 for x in inputs.operating_margins))}
            scenarios = value_scenarios(cases)
            st.session_state.dcf_inputs = inputs
            st.session_state.dcf_result = base
            st.session_state.dcf_scenarios = scenarios
            st.success("DCF calculated. Bear/bull illustrate ±2 percentage points to growth and EBIT margin, not probabilities or approved forecasts.")
        except (ValueError, TypeError) as exc:
            st.error(str(exc))
    if "dcf_result" in st.session_state:
        result = st.session_state.dcf_result
        st.metric("Base intrinsic value / share", f"${result['value_per_share']:.2f}")
        st.write("Bear/base/bull:", {k: round(v["value_per_share"], 2) for k, v in st.session_state.dcf_scenarios.items()})
        st.write(f"Reference ${result['reference_price']:.2f}; upside {pct(result['valuation_upside'])}; margin of safety {pct(result['margin_of_safety'])}. Neither is an annual return forecast.")
        st.dataframe(pd.DataFrame(result["forecast"]))
        st.write("Enterprise-to-equity bridge:", {k: result[k] for k in ("pv_explicit_fcff", "pv_terminal", "enterprise_value", "excess_cash", "debt", "other_claims", "equity_value", "diluted_shares")})
        inp = st.session_state.dcf_inputs
        grid = sensitivity(inp, (inp.wacc - .01, inp.wacc, inp.wacc + .01),
                           (inp.terminal_growth - .01, inp.terminal_growth, inp.terminal_growth + .01))
        st.dataframe(pd.DataFrame(grid))


def page_research() -> None:
    st.title("Equity Research")
    st.text_input("Selected stock ticker", key="selected_ticker")
    if st.session_state.mode == "Example" and st.session_state.selected_ticker.upper() == "IBM":
        ref = ibm_reference()
        st.write("IBM operating model: Software, Consulting and Infrastructure generate operating cash flow; Financing is treated separately in the Project 1 equity bridge.")
        st.write(f"Frozen Project 1 IBM detailed model, as of {ref['as_of']}. Source price ${ref['price']:.2f}; low/base/high intrinsic values: "
                 f"${ref['values_per_share']['low']:.2f} / ${ref['value_per_share']:.2f} / ${ref['values_per_share']['high']:.2f}.")
        st.write(f"WACC {pct(ref['wacc'])}; margin of safety {pct(ref['margin_of_safety'])}; DCF upside {pct(ref['valuation_upside'])}.")
        st.write("**Illustrative edits to frozen September 1 assumptions**")
        wacc_shift = st.slider("WACC shift (percentage points)", min_value=-1.0, max_value=1.0,
                               step=0.1, key="ibm_wacc_shift")
        terminal_growth = st.slider("Terminal growth (%)", min_value=2.0, max_value=3.0,
                                    step=0.1, key="ibm_terminal_growth")
        if st.button("Recalculate detailed IBM model"):
            try:
                analysis = run_ibm_analysis(case="base", overrides={"wacc_shift": wacc_shift / 100,
                                                                      "terminal_growth": terminal_growth / 100})
                value = analysis["dcf"]["bridge"]["value_per_share"]
                st.session_state.ibm_analysis = analysis
                st.session_state.ibm_adjusted_valuation = {**ref, "value_per_share": value,
                    "margin_of_safety": 1 - ref["price"] / value,
                    "valuation_upside": value / ref["price"] - 1}
                st.success(f"Edited IBM value: ${value:.2f}/share, still dated {ref['as_of']}.")
            except (ValueError, AssertionError) as exc:
                st.error(str(exc))
        analysis = st.session_state.get("ibm_analysis") or run_ibm_analysis(case="base")
        tab1, tab2, tab3, tab4 = st.tabs(["Forecast statements", "FCFF and bridge", "WACC and sensitivity", "Sources and checks"])
        with tab1:
            st.json(analysis["rows"])
        with tab2:
            st.json(analysis["dcf"])
        with tab3:
            st.json({"wacc_build": analysis["wacc_build"], "sensitivity": analysis["sensitivity"],
                     "driver_sensitivity": analysis["driver_sensitivity"]})
        with tab4:
            st.json({"inputs": analysis["inputs"], "checks": analysis["checks"]})
        st.warning("These frozen assumptions and the September 1 price require refresh for an actionable current case.")
    st.subheader("SEC reported facts (optional live lookup)")
    if st.session_state.mode == "Custom":
        st.text_area("Company overview from a named source (optional; no generated facts)", key="company_overview")
        st.text_input("Overview source and date", key="company_overview_source")
    if st.button("Fetch SEC companyfacts"):
        try:
            data = sec_facts(validate_ticker(st.session_state.selected_ticker), os.environ.get("SEC_USER_AGENT", ""))
            st.session_state.sec_data = data
        except Exception as exc:
            st.error(f"SEC lookup unavailable: {exc}")
    if "sec_data" in st.session_state:
        data = st.session_state.sec_data
        st.write(data["company"], "·", data["url"])
        st.dataframe(pd.DataFrame(recent_sec_facts(data)))
        st.caption("SEC facts are reported filing data. Select the relevant period and validate definitions before manually entering DCF assumptions. Facts are not auto-filled into the DCF.")
    dcf_form()
    st.subheader("AI fundamental research")
    st.text_input("Source ID (e.g., IBM-10K-2026, include filing date)", key="research_id")
    st.date_input("Source filing / publication date", key="research_date")
    st.text_area("Paste dated disclosure excerpt for AI analysis", key="research_text", height=130)
    if st.session_state.research_text.strip() and st.session_state.research_id.strip():
        evidence = {st.session_state.research_id: f"Source date: {st.session_state.research_date}. {st.session_state.research_text}"}
        ai_panel("equity_research", question=f"Identify material risks and contradictory evidence for {st.session_state.selected_ticker}.", evidence=evidence)
    else:
        st.info("Supply a dated, attributable disclosure excerpt to enable source-checked AI research.")


def ai_panel(role: str, *, question: str, evidence: dict[str, str], eligible: set[str] | None = None) -> None:
    st.subheader({"strategist": "AI-assisted portfolio candidates", "equity_research": "AI research review", "synthesis": "AI explanation"}[role])
    prompt = make_prompt(role, question=question, evidence=evidence)
    st.code(prompt, language="text")
    st.caption("Exact prompt is shown for API use or manual fallback. Responses are validated before review; AI never changes financial calculations or mandate gates.")
    key = api_key()
    if key:
        if st.button("Discover available Purdue models", key=f"models_{role}"):
            try:
                st.session_state.models = available_models(key)
            except AIError as exc:
                st.error(str(exc))
        if st.session_state.get("models"):
            st.selectbox("Purdue account-available model", st.session_state.models, key=f"model_{role}")
        else:
            st.text_input("Purdue model ID (verify against account models)", key=f"model_{role}")
        if st.button("Call Purdue GenAI Studio", key=f"call_{role}"):
            try:
                model = st.session_state[f"model_{role}"]
                raw = call_purdue(prompt, model, key)
                st.session_state.ai_attempts.append({"origin": "api", "model": model, "prompt": prompt,
                                                      "response": raw, "date": date.today().isoformat(),
                                                      "validation": "pending"})
                result = process_response(prompt, raw, origin="api", model=model, role=role,
                                          evidence=evidence, eligible_tickers=eligible)
                st.session_state.ai_attempts[-1]["validation"] = "passed"
                st.session_state.ai_results.append(result)
                st.success("Actual API response passed structural and source-excerpt checks; human review remains required.")
            except (AIError, ValueError) as exc:
                if st.session_state.ai_attempts and st.session_state.ai_attempts[-1].get("validation") == "pending":
                    st.session_state.ai_attempts[-1]["validation"] = f"failed: {exc}"
                st.error(str(exc))
    else:
        st.info("Purdue API credentials are absent. Deterministic analysis remains available; required AI review stays pending.")
    st.text_input("Manual fallback: actual AI tool and exposed model/version", key=f"manual_model_{role}")
    st.text_area("Manual fallback: paste actual AI JSON response", key=f"paste_{role}")
    if st.button("Validate pasted response", key=f"paste_submit_{role}"):
        try:
            raw = st.session_state[f"paste_{role}"]
            model = st.session_state[f"manual_model_{role}"].strip()
            if not model:
                raise ValueError("Identify the actual manual AI tool and exposed model/version; do not guess.")
            st.session_state.ai_attempts.append({"origin": "manual", "model": model, "prompt": prompt,
                                                  "response": raw, "date": date.today().isoformat(),
                                                  "validation": "pending"})
            result = process_response(prompt, raw, origin="manual",
                                      model=model, role=role,
                                      evidence=evidence, eligible_tickers=eligible)
            st.session_state.ai_attempts[-1]["validation"] = "passed"
            st.session_state.ai_results.append(result)
            st.success("Manual output validated; provenance and human disposition remain required.")
        except (AIError, ValueError) as exc:
            if st.session_state.ai_attempts and st.session_state.ai_attempts[-1].get("validation") == "pending":
                st.session_state.ai_attempts[-1]["validation"] = f"failed: {exc}"
            st.error(str(exc))
    for index, result in enumerate(st.session_state.ai_results):
        if not result.prompt.startswith(f"Role: {role}."):
            continue
        with st.expander(f"{result.origin} response #{index + 1} · {result.model}"):
            st.code(result.response, language="json")
            for j, finding in enumerate(result.validated["findings"]):
                st.write(f"{finding['claim']} — {finding['evidence_id']}: “{finding['excerpt']}”")
                choice = st.selectbox("Your review", ["pending", "accepted", "qualified", "corrected", "rejected"],
                                      index=["pending", "accepted", "qualified", "corrected", "rejected"].index(finding["disposition"]),
                                      key=f"disposition_{index}_{j}")
                finding["disposition"] = choice
                if choice in {"qualified", "corrected", "rejected"}:
                    finding["review_note"] = st.text_input("Reason / correction", key=f"reason_{index}_{j}")
                else:
                    finding.pop("review_note", None)


def ai_evidence_status() -> str:
    research = [r for r in st.session_state.ai_results if r.prompt.startswith("Role: equity_research.")]
    if not research:
        return "pending"
    findings = [f for r in research for f in r.validated["findings"] if f["material"]]
    if not findings or any(f["disposition"] == "pending" for f in findings):
        return "pending"
    for index, result in enumerate(st.session_state.ai_results):
        if not result.prompt.startswith("Role: equity_research."):
            continue
        for j, finding in enumerate(result.validated["findings"]):
            if finding["material"] and finding["disposition"] in {"qualified", "corrected", "rejected"} and not finding.get("review_note", "").strip():
                return "pending"
    if any(f["disposition"] == "rejected" for f in findings):
        return "unsupported"
    return "accepted"


def simulated() -> tuple[dict, dict, EvidenceStatus] | None:
    history = active_history()
    if history is None:
        return None
    estimates = estimate(history)
    mandate = current_mandate()
    before = active_weights(history)
    target = validate_ticker(st.session_state.proposal_ticker)
    after = adjust_allocation(before, target, st.session_state.proposal_pct / 100,
                              validate_ticker(st.session_state.funding), estimates.tickers)
    comparison = compare_allocation(before, after, estimates, mandate, st.session_state.cost_bps)
    if st.session_state.mode == "Example":
        evidence = replace(ibm_portfolio_d_evidence(), ai_review_status=ai_evidence_status())
    else:
        valuation = st.session_state.get("dcf_result")
        valuation_date = date.fromisoformat(valuation["as_of"]) if valuation else None
        evidence = EvidenceStatus(date.today(), valuation_date, valuation_date,
                                  st.session_state.data_attested, None, ai_evidence_status(),
                                  valuation["reference_price"] if valuation else None)
    return comparison, {"estimates": estimates, "mandate": mandate, "target": target}, evidence


def decision_result() -> tuple[dict, dict] | None:
    item = simulated()
    if item is None:
        return None
    comparison, context, evidence = item
    valuation = (st.session_state.get("ibm_adjusted_valuation", ibm_reference()) if st.session_state.mode == "Example" and context["target"] == "IBM"
                 else st.session_state.get("dcf_result"))
    is_stock = context["target"] in context["mandate"].stock_tickers or context["target"] == "IBM"
    if st.session_state.mode == "Custom":
        is_stock = st.session_state.proposal_is_stock
        if is_stock and context["target"] not in context["mandate"].stock_tickers:
            raise ValueError("Declare the proposed direct stock in Investor Profile to apply the stock cap and DCF gate.")
    policy = DecisionPolicy(st.session_state.mos_pct / 100,
                            st.session_state.vol_increase_pct / 100 if st.session_state.vol_increase_enabled else None,
                            st.session_state.cost_bps)
    gates = decision_gates(comparison, context["mandate"], policy, evidence,
                           context["estimates"], valuation, context["target"], is_stock)
    return comparison, {"context": context, "evidence": evidence, "valuation": valuation, "gates": gates}


def page_simulator() -> None:
    st.title("Investment Simulator")
    st.caption("Move weight between a selected investment and one funding asset. Both portfolios use one aligned monthly sample. Direct weights do not measure ETF issuer look-through.")
    history = active_history()
    if history is None:
        st.info("Load price history first.")
        return
    tickers = tuple(history.prices.columns)
    if st.session_state.mode == "Example":
        st.write("Illustrative IBM weights funded from VTI:", ibm_reference_allocations())
        st.warning("Frozen Project 2 prices lack IBM. Live aligned prices allow illustrative risk comparisons, but cannot resolve the dated valuation, policy amendment or REVIEW HOLD.")
        if st.button("Fetch aligned IBM and five ETF prices for illustrative comparison"):
            try:
                joint, provenance = live_prices((*project2.TICKERS, "IBM"), date(2021, 10, 1), date.today())
                st.session_state.example_joint_history = joint
                st.session_state.price_provenance = provenance
                st.success(f"{provenance.aligned_months} common months; sample reductions: {provenance.dropped_months}.")
                st.rerun()
            except Exception as exc:
                st.error(f"Aligned IBM data unavailable: {exc}")
        if "example_joint_history" in st.session_state:
            st.select_slider("Illustrative IBM weight, funded from VTI", options=[0, 5, 10], key="example_ibm_pct")
            st.session_state.proposal_ticker = "IBM"
            st.session_state.proposal_pct = float(st.session_state.example_ibm_pct)
            st.session_state.funding = "VTI"
        else:
            st.caption("0% IBM remains the frozen ETF-only comparison. Fetch data before evaluating 5% or 10%.")
    if st.session_state.proposal_ticker not in tickers:
        st.session_state.proposal_ticker = tickers[0]
    if not (st.session_state.mode == "Example" and "example_joint_history" in st.session_state):
        st.selectbox("Investment to add, increase, decrease or remove", tickers, key="proposal_ticker")
        st.slider("Target weight (%)", 0.0, 100.0, key="proposal_pct")
        if st.session_state.mode == "Custom":
            st.checkbox("Proposed security is a direct stock (verify classification; requires DCF)", key="proposal_is_stock")
    if st.session_state.funding not in tickers:
        st.session_state.funding = tickers[0]
    if not (st.session_state.mode == "Example" and "example_joint_history" in st.session_state):
        st.selectbox("Funding / reinvestment asset", tickers, key="funding")
    st.number_input("Illustrative transaction costs (basis points on traded value)", 0.0, 1000.0, key="cost_bps")
    st.number_input("Illustrative minimum margin of safety (%)", 0.0, 100.0, key="mos_pct")
    st.checkbox("Enforce incremental volatility limit", key="vol_increase_enabled")
    if st.session_state.vol_increase_enabled:
        st.number_input("Maximum volatility increase (percentage points)", 0.0, 100.0, key="vol_increase_pct")
    try:
        result = decision_result()
        if result:
            comparison, info = result
            st.dataframe(pd.DataFrame({"original": comparison["original"]["weights"],
                                       "proposed": comparison["proposed"]["weights"]}).style.format("{:.1%}"))
            st.write("Annual historical arithmetic return change:", pct(comparison["annual_return_change"]))
            st.write("Annualized volatility change:", pct(comparison["annual_volatility_change"]))
            st.write("Monthly-observed drawdown change:", pct(comparison["drawdown_change"]))
            st.write("Turnover and illustrative cost:", comparison["turnover"])
            st.write("Decision gates:", info["gates"]["gates"])
            if st.session_state.mode == "Example":
                st.caption("0% IBM is the original ETF-only portfolio. 5%/10% IBM cannot be risk-estimated from frozen ETF-only history.")
    except (ValueError, RuntimeError) as exc:
        st.error(str(exc))


def report_markdown(comparison: dict | None, info: dict | None) -> str:
    lines = ["# Investment committee workbench report", "", "AI tools: Codex assisted development; Purdue GenAI Studio is configured for source-checked research. Actual research status is stated below.",
             "The student owns the analysis and decision; final judgment is pending explicit student review. Educational analysis, not investment advice.", "",
             f"Mode: {st.session_state.mode}; generated {date.today().isoformat()}",
             f"Mandate objective: {st.session_state.objective}; horizon {st.session_state.horizon} years; qualitative risk tolerance {st.session_state.risk_tolerance}.",
             f"Student investment judgment: {st.session_state.student_judgment}",
             f"Student system-use judgment: {st.session_state.system_judgment}", ""]
    if comparison and info:
        lines += [f"Price source: {info['context']['estimates'].source}; observed {info['context']['estimates'].observation_start}–{info['context']['estimates'].observation_end}; retrieved {info['context']['estimates'].retrieved_at}.",
                  f"Original weights: {comparison['original']['weights']}", f"Proposed weights: {comparison['proposed']['weights']}",
                  f"Historical annual arithmetic return: {comparison['original']['verdict']['annual_return']:.4%} → {comparison['proposed']['verdict']['annual_return']:.4%}.",
                  f"Annualized volatility: {comparison['original']['verdict']['annual_volatility']:.4%} → {comparison['proposed']['verdict']['annual_volatility']:.4%}.",
                  f"AI evidence status: {info['evidence'].ai_review_status}.",
                  f"Deterministic status: {info['gates']['candidate_status']}; system posture: {info['gates']['system_use_posture']}.",
                  "", "## Gates"]
        lines += [f"- {key}: {value}" for key, value in info["gates"]["gates"].items()]
    else:
        lines += ["Financial comparison unavailable; provide aligned prices and a valid funded proposal."]
        if st.session_state.mode == "Example":
            ibm, p2 = ibm_reference(), portfolio_d_reference()
            lines += [f"Frozen IBM as-of {ibm['as_of']}: bear/base/bull ${ibm['values_per_share']['low']:.2f} / ${ibm['value_per_share']:.2f} / ${ibm['values_per_share']['high']:.2f}; reference price ${ibm['price']:.2f}.",
                      f"Frozen Portfolio D through {p2['observation_end']}: annual historical return {p2['portfolio_d']['return']:.4%}; volatility {p2['portfolio_d']['volatility']:.4%}; {p2['process']['status']}.",
                      "Blocked: IBM has no frozen aligned monthly prices; valuation/sample dates conflict; direct IBM needs a mandate amendment; AI evidence review is pending."]
    lines += ["", "## Limitations and conditions", "Historical returns are not forecasts. DCF upside is not an annual return. Direct holdings exclude unverified ETF issuer look-through.",
              f"Student notes / conditions / reversal triggers / committee ask: {st.session_state.get('decision_notes', '').strip() or 'Pending student review.'}",
              "A final investment action and system approval require student review and documented validation."]
    return "\n".join(lines) + "\n"


def page_decision() -> None:
    st.title("Decision Report")
    st.caption("Calculated suggestions are separate from the student's final investment and system-use judgments.")
    result = None
    try:
        result = decision_result()
    except (ValueError, RuntimeError) as exc:
        st.warning(f"Integrated comparison unavailable: {exc}")
    comparison, info = result if result else (None, None)
    if info:
        st.subheader(info["gates"]["candidate_status"])
        st.write("System-use posture:", info["gates"]["system_use_posture"])
        st.dataframe(pd.DataFrame([{"gate": k, "result": v} for k, v in info["gates"]["gates"].items()]), hide_index=True)
        st.write("Original and proposed mandate:", comparison["original"]["verdict"], comparison["proposed"]["verdict"])
    else:
        st.error("Decision-ready status blocked because an integrated financial comparison is unavailable.")
        if st.session_state.mode == "Example":
            ibm, p2 = ibm_reference(), portfolio_d_reference()
            st.write(f"Frozen IBM base ${ibm['value_per_share']:.2f} vs ${ibm['price']:.2f} reference, dated {ibm['as_of']}.")
            st.write(f"Frozen Portfolio D historical return {pct(p2['portfolio_d']['return'])}, volatility {pct(p2['portfolio_d']['volatility'])}, through {p2['observation_end']}.")
            st.error("REVIEW HOLD · IBM outside original mandate · no frozen IBM risk sample · date mismatch · AI review pending")
    st.write("AI research status:", ai_evidence_status())
    st.checkbox("I have independently checked the input provenance and common date (does not clear inherited holds)", key="data_attested")
    st.selectbox("Student investment action (record only after review)",
                 ["Pending student review", "Initiate", "Increase", "Reduce", "Maintain", "Watch/defer", "Reject"], key="student_judgment")
    st.selectbox("Student system-use judgment (record only after review)",
                 ["Pending student review", "Approve", "Revise", "Defer", "Reject"], key="system_judgment")
    st.text_area("Conditions, principal risks, reversal triggers and committee ask", key="decision_notes")
    document = report_markdown(comparison, info)
    st.download_button("Export Markdown decision report", document, "decision-report.md", "text/markdown")
    if comparison:
        output = {"mode": st.session_state.mode, "generated_at": date.today().isoformat(),
                  "comparison": comparison, "gates": info["gates"],
                  "source": info["context"]["estimates"].source,
                  "observation_end": info["context"]["estimates"].observation_end.isoformat()}
        # Remove arrays and dates that are not JSON native by using str only at export boundary.
        st.download_button("Export reproducible financial output (JSON)",
                           json.dumps(output, indent=2, default=str), "financial-output.json", "application/json")
    if st.session_state.ai_attempts:
        records = [{"origin": x.origin, "model": x.model, "prompt": x.prompt,
                    "response": x.response, "validated": x.validated,
                    "interaction_utc": x.interaction_utc} for x in st.session_state.ai_results]
        st.download_button("Export AI prompt and review record", json.dumps({"attempts": st.session_state.ai_attempts,
                                                                              "validated": records}, indent=2),
                           "ai-review-record.json", "application/json")


def page_methodology() -> None:
    st.title("Data and Methodology")
    st.markdown("""**Frozen example:** Project 1 IBM valuation dated 2026-09-01; Project 2 Yahoo adjusted ETF prices observed through 2026-09-30 and retrieved 2026-10-22. These are inherited regression references with different vintages. The Project 2 REVIEW HOLD and five-ETF mandate remain in force.

**Custom prices:** user-supplied monthly adjusted closes or Yahoo Finance via `yfinance` (secondary, revisable). Live daily adjusted prices are reduced to the last trading observation of each completed month. Common dates are intersected; missing interior months, invalid values and short samples are rejected. Uploaded prices require an explicit source note; provenance is user-supplied, not independently verified.

**Corporate facts:** optional SEC XBRL `companyfacts` lookup exposes filing, period, unit and accession. It does not auto-populate a DCF; facts and assumptions require analyst selection. Standardized FCFF DCF applies only to supported operating companies. IBM uses its separate detailed Project 1 model.

**Portfolio math:** simple monthly total returns; annual arithmetic mean ×12, sample covariance ×12, annualized volatility from covariance. Monthly wealth assumes constant weights with monthly rebalancing. Historical reconstruction is not an out-of-sample backtest. Benchmark uses the same aligned sample. Transaction costs are illustrative.

**Decision controls:** source/date integrity, DCF margin of safety, mandate, portfolio impact, implementation hold and AI review all gate eligibility. Qualitative risk tolerance and horizon do not imply hidden numeric limits. DCF upside is not an annual return. ETF issuer look-through is unverified.

**AI:** Purdue GenAI Studio chat-completions API or exact-prompt manual fallback. Source excerpts and numerical claims are checked against supplied evidence; accepted/qualified/corrected findings require human review. No AI output can override a deterministic gate. Missing AI review blocks decision-ready status.

**Licensing and privacy:** live Yahoo data are secondary and revisable; the app does not commit downloads. Review redistribution rights for inherited Yahoo snapshots before final submission. SEC facts are public; the configured User-Agent must identify a real contact. Text sent to Purdue AI leaves the local session, so supply only material permitted for that service. There is no application database; session inputs and AI records can be exported by the user.

See `docs/validation-and-ai-use.md`, `docs/repository-audit.md`, and `requirements/capstone-requirements.md` for evidence and limits.""")
    if "price_provenance" in st.session_state:
        st.write("Current live price provenance:", st.session_state.price_provenance)


def main() -> None:
    st.set_page_config(page_title="FIN439 Decision Workbench", layout="wide")
    initialize()
    st.sidebar.title("FIN439 Workbench")
    st.sidebar.radio("Operating mode", ["Example", "Custom"], key="mode")
    st.sidebar.radio("Navigate", NAV, key="section")
    st.sidebar.caption("Educational analysis · student review required")
    pages = {"Overview": page_overview, "Investor Profile": page_profile,
             "Portfolio Builder": page_builder, "Portfolio Analytics": page_analytics,
             "Equity Research": page_research, "Investment Simulator": page_simulator,
             "Decision Report": page_decision, "Data and Methodology": page_methodology}
    try:
        pages[st.session_state.section]()
    except (ValueError, RuntimeError) as exc:
        st.error(f"Input or calculation issue: {exc}")


if __name__ == "__main__":
    main()
