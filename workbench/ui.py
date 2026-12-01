"""Four-workspace Streamlit interface; all financial decisions remain deterministic."""
from __future__ import annotations

from dataclasses import replace
from datetime import date
import hashlib
import json
import os

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import portfolio_engine as project2
from model.valuation import run_analysis as run_ibm_analysis
from .ai import AIError, available_models, call_purdue, context_fingerprint, make_prompt, process_response
from .config import connection_flags, load_local_env
from .data import (DataProviderError, annual_sec_operating_inputs, fetch_alpha_monthly_adjusted,
                   fetch_alpha_overview, fetch_alpha_quote, fetch_sec_companyfacts, fetch_yahoo_adjusted,
                   uploaded_monthly_prices, validate_ticker)
from .dcf import DCFInputs, sensitivity, value_equity, value_scenarios
from .decision import DecisionPolicy, EvidenceStatus, adjust_allocation, compare_allocation, decision_gates
from .demo import demo_allocation, load_demo_moments, original_mandate
from .portfolio import InvestorMandate, PriceHistory, assess, estimate, optimize_min_volatility, stress_estimates, weight_vector
from .reference import ibm_reference, portfolio_d_reference


BLUE = "#5c9cf6"
PALETTE = ["#5c9cf6", "#91c3ff", "#37b4c3", "#a7a7f0", "#d4b572", "#e48684"]
WORKSPACES = ("Overview", "Portfolio", "Research", "Investment Lab")
SECONDARY = ("Settings", "Data and Methodology")


def key(name: str, default=None) -> str:
    token = f"{st.session_state.mode.lower()}_{name}"
    if name != "holdings_editor" and token not in st.session_state and token in st.session_state.get("_saved_inputs", {}):
        st.session_state[token] = st.session_state["_saved_inputs"][token]
    if token not in st.session_state and default is not None:
        st.session_state[token] = default
    st.session_state.setdefault("_widget_keys_this_run", set()).add(token)
    return token


def value(name: str, default=None):
    token = f"{st.session_state.mode.lower()}_{name}"
    if token in st.session_state.get("_widget_keys_this_run", set()):
        return st.session_state.get(token, default)
    return st.session_state.get("_saved_inputs", {}).get(token, st.session_state.get(token, default))


def put(name: str, item) -> None:
    token = f"{st.session_state.mode.lower()}_{name}"
    st.session_state[token] = item
    st.session_state.setdefault("_saved_inputs", {})[token] = item


def pct(x: float) -> str:
    return f"{x:.2%}"


def money(x: float) -> str:
    return f"${x:,.2f}"


def parse_tickers(text: str) -> tuple[str, ...]:
    result = tuple(validate_ticker(x) for x in text.split(",") if x.strip())
    if not result or len(set(result)) != len(result):
        raise ValueError("Enter unique, comma-separated tickers.")
    return result


def json_digest(item) -> str:
    return hashlib.sha256(json.dumps(item, sort_keys=True, default=str).encode()).hexdigest()


def history_fingerprint(history: PriceHistory) -> str:
    return hashlib.sha256(history.prices.to_csv().encode()).hexdigest()


def theme() -> None:
    st.markdown("""<style>
    .stApp {background:#101925; color:#e8eef7;}
    section[data-testid="stSidebar"] {background:#0c1420; border-right:1px solid #26394f;}
    h1,h2,h3 {letter-spacing:-.035em; color:#f0f5fc;}
    h1 {font-size:2.1rem; margin-bottom:.25rem;}
    h2 {font-size:1.35rem; margin-top:1.1rem;}
    [data-testid="stMetric"] {background:#172435; border:1px solid #29415a; border-radius:9px; padding:15px;}
    [data-testid="stMetricValue"] {color:#eaf3ff; font-size:1.7rem;}
    [data-testid="stMetricLabel"] {color:#a9bdd1;}
    [data-testid="stAlert"] {border-radius:8px;}
    div[data-testid="stDataFrame"] {border:1px solid #29415a; border-radius:7px;}
    </style>""", unsafe_allow_html=True)


def chart_layout(fig: go.Figure, *, height: int = 330) -> go.Figure:
    fig.update_layout(template="plotly_dark", height=height, margin=dict(l=5, r=5, t=25, b=5),
                      paper_bgcolor="#101925", plot_bgcolor="#101925", font_color="#d4dfeb",
                      colorway=PALETTE, legend=dict(orientation="h", y=-.2))
    return fig


def allocation_chart(weights: dict[str, float]) -> None:
    active = {k: v for k, v in weights.items() if v > 1e-8}
    fig = go.Figure(go.Pie(labels=list(active), values=list(active.values()), hole=.65,
                           marker=dict(colors=PALETTE[:len(active)]), textinfo="label+percent"))
    fig.update_traces(sort=False, hovertemplate="%{label}: %{percent}<extra></extra>")
    fig.update_layout(showlegend=False)
    st.plotly_chart(chart_layout(fig), width="stretch")


def growth_chart(history: PriceHistory, weights: dict[str, float], benchmark: str | None) -> None:
    returns = history.prices.pct_change(fill_method=None).iloc[1:]
    portfolio = (1 + returns.to_numpy() @ np.array([weights.get(t, 0.0) for t in history.prices.columns])).cumprod()
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=returns.index, y=portfolio, name="Portfolio", line=dict(color=BLUE, width=3)))
    if benchmark and benchmark in returns:
        base = (1 + returns[benchmark]).cumprod()
        fig.add_trace(go.Scatter(x=returns.index, y=base, name=benchmark, line=dict(color="#d4b572", width=2)))
    fig.update_yaxes(title="Growth of $1")
    st.plotly_chart(chart_layout(fig), width="stretch")


def example_history() -> PriceHistory:
    return PriceHistory(project2.load_prices(), "Frozen Project 2 Yahoo adjusted prices",
                        date(2026, 10, 22), {ticker: "USD" for ticker in project2.TICKERS})


@st.cache_data(ttl=3600, show_spinner=False)
def alpha_prices(tickers: tuple[str, ...], start: date, end: date):
    load_local_env()
    return fetch_alpha_monthly_adjusted(tickers, os.environ.get("ALPHA_VANTAGE_API_KEY", ""),
                                        retrieved_at=date.today(), start=start, end=end)


@st.cache_data(ttl=3600, show_spinner=False)
def yahoo_prices(tickers: tuple[str, ...], start: date, end: date):
    return fetch_yahoo_adjusted(tickers, start, end, retrieved_at=date.today())


@st.cache_data(ttl=3600, show_spinner=False)
def sec_facts(ticker: str):
    load_local_env()
    return fetch_sec_companyfacts(ticker, os.environ.get("SEC_USER_AGENT", ""))


@st.cache_data(ttl=3600, show_spinner=False)
def alpha_overview(ticker: str):
    load_local_env()
    return fetch_alpha_overview(ticker, os.environ.get("ALPHA_VANTAGE_API_KEY", ""))


@st.cache_data(ttl=900, show_spinner=False)
def alpha_quote(ticker: str):
    load_local_env()
    return fetch_alpha_quote(ticker, os.environ.get("ALPHA_VANTAGE_API_KEY", ""))


def demo_weights() -> dict[str, float]:
    return dict(value("weights", dict(project2.STUDENT_PROPOSED)))


def live_mandate() -> InvestorMandate:
    eligible = parse_tickers(value("eligible", "VTI,VXUS,IBM"))
    stocks = frozenset(parse_tickers(value("stocks", "IBM"))) if value("stocks", "IBM").strip() else frozenset()
    return InvestorMandate(float(value("capital", 100000.0)), value("objective", "Long-term growth"),
                           int(value("horizon", 15)), value("risk", "Moderate"),
                           float(value("return_floor", 6.0)) / 100, eligible, stocks,
                           float(value("stock_cap", 10.0)) / 100 if value("stock_cap_on", True) else None,
                           float(value("position_cap", 100.0)) / 100 if value("position_cap_on", False) else None,
                           float(value("vol_cap", 20.0)) / 100 if value("vol_cap_on", False) else None,
                           validate_ticker(value("benchmark", "VTI")) if value("benchmark", "VTI").strip() else None)


def active_history() -> PriceHistory | None:
    return example_history() if st.session_state.mode == "Demo" else value("history")


def active_weights(history: PriceHistory) -> dict[str, float]:
    current = demo_weights() if st.session_state.mode == "Demo" else value("weights", {})
    return {ticker: float(current.get(ticker, 0.0)) for ticker in history.prices.columns}


def show_mandate_result(result: dict) -> None:
    verdict = result["verdict"]
    if verdict["pass"]:
        st.success("Numerical mandate checks pass. This does not authorize implementation.")
    else:
        st.warning("Mandate: " + "; ".join(verdict["reasons"]))


def overview() -> None:
    st.title("Investment decision workbench")
    st.caption("Fundamental valuation × portfolio risk × investment constraints")
    if st.session_state.mode == "Demo":
        ref = ibm_reference()
        history = example_history()
        weights = demo_weights()
        try:
            current = assess(weights, estimate(history), original_mandate())
        except (ValueError, RuntimeError) as exc:
            st.warning(f"Current illustrative allocation is invalid: {exc}")
            return
        a, b, c, d = st.columns(4)
        a.metric("Portfolio historical return", pct(current["verdict"]["annual_return"]))
        b.metric("Annualized volatility", pct(current["verdict"]["annual_volatility"]))
        c.metric("IBM base intrinsic value", money(ref["value_per_share"]))
        d.metric("IBM reference price", money(ref["price"]))
        left, right = st.columns([1, 1.5])
        with left:
            st.subheader("Current allocation")
            allocation_chart(weights)
        with right:
            st.subheader("Historical growth against VTI")
            growth_chart(history, weights, "VTI")
        st.error("**Decision status: not decision-ready.** IBM is outside the original five-ETF mandate; Portfolio D retains REVIEW HOLD. The frozen valuation date and later retrieved risk sample do not establish a common actionable case. AI research remains unreviewed.")
        st.caption("Portfolio snapshot: Project 2 frozen Yahoo prices through 2026-09-30. IBM DCF: Project 1 as of 2026-09-01. Six-security illustrative moments: Alpha Vantage, retrieved 2026-12-01. These vintages are separate.")
    else:
        history = active_history()
        if history is None:
            st.info("Start in Portfolio: define your mandate and load adjusted monthly prices. Live mode is optional; Demo works offline.")
            return
        try:
            result = assess(active_weights(history), estimate(history), live_mandate())
            a, b, c = st.columns(3)
            a.metric("Historical annual return", pct(result["verdict"]["annual_return"]))
            b.metric("Annualized volatility", pct(result["verdict"]["annual_volatility"]))
            c.metric("Monthly max drawdown", pct(result["maximum_drawdown"]))
            left, right = st.columns([1, 1.5])
            with left:
                allocation_chart(result["weights"])
            with right:
                growth_chart(history, result["weights"], live_mandate().benchmark)
            show_mandate_result(result)
            st.caption(f"{history.source}; {result['sample']['start']}–{result['sample']['end']}; retrieved {history.retrieved_at}. Historical reconstruction, not a forecast.")
        except (ValueError, RuntimeError) as exc:
            st.warning(f"Complete your portfolio before analytics: {exc}")


def editable_weights(history: PriceHistory, mandate: InvestorMandate) -> None:
    st.subheader("Holdings")
    current = active_weights(history)
    table = pd.DataFrame({"Ticker": list(history.prices.columns),
                          "Weight %": [current[t] * 100 for t in history.prices.columns],
                          "USD exposure": [current[t] * mandate.capital for t in history.prices.columns]})
    edited = st.data_editor(table, hide_index=True, width="stretch",
                            disabled=["Ticker", "USD exposure"],
                            column_config={"Weight %": st.column_config.NumberColumn(min_value=0.0, max_value=100.0, step=1.0)},
                            key=key("holdings_editor"))
    st.caption("Enter weights totaling exactly 100%. Zero removes a holding. Dollar exposure updates after saving.")
    if st.button("Save allocation", type="primary"):
        proposed = {str(row["Ticker"]): float(row["Weight %"]) / 100 for _, row in edited.iterrows()}
        try:
            weight_vector(proposed, tuple(history.prices.columns))
            put("weights", proposed)
            st.success("Allocation saved. Review mandate and risk below.")
            st.rerun()
        except (ValueError, TypeError) as exc:
            st.error(str(exc))
    if st.session_state.mode == "Demo" and st.button("Restore Portfolio D"):
        put("weights", dict(project2.STUDENT_PROPOSED))
        if key("holdings_editor") in st.session_state:
            del st.session_state[key("holdings_editor")]
        st.rerun()


def portfolio_analytics(history: PriceHistory, mandate: InvestorMandate) -> None:
    try:
        estimates = estimate(history)
        optimization_context = json_digest({"prices": history_fingerprint(history),
                                            "means": estimates.annual_returns.tolist(),
                                            "covariance": estimates.annual_covariance.tolist(),
                                            "mandate": mandate.__dict__})
        result = assess(active_weights(history), estimates, mandate)
        a, b, c, d = st.columns(4)
        a.metric("Annual arithmetic return", pct(result["verdict"]["annual_return"]))
        b.metric("Annualized volatility", pct(result["verdict"]["annual_volatility"]))
        c.metric("Monthly max drawdown", pct(result["maximum_drawdown"]))
        d.metric("Largest holding", f"{result['largest_position'][0]} {pct(result['largest_position'][1])}")
        show_mandate_result(result)
        st.caption(f"{len(estimates.monthly_returns)} aligned simple monthly returns; {estimates.observation_start}–{estimates.observation_end}; {history.source}; retrieved {history.retrieved_at}.")
        with st.expander("Diversification, benchmark and stress test"):
            if result["benchmark"]:
                st.write(f"Benchmark {result['benchmark']['ticker']}: historical annual return {pct(result['benchmark']['annual_return'])}; volatility {pct(result['benchmark']['annual_volatility'])}.")
            st.write(f"Herfindahl concentration: {result['herfindahl_concentration']:.3f}. Direct stock weight: {pct(result['direct_stock_weight'])}.")
            fig = go.Figure(go.Heatmap(z=estimates.correlations, x=estimates.tickers,
                                       y=estimates.tickers, zmin=-1, zmax=1,
                                       colorscale="RdBu", reversescale=True))
            st.plotly_chart(chart_layout(fig, height=330), width="stretch")
            shock_ticker = st.selectbox("Stress one security", estimates.tickers, key=key("stress_ticker", estimates.tickers[0]))
            st.slider("Return shock (percentage points)", min_value=-30, max_value=30,
                      key=key("stress_return", -10))
            st.slider("Volatility multiplier", min_value=1.0, max_value=3.0, step=.1,
                      key=key("stress_vol", 1.5))
            stress = assess(active_weights(history), stress_estimates(estimates,
                            {shock_ticker: value("stress_return") / 100},
                            {shock_ticker: value("stress_vol")}), mandate)
            st.write(f"Illustrative stressed return {pct(stress['verdict']['annual_return'])}; volatility {pct(stress['verdict']['annual_volatility'])}. No stressed drawdown is inferred.")
        with st.expander("Minimum-volatility alternative"):
            if st.button("Calculate constrained allocation"):
                try:
                    outcome = optimize_min_volatility(estimates, mandate)
                    put("optimizer", {"context": optimization_context, "outcome": outcome})
                except (RuntimeError, ValueError) as exc:
                    st.error(str(exc))
            saved_optimization = value("optimizer")
            outcome = (saved_optimization["outcome"] if saved_optimization and
                       saved_optimization.get("context") == optimization_context else None)
            if saved_optimization and outcome is None:
                st.warning("Earlier optimized weights are stale for this price sample or mandate. Calculate again.")
            if outcome:
                if outcome["feasible"]:
                    st.dataframe(pd.DataFrame({"Ticker": list(outcome["weights"]),
                                               "Optimized weight": list(outcome["weights"].values())}),
                                 hide_index=True)
                    if st.button("Use this allocation"):
                        put("weights", outcome["weights"])
                        if key("holdings_editor") in st.session_state:
                            del st.session_state[key("holdings_editor")]
                        st.rerun()
                else:
                    st.warning(outcome["reason"])
    except (ValueError, RuntimeError) as exc:
        st.warning(f"Portfolio analytics unavailable: {exc}")


def strategist_panel(history: PriceHistory, mandate: InvestorMandate) -> None:
    st.subheader("AI-assisted candidate proposal")
    st.caption("Purdue suggests an eligible universe and qualitative risks. Python validates tickers, data and allocations. You decide whether to use the proposal.")
    evidence = {"investor_mandate": f"Objective: {mandate.objective}. Horizon: {mandate.horizon_years} years. Qualitative risk tolerance: {mandate.risk_tolerance}. Eligible universe: {', '.join(mandate.eligible_universe)}. Return objective: {mandate.annual_return_objective:.2%}. Direct stock cap: {mandate.max_stock_weight}. Benchmark: {mandate.benchmark}."}
    context = {"mode": "Live", "ticker": "PORTFOLIO", "mandate": mandate.__dict__,
               "price_source": history.source, "price_end": history.prices.index[-1].date().isoformat(),
               "price_retrieved": history.retrieved_at.isoformat(), "prices_sha256": history_fingerprint(history)}
    cid = context_fingerprint(context)
    prompt = make_prompt("strategist", question="Select eligible candidates and give a source-linked selection rationale and qualitative risk. Do not supply financial metrics or weights.", evidence=evidence)
    if st.button("Ask Purdue for candidates", disabled=not connection_flags()["GENAI_API_KEY"]):
        try:
            models = available_models(os.environ["GENAI_API_KEY"])
            model = "gpt-oss:120b" if "gpt-oss:120b" in models else models[0]
            raw = call_purdue(prompt, model)
            result = process_response(prompt, raw, origin="api", model=model, role="strategist",
                                      evidence=evidence,
                                      eligible_tickers=set(history.prices.columns) & set(mandate.eligible_universe),
                                      context_id=cid)
            put("strategy", result)
        except (AIError, ValueError) as exc:
            st.error(f"Candidate proposal unavailable: {exc}")
    strategy = value("strategy")
    if strategy and strategy.context_id == cid:
        st.write("Candidates: " + ", ".join(strategy.validated["tickers"]))
        for finding in strategy.validated["findings"]:
            st.markdown(f"**{finding['kind'].title()}** — {finding['claim']}")
            st.caption(f"Evidence: {finding['excerpt']}")
        try:
            subset = replace(mandate, eligible_universe=tuple(strategy.validated["tickers"]),
                             stock_tickers=mandate.stock_tickers.intersection(strategy.validated["tickers"]))
            outcome = optimize_min_volatility(estimate(history), subset)
            if outcome["feasible"]:
                st.write("Deterministic feasible weights:", {k: round(v, 4) for k, v in outcome["weights"].items() if v > 1e-8})
                if st.button("Use calculated allocation"):
                    put("weights", outcome["weights"])
                    if key("holdings_editor") in st.session_state:
                        del st.session_state[key("holdings_editor")]
                    st.rerun()
            else:
                st.warning("AI candidate set is infeasible: " + outcome["reason"])
        except (ValueError, RuntimeError) as exc:
            st.warning(f"Candidate set cannot be optimized: {exc}")
        with st.expander("Actual strategist prompt and response"):
            st.code(strategy.prompt, language="text")
            st.code(strategy.response, language="json")
    elif strategy:
        st.warning("Previous AI candidates are stale for the current mandate or price sample. Request a new proposal.")
    else:
        st.info("No AI proposal yet. Manual portfolio construction remains available without credentials.")


def portfolio() -> None:
    st.title("Portfolio")
    if st.session_state.mode == "Demo":
        mandate = original_mandate(float(value("capital", 100000.0)))
        st.number_input("Illustrative capital (USD)", min_value=1.0, step=1000.0, key=key("capital", 100000.0))
        st.caption("Original Project 2 mandate: 15-year flexible horizon; VTI, VXUS, XLE, IWM and IAU only; long-only, fully invested; provisional 6% historical arithmetic return floor. REVIEW HOLD remains active. Risk tolerance is qualitative context, not a hidden numerical cap.")
        history = example_history()
        editable_weights(history, mandate)
        portfolio_analytics(history, mandate)
        st.error("Implementation status: REVIEW HOLD, regardless of numerical mandate pass.")
        return
    with st.expander("Investor mandate and constraints", expanded=True):
        c1, c2 = st.columns(2)
        with c1:
            st.number_input("Investment capital (USD)", min_value=1.0, step=1000.0, key=key("capital", 100000.0))
            st.text_input("Investment objective", key=key("objective", "Long-term growth"))
            st.number_input("Horizon (years)", min_value=1, max_value=100, key=key("horizon", 15))
            st.selectbox("Risk tolerance — qualitative", ["Low", "Moderate", "High"], key=key("risk", "Moderate"))
            st.number_input("Historical annual-return objective (%)", min_value=-100.0, max_value=100.0,
                            key=key("return_floor", 6.0))
        with c2:
            st.text_input("Eligible tickers", key=key("eligible", "VTI,VXUS,IBM"))
            st.text_input("Direct stock tickers (declare all stocks)", key=key("stocks", "IBM"))
            st.text_input("Benchmark ticker (may be outside eligible universe)", key=key("benchmark", "VTI"))
            for label, flag, amount, default_on, default_amount in (
                ("Direct stock cap", "stock_cap_on", "stock_cap", True, 10.0),
                ("Position cap", "position_cap_on", "position_cap", False, 100.0),
                ("Volatility limit", "vol_cap_on", "vol_cap", False, 20.0)):
                st.checkbox(f"Enforce {label.lower()}", key=key(flag, default_on))
                if value(flag):
                    st.number_input(f"{label} (%)", min_value=.01, max_value=100.0,
                                    key=key(amount, default_amount))
        st.caption("Only eligible universe, return objective and explicit numeric limits enter optimization and decision gates. Horizon and qualitative tolerance do not create hidden rules.")
    try:
        mandate = live_mandate()
    except ValueError as exc:
        st.error(f"Fix the mandate before loading data: {exc}")
        return
    st.subheader("Market data")
    st.radio("Price source", ["Alpha Vantage", "Yahoo Finance", "Upload CSV"],
             horizontal=True, key=key("price_provider", "Alpha Vantage"))
    provider = value("price_provider")
    if provider == "Upload CSV":
        uploaded = st.file_uploader("Monthly adjusted-price CSV: Date plus ticker columns", type="csv")
        st.text_input("Original source and transformation note", key=key("upload_source", ""))
        st.date_input("Original retrieval date", key=key("upload_retrieved", date.today()))
        if uploaded and st.button("Validate uploaded prices"):
            try:
                h = uploaded_monthly_prices(pd.read_csv(uploaded), source=value("upload_source"),
                                            retrieved_at=value("upload_retrieved"))
                put("history", h)
                put("price_provenance", "User-supplied; currency and source rights require verification.")
                put("reference_prices", {})
                put("weights", {t: 1 / len(mandate.eligible_universe) if t in mandate.eligible_universe else 0
                                for t in h.prices.columns})
                st.success("CSV validated; verify currency and source before decision use.")
            except (ValueError, TypeError) as exc:
                st.error(str(exc))
    else:
        c1, c2 = st.columns(2)
        with c1:
            st.date_input("Start date", key=key("price_start", date(2021, 10, 1)))
        with c2:
            st.date_input("End date", key=key("price_end", date.today()))
        if st.button("Fetch and align monthly prices", disabled=(provider == "Alpha Vantage" and not connection_flags()["ALPHA_VANTAGE_API_KEY"])):
            try:
                tickers = tuple(dict.fromkeys((*mandate.eligible_universe, *((mandate.benchmark,) if mandate.benchmark else ()))))
                if provider == "Alpha Vantage":
                    h, provenance, references = alpha_prices(tickers, value("price_start"), value("price_end"))
                else:
                    h, provenance = yahoo_prices(tickers, value("price_start"), value("price_end"))
                    references = {}
                put("history", h)
                put("price_provenance", provenance)
                put("reference_prices", references)
                put("weights", {t: 1 / len(mandate.eligible_universe) if t in mandate.eligible_universe else 0
                                for t in h.prices.columns})
                st.success(f"{len(h.prices)} aligned completed months; dropped months by ticker: {provenance.dropped_months}.")
            except (DataProviderError, ValueError) as exc:
                st.error(str(exc))
            except Exception as exc:
                st.error(f"{provider} retrieval failed ({type(exc).__name__}); use another source or CSV.")
    history = active_history()
    if history is None:
        st.info("Load complete adjusted monthly prices to build and analyze a portfolio.")
        return
    st.caption(f"Active: {history.source}; {history.prices.index[0].date()}–{history.prices.index[-1].date()}; retrieved {history.retrieved_at}. Provider series are not silently mixed.")
    editable_weights(history, mandate)
    portfolio_analytics(history, mandate)
    strategist_panel(history, mandate)


@st.cache_data(show_spinner=False)
def recorded_demo_research() -> dict:
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "output" / "ai-ibm-research.json"
    return json.loads(path.read_text(encoding="utf-8"))


def demo_research_context_matches() -> bool:
    record = recorded_demo_research()
    return (st.session_state.mode == "Demo" and value("ibm_wacc_shift", 0.0) == 0.0
            and value("ibm_terminal", 2.5) == 2.5
            and value("demo_target", 0) == 0
            and demo_weights() == dict(project2.STUDENT_PROPOSED)
            and record["context_id"] == context_fingerprint(record["context"]))


def demo_ai_status() -> str:
    if not demo_research_context_matches():
        return "pending"
    record = recorded_demo_research()
    dispositions = value("recorded_dispositions", {})
    if dispositions.get("context_id") != record["context_id"]:
        return "pending"
    findings = record["attempts"][-1]["validation"]["findings"]
    if not findings or any(dispositions.get(str(i), "pending") == "pending" for i in range(len(findings))):
        return "pending"
    if any(dispositions.get(str(i)) == "rejected" for i in range(len(findings))):
        return "unsupported"
    return "accepted"


def show_recorded_demo_research() -> None:
    st.subheader("Recorded AI research · historical")
    record = recorded_demo_research()
    if not demo_research_context_matches():
        st.warning("This recorded IBM review is tied to the unedited frozen valuation, original Portfolio D and 0% IBM case. Edited assumptions, holdings or proposed IBM allocation require a new review; recorded findings are not applied.")
        return
    validated = record["attempts"][-1]["validation"]
    st.caption("Actual Purdue GenAI Studio response on 2026-12-01, checked against an IBM SEC 10-Q excerpt. A prior response failed numerical-source validation. Neither response is a live call or a student-approved finding.")
    if validated["status"] != "passed":
        st.warning("Recorded response failed validation.")
        return
    dispositions = value("recorded_dispositions", {"context_id": record["context_id"]})
    for i, finding in enumerate(validated["findings"]):
        st.markdown(f"**Material bridge risk:** {finding['claim']}")
        st.caption(f"SEC evidence: “{finding['excerpt']}” · [source filing]({record['source_url']})")
        choice = st.selectbox("Your disposition", ["pending", "accepted", "qualified", "corrected", "rejected"],
                              key=key(f"recorded_choice_{i}", "pending"))
        dispositions[str(i)] = choice
        if choice in {"qualified", "corrected", "rejected"}:
            st.text_input("Reason or correction", key=key(f"recorded_note_{i}", ""))
            if not value(f"recorded_note_{i}").strip():
                dispositions[str(i)] = "pending"
    dispositions["context_id"] = record["context_id"]
    put("recorded_dispositions", dispositions)
    with st.expander("Exact prompts, actual responses and validation evidence"):
        for i, attempt in enumerate(record["attempts"], 1):
            st.write(f"Attempt {i}: {attempt['validation']['status']} · response SHA-256 {attempt['response_sha256']}")
            st.code(attempt["prompt"], language="text")
            st.code(attempt["response"], language="json")


def live_research_context(ticker: str) -> dict:
    history = active_history()
    valuation = current_live_valuation(ticker)
    return {"mode": "Live", "ticker": ticker, "analysis_date": date.today().isoformat(),
            "source_id": value("research_source_id", ""),
            "source_date": str(value("research_source_date", date.today())),
            "source_sha256": hashlib.sha256(value("research_text", "").encode()).hexdigest(),
            "valuation_sha256": json_digest(valuation) if valuation and valuation.get("ticker") == ticker else "missing",
            "mandate_sha256": json_digest(live_mandate().__dict__) if history is not None else "missing",
            "portfolio_weights": value("weights", {}), "proposed_weight": value("target_weight", 0.0),
            "price_source": history.source if history is not None else "missing",
            "price_end": history.prices.index[-1].date().isoformat() if history is not None else "missing",
            "prices_sha256": history_fingerprint(history) if history is not None else "missing"}


def live_ai_status(ticker: str) -> str:
    result = value("research_ai_result")
    if result is None:
        return "pending"
    try:
        if result.context_id != context_fingerprint(live_research_context(ticker)):
            return "pending"
    except ValueError:
        return "pending"
    material = [f for f in result.validated["findings"] if f["material"]]
    if not material or any(f["disposition"] == "pending" for f in material):
        return "pending"
    if any(f["disposition"] in {"qualified", "corrected", "rejected"} and not f.get("review_note", "").strip() for f in material):
        return "pending"
    if any(f["disposition"] == "rejected" for f in material):
        return "unsupported"
    return "accepted"


def live_ai_panel(ticker: str) -> None:
    st.subheader("AI fundamental research")
    st.caption("Supply a dated disclosure excerpt. Purdue identifies qualitative risks; numerical claims and exact source excerpts are checked before your review.")
    st.text_input("Source ID / filing reference", key=key("research_source_id", ""))
    st.date_input("Source publication date", key=key("research_source_date", date.today()))
    st.text_area("Source excerpt", height=125, key=key("research_text", ""))
    if not value("research_text").strip() or not value("research_source_id").strip():
        st.info("Add attributable source text to enable AI research.")
        return
    evidence = {value("research_source_id"): f"Published {value('research_source_date')}. {value('research_text')}"}
    context_id = context_fingerprint(live_research_context(ticker))
    prompt = make_prompt("equity_research", question=f"Identify material business and valuation risks for {ticker}; cite only supplied evidence and do not decide the trade.", evidence=evidence)
    if st.button("Analyze with Purdue", disabled=not connection_flags()["GENAI_API_KEY"]):
        try:
            models = available_models(os.environ["GENAI_API_KEY"])
            model = "gpt-oss:120b" if "gpt-oss:120b" in models else models[0]
            raw = call_purdue(prompt, model)
            put("research_ai_result", process_response(prompt, raw, origin="api", model=model,
                role="equity_research", evidence=evidence, eligible_tickers={ticker}, context_id=context_id))
        except (AIError, ValueError) as exc:
            st.error(f"AI review unavailable: {exc}")
    with st.expander("Exact prompt and manual AI fallback"):
        st.code(prompt, language="text")
        st.text_input("Actual AI tool and model/version", key=key("manual_model", ""))
        st.text_area("Paste actual JSON response", key=key("manual_response", ""))
        if st.button("Validate pasted response"):
            try:
                if not value("manual_model").strip():
                    raise ValueError("Enter the actual AI tool and exposed model/version.")
                put("research_ai_result", process_response(prompt, value("manual_response"), origin="manual",
                    model=value("manual_model"), role="equity_research", evidence=evidence,
                    eligible_tickers={ticker}, context_id=context_id))
            except (AIError, ValueError) as exc:
                st.error(f"Manual response rejected: {exc}")
    result = value("research_ai_result")
    if result and result.context_id == context_id:
        st.caption(f"{result.origin.title()} response · {result.model} · {result.interaction_utc}. Structural and source checks passed; human review remains.")
        for i, finding in enumerate(result.validated["findings"]):
            st.markdown(f"**{'Material' if finding['material'] else 'Other'} finding:** {finding['claim']}")
            st.caption(f"Evidence: “{finding['excerpt']}” ({finding['evidence_id']})")
            choice = st.selectbox("Disposition", ["pending", "accepted", "qualified", "corrected", "rejected"],
                                  key=key(f"research_choice_{i}", "pending"))
            finding["disposition"] = choice
            if choice in {"qualified", "corrected", "rejected"}:
                finding["review_note"] = st.text_input("Reason / correction", key=key(f"research_note_{i}", ""))
            else:
                finding.pop("review_note", None)
        with st.expander("Actual response and validation record"):
            st.code(result.prompt, language="text")
            st.code(result.response, language="json")
    elif result:
        st.warning("Prior AI research is stale for this ticker, source, valuation or allocation. Run a new review.")


def dcf_input_context() -> str:
    names = ("ticker", "dcf_as_of", "dcf_source", "dcf_revenue", "dcf_growth",
             "dcf_margin", "dcf_tax", "dcf_da", "dcf_capex", "dcf_nwc", "dcf_wacc",
             "dcf_terminal", "dcf_cash", "dcf_reserve", "dcf_debt", "dcf_shares",
             "dcf_price", "dcf_reference_as_of", "dcf_business")
    return json_digest({name: value(name) for name in names})


def current_live_valuation(ticker: str) -> dict | None:
    result = value("dcf_result")
    if result and result.get("ticker") == ticker and value("dcf_context") == dcf_input_context():
        return result
    return None


def demo_research() -> None:
    ref = ibm_reference()
    st.title("IBM equity research")
    st.caption("Detailed Project 1 integrated financial model · valuation as of 2026-09-01 · USD millions")
    st.slider("WACC shift (percentage points)", min_value=-1.0, max_value=1.0, step=.1,
              key=key("ibm_wacc_shift", 0.0))
    st.slider("Terminal growth (%)", min_value=2.0, max_value=3.0, step=.1,
              key=key("ibm_terminal", 2.5))
    try:
        analysis = run_ibm_analysis(case="base", overrides={"wacc_shift": value("ibm_wacc_shift") / 100,
                                                         "terminal_growth": value("ibm_terminal") / 100})
        base = analysis["dcf"]["bridge"]["value_per_share"]
        a, b, c, d = st.columns(4)
        a.metric("Edited intrinsic value", money(base))
        b.metric("Frozen reference price", money(ref["price"]))
        c.metric("Valuation upside", pct(base / ref["price"] - 1))
        d.metric("Margin of safety", pct(1 - ref["price"] / base))
        st.caption("Frozen bear/base/bull: " + " / ".join(money(ref["values_per_share"][x]) for x in ("low", "base", "high")) + ". Edited value is a sensitivity of the September 1 case, not a new valuation date or annual return.")
        sensitivity_rows = analysis["sensitivity"]["rows"]
        fig = go.Figure(go.Heatmap(z=[row["values"] for row in sensitivity_rows],
                                   x=[f"{x:.1%}" for x in analysis["sensitivity"]["terminal_growth"]],
                                   y=[f"{row['wacc']:.2%}" for row in sensitivity_rows],
                                   colorscale="Blues", text=[[f"${v:.0f}" for v in row["values"]] for row in sensitivity_rows],
                                   texttemplate="%{text}"))
        fig.update_xaxes(title="Terminal growth")
        fig.update_yaxes(title="WACC")
        st.plotly_chart(chart_layout(fig, height=300), width="stretch")
        st.warning("Original valuation is below the September 1 reference price. Model assumptions remain qualified; the December-retrieved risk sample is not a contemporaneous DCF refresh.")
        with st.expander("Statements, FCFF bridge, operating drivers and checks"):
            st.json({"forecast_statements": analysis["rows"], "fcff_and_bridge": analysis["dcf"],
                     "wacc": analysis["wacc_build"], "checks": analysis["checks"]})
        show_recorded_demo_research()
    except (ValueError, AssertionError) as exc:
        st.error(f"IBM sensitivity unavailable: {exc}")


def live_research() -> None:
    st.title("Equity research")
    st.text_input("Stock ticker", key=key("ticker", "IBM"))
    try:
        ticker = validate_ticker(value("ticker"))
    except ValueError as exc:
        st.error(str(exc))
        return
    st.caption("Reported facts and current quotes are fetched on request. Forecast assumptions remain editable analyst choices.")
    c1, c2, c3 = st.columns(3)
    with c1:
        if st.button("Load SEC filings", disabled=not connection_flags()["SEC_USER_AGENT"]):
            try:
                put("sec", sec_facts(ticker))
            except Exception as exc:
                st.error(f"SEC retrieval unavailable ({type(exc).__name__}).")
    with c2:
        if st.button("Load company overview", disabled=not connection_flags()["ALPHA_VANTAGE_API_KEY"]):
            try:
                put("overview", alpha_overview(ticker))
            except (DataProviderError, ValueError) as exc:
                st.error(str(exc))
    with c3:
        if st.button("Load reference quote", disabled=not connection_flags()["ALPHA_VANTAGE_API_KEY"]):
            try:
                quote = alpha_quote(ticker)
                put("quote", quote)
                st.session_state[key("dcf_price", 0.0)] = quote["price"]
                st.session_state[key("dcf_reference_as_of", date.today())] = date.fromisoformat(quote["as_of"])
            except (DataProviderError, ValueError) as exc:
                st.error(str(exc))
    overview = value("overview")
    if overview and overview["ticker"] == ticker:
        st.subheader(overview["name"] or ticker)
        st.write(overview["description"] or "Provider has no company description.")
        st.caption(f"{overview['sector']} · {overview['industry']} · {overview['currency']} · {overview['source']}, retrieved {overview['retrieved_at']}")
    sec = value("sec")
    report = None
    if sec and sec["ticker"] == ticker:
        try:
            report = annual_sec_operating_inputs(sec, available_by=date.today())
            st.caption(f"SEC annual filing {report['accession']}; FY ended {report['period_end']}; filed {report['filed']}; retrieved {report['retrieved_at']}. USD facts are not forecast assumptions.")
            st.dataframe(pd.DataFrame([{"Input": name, "Reported USD": item["value"], "Tag": item["tag"]}
                                       for name, item in report["facts"].items()]), hide_index=True)
            if st.button("Use reviewed annual reported inputs"):
                facts = report["facts"]
                st.session_state[key("dcf_revenue", 0.0)] = facts["revenue"]["value"] / 1e6
                if "operating_income" in facts:
                    st.session_state[key("dcf_margin", 15.0)] = 100 * facts["operating_income"]["value"] / facts["revenue"]["value"]
                for field, label in (("dcf_da", "depreciation_amortization"), ("dcf_capex", "capital_expenditures"),
                                     ("dcf_cash", "cash")):
                    if label in facts:
                        st.session_state[key(field, 0.0)] = facts[label]["value"] / 1e6
                if "debt_current" in facts and "debt_noncurrent" in facts:
                    st.session_state[key("dcf_debt", 0.0)] = (facts["debt_current"]["value"] + facts["debt_noncurrent"]["value"]) / 1e6
                st.session_state[key("dcf_source", "")] = f"SEC 10-K {report['accession']}, FY {report['period_end']}, filed {report['filed']}; {report['source']}. Values in USD millions."
                st.success("Reported values entered where the same accession and period support them. Review each value and enter missing assumptions.")
        except ValueError as exc:
            st.warning(f"SEC auto-suggestion unavailable: {exc}")
    quote = value("quote")
    if quote and quote["ticker"] == ticker:
        st.caption(f"Reference quote: {money(quote['price'])} unadjusted as of {quote['as_of']}, retrieved {quote['retrieved_at']}. This is distinct from adjusted historical portfolio prices.")
    st.subheader("Standard operating-company DCF")
    with st.expander("Reported inputs and editable forecast assumptions", expanded=True):
        key("dcf_as_of", date.today()); key("dcf_reference_as_of", date.today())
        key("dcf_source", ""); key("dcf_business", "operating_company")
        key("dcf_revenue", 0.0); key("dcf_growth", 4.0); key("dcf_margin", 15.0)
        key("dcf_tax", 21.0); key("dcf_da", 0.0); key("dcf_capex", 0.0)
        key("dcf_nwc", 0.0); key("dcf_wacc", 10.0); key("dcf_terminal", 2.0)
        key("dcf_cash", 0.0); key("dcf_reserve", 0.0); key("dcf_debt", 0.0)
        key("dcf_shares", 0.0); key("dcf_price", 0.0)
        with st.form("live_dcf_form"):
            a, b, c = st.columns(3)
            with a:
                st.date_input("Valuation as-of", key=key("dcf_as_of"))
                st.date_input("Reference price as-of", key=key("dcf_reference_as_of"))
                st.text_input("Input source / filing (required)", key=key("dcf_source"))
                st.selectbox("Business type", ["operating_company", "financial_institution", "other_unsupported"], key=key("dcf_business"))
                st.number_input("Reported revenue (USD millions)", min_value=0.0, key=key("dcf_revenue"))
                st.number_input("Diluted shares (millions)", min_value=0.0, key=key("dcf_shares"))
            with b:
                st.number_input("Annual revenue growth (%)", min_value=-99.0, max_value=100.0, key=key("dcf_growth"))
                st.number_input("EBIT margin (%)", min_value=-100.0, max_value=100.0, key=key("dcf_margin"))
                st.number_input("Tax rate (%)", min_value=0.0, max_value=100.0, key=key("dcf_tax"))
                st.number_input("D&A / year (USD millions)", min_value=0.0, key=key("dcf_da"))
                st.number_input("Capex / year (USD millions)", min_value=0.0, key=key("dcf_capex"))
                st.number_input("Working-capital investment / year (USD millions)", key=key("dcf_nwc"))
            with c:
                st.number_input("WACC (%)", min_value=.01, max_value=100.0, key=key("dcf_wacc"))
                st.number_input("Terminal growth (%)", min_value=-99.0, max_value=99.0, key=key("dcf_terminal"))
                st.number_input("Cash (USD millions)", min_value=0.0, key=key("dcf_cash"))
                st.number_input("Operating cash reserve (USD millions)", min_value=0.0, key=key("dcf_reserve"))
                st.number_input("Debt (USD millions)", min_value=0.0, key=key("dcf_debt"))
                st.number_input("Unadjusted reference price (USD/share)", min_value=0.0, key=key("dcf_price"))
            submitted = st.form_submit_button("Calculate DCF")
        st.caption("Five-year constant-driver forecast. Bear/bull each change growth and EBIT margin by ±2 percentage points; illustrative, not probabilities. Revenue and same-filing facts are reported inputs; all forward drivers are analyst assumptions.")
        if submitted:
            try:
                business = value("dcf_business")
                if overview and overview["ticker"] == ticker and "FINANCIAL" in overview["sector"].upper():
                    business = "financial_institution"
                dcf = DCFInputs(ticker, value("dcf_as_of"), value("dcf_source"), "USD millions",
                                "million shares", value("dcf_revenue"), (value("dcf_growth") / 100,) * 5,
                                (value("dcf_margin") / 100,) * 5, value("dcf_tax") / 100,
                                (value("dcf_da"),) * 5, (value("dcf_capex"),) * 5,
                                (value("dcf_nwc"),) * 5, value("dcf_wacc") / 100,
                                value("dcf_terminal") / 100, value("dcf_cash"), value("dcf_reserve"),
                                value("dcf_debt"), value("dcf_shares"), value("dcf_price"),
                                business_type=business)
                result = value_equity(dcf)
                scenarios = value_scenarios({"bear": replace(dcf, revenue_growth=(value("dcf_growth") / 100 - .02,) * 5,
                                                            operating_margins=(value("dcf_margin") / 100 - .02,) * 5),
                                             "base": dcf,
                                             "bull": replace(dcf, revenue_growth=(value("dcf_growth") / 100 + .02,) * 5,
                                                             operating_margins=(value("dcf_margin") / 100 + .02,) * 5)})
                put("dcf_result", result); put("dcf_scenarios", scenarios)
                put("dcf_context", dcf_input_context())
                st.success("DCF calculated from the displayed inputs and assumptions.")
            except (ValueError, TypeError) as exc:
                st.error(str(exc))
    valuation = current_live_valuation(ticker)
    if valuation:
        scenarios = value("dcf_scenarios")
        a, b, c = st.columns(3)
        a.metric("Bear", money(scenarios["bear"]["value_per_share"]))
        b.metric("Base", money(scenarios["base"]["value_per_share"]))
        c.metric("Bull", money(scenarios["bull"]["value_per_share"]))
        st.write(f"Reference {money(valuation['reference_price'])}; valuation upside {pct(valuation['valuation_upside'])}; margin of safety {pct(valuation['margin_of_safety'])}. Neither is an annual return forecast.")
        with st.expander("Cash flows, EV-to-equity bridge and sensitivity"):
            st.dataframe(pd.DataFrame(valuation["forecast"]), hide_index=True)
            st.write({k: valuation[k] for k in ("enterprise_value", "excess_cash", "debt", "equity_value", "diluted_shares")})
            inputs = DCFInputs(ticker, value("dcf_as_of"), value("dcf_source"), "USD millions", "million shares",
                               value("dcf_revenue"), (value("dcf_growth") / 100,) * 5,
                               (value("dcf_margin") / 100,) * 5, value("dcf_tax") / 100,
                               (value("dcf_da"),) * 5, (value("dcf_capex"),) * 5,
                               (value("dcf_nwc"),) * 5, value("dcf_wacc") / 100,
                               value("dcf_terminal") / 100, value("dcf_cash"), value("dcf_reserve"),
                               value("dcf_debt"), value("dcf_shares"), value("dcf_price"))
            st.dataframe(pd.DataFrame(sensitivity(inputs,
                        (inputs.wacc - .01, inputs.wacc, inputs.wacc + .01),
                        (inputs.terminal_growth - .01, inputs.terminal_growth, inputs.terminal_growth + .01))))
    elif value("dcf_result"):
        st.warning("Stored DCF is stale for the current ticker or edited inputs. Recalculate before using it in a decision.")
    live_ai_panel(ticker)


def research() -> None:
    demo_research() if st.session_state.mode == "Demo" else live_research()


def comparison_chart(before: dict[str, float], after: dict[str, float]) -> None:
    tickers = list(before)
    fig = go.Figure()
    fig.add_trace(go.Bar(x=tickers, y=[before[t] * 100 for t in tickers], name="Original",
                         marker_color="#67819f"))
    fig.add_trace(go.Bar(x=tickers, y=[after[t] * 100 for t in tickers], name="Proposed",
                         marker_color=BLUE))
    fig.update_layout(barmode="group", yaxis_title="Portfolio weight (%)")
    st.plotly_chart(chart_layout(fig, height=310), width="stretch")


def display_comparison(comparison: dict, gates: dict) -> None:
    before, after = comparison["original"], comparison["proposed"]
    a, b, c = st.columns(3)
    a.metric("Historical return change", pct(comparison["annual_return_change"]))
    b.metric("Annual volatility change", pct(comparison["annual_volatility_change"]))
    c.metric("Round-trip traded weight", pct(comparison["turnover"]["total_traded"]))
    comparison_chart(before["weights"], after["weights"])
    st.write(f"Original → proposed return: {pct(before['verdict']['annual_return'])} → {pct(after['verdict']['annual_return'])}; volatility: {pct(before['verdict']['annual_volatility'])} → {pct(after['verdict']['annual_volatility'])}.")
    if comparison["drawdown_change"] is not None:
        st.write(f"Monthly-observed maximum drawdown: {pct(before['maximum_drawdown'])} → {pct(after['maximum_drawdown'])}.")
    else:
        st.caption("Arbitrary-weight drawdown is unavailable from Demo's derived moments; no historical path is fabricated.")
    st.write(f"Concentration (Herfindahl): {before['herfindahl_concentration']:.3f} → {after['herfindahl_concentration']:.3f}; illustrative transaction cost: {money(comparison['turnover']['illustrative_dollar_cost'])}.")
    if after["verdict"]["pass"]:
        st.success("Proposed numerical mandate checks pass.")
    else:
        st.warning("Proposed mandate breach: " + "; ".join(after["verdict"]["reasons"]))
    st.subheader(gates["candidate_status"])
    st.caption("Investment eligibility is separate from system reliability. " + gates["system_use_posture"])
    for name, status in gates["gates"].items():
        if status == "PASS" or status.startswith("N/A") or status.startswith("INFO"):
            st.caption(f"✓ {name.replace('_', ' ').title()}: {status}")
        else:
            st.warning(f"{name.replace('_', ' ').title()}: {status}")


def saved_judgments(case_id: str) -> tuple[str, str, str]:
    record = value("judgment_record", {})
    if record.get("case_id") == case_id:
        return record["investment"], record["system"], record["notes"]
    return "Pending student review", "Pending student review", "Pending student review"


def report_text(case: dict, *, case_id: str) -> str:
    comparison, gates = case["comparison"], case["gates"]
    investment, system, notes = saved_judgments(case_id)
    mode = st.session_state.mode
    source = case["source"]
    lines = ["AI tools: Codex assisted development and validation; Purdue GenAI Studio generated the recorded or live findings identified below.",
             "The student owns the analysis and final decisions; unrecorded judgments remain pending. Educational analysis, not investment advice.",
             "", "# Investment committee decision report", "",
             f"Mode: {mode}; generated {date.today().isoformat()}; case ID: {case_id}",
             f"Market source: {source}",
             f"Investment action (student): {investment}",
             f"System-use recommendation (student): {system}",
             f"Calculated investment posture: {gates['candidate_status']}",
             f"Calculated system reliability posture: {gates['system_use_posture']}",
             f"Original weights: {comparison['original']['weights']}",
             f"Proposed weights: {comparison['proposed']['weights']}",
             f"Historical annual arithmetic return: {comparison['original']['verdict']['annual_return']:.4%} → {comparison['proposed']['verdict']['annual_return']:.4%}",
             f"Annualized volatility: {comparison['original']['verdict']['annual_volatility']:.4%} → {comparison['proposed']['verdict']['annual_volatility']:.4%}",
             f"Maximum drawdown: {comparison['original']['maximum_drawdown']} → {comparison['proposed']['maximum_drawdown']}",
             f"Turnover: {comparison['turnover']['total_traded']:.2%}", "", "## Decision gates"]
    lines += [f"- {name}: {status}" for name, status in gates["gates"].items()]
    lines += ["", "## Conditions, risks, reversal triggers and committee ask", notes, "",
              "Historical returns are not forecasts. DCF upside is not annual expected return. ETF issuer look-through is unverified."]
    if mode == "Demo":
        lines += ["The IBM mandate amendment is hypothetical. September 1 valuation and December-retrieved risk moments are not a common actionable case. REVIEW HOLD persists."]
    return "\n".join(lines) + "\n"


def report_controls(case: dict) -> None:
    case_id = json_digest({"mode": st.session_state.mode, "source": case["source"],
                           "valuation": case.get("valuation"), "ai_context": case.get("ai_context"),
                           "comparison": {"before": case["comparison"]["original"]["weights"],
                                          "after": case["comparison"]["proposed"]["weights"],
                                          "return": case["comparison"]["proposed"]["verdict"]["annual_return"],
                                          "volatility": case["comparison"]["proposed"]["verdict"]["annual_volatility"]},
                           "gates": case["gates"]["gates"]})
    if value("judgment_ui_case") != case_id:
        put("judgment_ui_case", case_id)
        for name, default in (("student_investment", "Pending student review"),
                              ("student_system", "Pending student review"), ("student_notes", "")):
            st.session_state[key(name, default)] = default
    st.subheader("Committee record")
    st.caption("These are student-owned fields. Calculated gates do not write an investment or system approval.")
    st.selectbox("Investment action", ["Pending student review", "Initiate", "Increase", "Reduce", "Maintain", "Watch/defer", "Reject"],
                 key=key("student_investment", "Pending student review"))
    st.selectbox("System-use recommendation", ["Pending student review", "Approve", "Revise", "Defer", "Reject"],
                 key=key("student_system", "Pending student review"))
    st.text_area("Conditions, principal risks, reversal triggers and committee ask", key=key("student_notes", ""))
    if st.button("Save judgments for this exact case"):
        put("judgment_record", {"case_id": case_id, "investment": value("student_investment"),
                                "system": value("student_system"),
                                "notes": value("student_notes").strip() or "Pending student review"})
        st.success("Judgments bound to the current case. Changed inputs will invalidate them.")
    if value("judgment_record") and value("judgment_record").get("case_id") != case_id:
        st.warning("Saved judgments belong to an earlier case and are not applied here.")
    st.download_button("Download Markdown decision report", report_text(case, case_id=case_id),
                       file_name="decision-report.md", mime="text/markdown")
    export = {"case_id": case_id, "source": case["source"], "comparison": case["comparison"],
              "gates": case["gates"], "student_judgments": saved_judgments(case_id)}
    st.download_button("Download financial output (JSON)", json.dumps(export, indent=2, default=str),
                       file_name="financial-output.json", mime="application/json")


def demo_lab() -> None:
    st.title("IBM investment lab")
    st.caption("Illustrative direct IBM allocation funded from VTI. The original five-ETF mandate and REVIEW HOLD remain unchanged.")
    st.select_slider("IBM target weight", options=list(range(0, 11)), key=key("demo_target", 0),
                     format_func=lambda x: f"{x}%")
    with st.expander("Illustrative policy assumptions"):
        st.number_input("Minimum margin of safety (%)", min_value=0.0, max_value=100.0,
                        key=key("demo_mos", 20.0))
        st.number_input("Hypothetical direct-stock cap (%)", min_value=.01, max_value=100.0,
                        key=key("demo_stock_cap", 10.0))
        st.number_input("Transaction costs (basis points on traded value)", min_value=0.0, max_value=1000.0,
                        key=key("demo_cost", 0.0))
        st.caption("These are editable illustration rules, not approved Project 2 policy amendments.")
    try:
        ref = ibm_reference()
        analysis = run_ibm_analysis(case="base", overrides={"wacc_shift": value("ibm_wacc_shift", 0.0) / 100,
                                                         "terminal_growth": value("ibm_terminal", 2.5) / 100})
        edited = analysis["dcf"]["bridge"]["value_per_share"]
        valuation = {**ref, "value_per_share": edited,
                     "margin_of_safety": 1 - ref["price"] / edited,
                     "valuation_upside": edited / ref["price"] - 1}
        result = demo_allocation(value("demo_target") / 100,
                                 capital=float(value("capital", 100000.0)),
                                 margin_threshold=value("demo_mos") / 100,
                                 cost_bps=value("demo_cost"),
                                 base_weights=demo_weights(),
                                 illustrative_stock_cap=value("demo_stock_cap") / 100,
                                 valuation=valuation, ai_review_status=demo_ai_status())
        comparison, gates = result["comparison"], result["gates"]
        display_comparison(comparison, gates)
        st.caption("Same Alpha Vantage derived 59-return sample for both portfolios; 2021-10 through 2026-09, retrieved 2026-12-01. Fixed 0/5/10 drawdowns were calculated from the actual aligned series; arbitrary-weight drawdown is unavailable offline.")
        st.error("Actionable status blocked: September 1 DCF vs December-retrieved price sample, IBM outside original mandate, REVIEW HOLD, and unresolved student AI review.")
        report_controls({"comparison": comparison, "gates": gates,
                         "source": "Alpha Vantage derived monthly moments, retrieved 2026-12-01; original IBM DCF 2026-09-01",
                         "valuation": valuation,
                         "ai_context": json_digest({"record": recorded_demo_research()["context_id"],
                                                   "dispositions": value("recorded_dispositions", {})})
                                       if demo_research_context_matches() else "stale"})
    except (ValueError, RuntimeError) as exc:
        st.error(f"Illustrative comparison unavailable: {exc}")


def live_lab() -> None:
    st.title("Investment lab")
    history = active_history()
    if history is None:
        st.info("Load adjusted monthly prices and save a portfolio in Portfolio first.")
        return
    try:
        mandate = live_mandate()
        estimates = estimate(history)
        before = active_weights(history)
        weight_vector(before, estimates.tickers)
    except (ValueError, RuntimeError) as exc:
        st.warning(f"Complete the portfolio before simulation: {exc}")
        return
    tickers = estimates.tickers
    if value("trade_ticker") not in tickers:
        put("trade_ticker", tickers[0])
    st.selectbox("Investment", tickers, key=key("trade_ticker", tickers[0]))
    selected = value("trade_ticker")
    if value("last_trade_ticker") != selected:
        put("last_trade_ticker", selected)
        put("target_weight", before[selected] * 100)
    st.slider("Target allocation (%)", min_value=0.0, max_value=100.0, step=.5,
              key=key("target_weight", before[selected] * 100))
    other = [t for t in tickers if t != selected]
    if other:
        if value("funding") not in other:
            put("funding", other[0])
        st.selectbox("Funded by / proceeds to", other, key=key("funding", other[0]))
        funding = value("funding")
    else:
        funding = selected
        st.caption("A one-security portfolio can be assessed unchanged; a funded trade needs another security.")
    with st.expander("Decision thresholds and evidence", expanded=False):
        st.number_input("Minimum margin of safety (%)", min_value=0.0, max_value=100.0, key=key("mos", 20.0))
        st.number_input("Maximum valuation / reference price age (days)", min_value=0, max_value=30,
                        key=key("age_days", 7))
        st.number_input("Illustrative transaction costs (basis points)", min_value=0.0, max_value=1000.0,
                        key=key("trade_cost", 0.0))
        st.text_input("Classification source and date (required if provider type unavailable)",
                      key=key("class_source", ""))
        st.selectbox("Security type if provider is unavailable", ["Unknown", "Stock", "ETF"],
                     key=key("manual_asset_type", "Unknown"))
        st.checkbox("I verified the source data, currency and security type for this exact case",
                    key=key("data_checked", False))
        st.caption("Attestation is tied to the current ticker, portfolio, sample and valuation. It does not establish independent validation.")
    try:
        after = adjust_allocation(before, selected, value("target_weight") / 100, funding, tickers)
        comparison = compare_allocation(before, after, estimates, mandate, value("trade_cost"))
        overview = value("overview")
        declared_stock = selected in mandate.stock_tickers
        provider_type = (overview.get("asset_type", "").upper() if overview and overview.get("ticker") == selected else "")
        manual_type = value("manual_asset_type")
        is_stock = declared_stock or provider_type in {"COMMON STOCK", "EQUITY"} or manual_type == "Stock"
        if provider_type == "ETF" and declared_stock:
            raise ValueError("Provider identifies an ETF but mandate declares a stock; resolve classification before decision use.")
        if provider_type in {"COMMON STOCK", "EQUITY"} and manual_type == "ETF":
            raise ValueError("Provider identifies a stock; it cannot bypass valuation as an ETF.")
        if provider_type == "ETF" and manual_type == "Stock":
            raise ValueError("Provider identifies an ETF; resolve classification before decision use.")
        known_type = provider_type in {"ETF", "COMMON STOCK", "EQUITY"}
        type_verified = known_type or (manual_type in {"Stock", "ETF"} and bool(value("class_source").strip()))
        valuation = current_live_valuation(selected) if is_stock else None
        quote = value("quote")
        if valuation and quote and quote.get("ticker") == selected:
            ref_date = date.fromisoformat(quote["as_of"])
            ref_price = quote["price"]
        elif valuation:
            ref_date = value("dcf_reference_as_of")
            ref_price = valuation["reference_price"]
        else:
            ref_date = None
            ref_price = None
        case_context = json_digest({"ticker": selected, "before": before, "after": after,
                                    "history": (history.source, history.retrieved_at,
                                                str(history.prices.index[-1]), history_fingerprint(history)),
                                    "valuation": valuation, "classification": (provider_type, manual_type, value("class_source")),
                                    "mandate": mandate.__dict__})
        data_verified = bool(value("data_checked")) and value("attested_case") == case_context
        if value("data_checked") and not data_verified:
            st.warning("The case changed after data attestation. Recheck the evidence and confirm again.")
        if st.button("Confirm evidence for current case") and value("data_checked"):
            put("attested_case", case_context)
            data_verified = True
        evidence = EvidenceStatus(date.today(),
                                  date.fromisoformat(valuation["as_of"]) if valuation else None,
                                  ref_date, data_verified, None, live_ai_status(selected), ref_price,
                                  asset_type_verified=type_verified, system_validated=False,
                                  max_staleness_days=value("age_days"))
        gates = decision_gates(comparison, mandate, DecisionPolicy(value("mos") / 100,
                                transaction_cost_basis_points=value("trade_cost")), evidence,
                                estimates, valuation, selected, is_stock)
        display_comparison(comparison, gates)
        if not known_type:
            st.warning("Provider asset classification is unavailable; a dated independent classification source is needed for decision use.")
        if value("research_ai_result") and live_ai_status(selected) == "pending":
            st.caption("Any earlier AI review belongs to another ticker, source, valuation or allocation and does not clear this case.")
        st.caption(f"One aligned sample: {estimates.observation_start}–{estimates.observation_end}; retrieved {estimates.retrieved_at}; {history.source}. Direct stock weight excludes ETF issuer look-through.")
        report_controls({"comparison": comparison, "gates": gates,
                         "source": f"{history.source}, {estimates.observation_start}–{estimates.observation_end}, retrieved {estimates.retrieved_at}",
                         "valuation": valuation,
                         "ai_context": json_digest({"context": live_research_context(selected),
                                                   "response": getattr(value("research_ai_result"), "response", None),
                                                   "findings": getattr(value("research_ai_result"), "validated", None)})})
    except (ValueError, RuntimeError) as exc:
        st.error(f"Trade or decision unavailable: {exc}")


def investment_lab() -> None:
    demo_lab() if st.session_state.mode == "Demo" else live_lab()


def settings() -> None:
    st.title("Settings")
    st.caption("Demo is self-contained. Live connections are optional; credential values are never displayed.")
    flags = connection_flags()
    for name, label in (("ALPHA_VANTAGE_API_KEY", "Alpha Vantage"),
                        ("GENAI_API_KEY", "Purdue GenAI Studio"),
                        ("SEC_USER_AGENT", "SEC EDGAR contact")):
        st.write(f"{label}: {'configured' if flags[name] else 'not configured'}")
    if st.button("Test Alpha Vantage", disabled=not flags["ALPHA_VANTAGE_API_KEY"]):
        try:
            result = alpha_overview("IBM")
            st.success(f"Alpha Vantage connected; IBM overview retrieved {result['retrieved_at']}.")
        except Exception as exc:
            st.error(f"Alpha Vantage unavailable ({type(exc).__name__}).")
    if st.button("Test SEC", disabled=not flags["SEC_USER_AGENT"]):
        try:
            result = sec_facts("IBM")
            st.success(f"SEC connected; {result['ticker']} company facts retrieved.")
        except Exception as exc:
            st.error(f"SEC unavailable ({type(exc).__name__}).")
    if st.button("Test Purdue model discovery", disabled=not flags["GENAI_API_KEY"]):
        try:
            models = available_models(os.environ["GENAI_API_KEY"])
            st.success(f"Purdue connected; {len(models)} models available to this account.")
        except Exception as exc:
            st.error(f"Purdue unavailable ({type(exc).__name__}).")
    st.caption("Connection tests are live requests and may be rate limited. Configure local .env variables; restart after changing the file.")


def methodology() -> None:
    st.title("Data and methodology")
    st.markdown("""**Portfolio.** Adjusted monthly closes are aligned to common completed months, without filling. Annual arithmetic return is mean monthly simple return × 12; covariance is sample monthly covariance × 12. Growth and drawdown are historical constant-weight reconstructions, not out-of-sample tests or forecasts.

**Valuation.** IBM uses the inherited Project 1 integrated model. Custom operating-company valuations use five-year FCFF and a terminal value. Reported inputs, editable assumptions and calculated outputs have distinct roles. DCF upside is not an annual expected return.

**Evidence.** Demo contains frozen Project 1/2 sources and derived moments from six Alpha Vantage monthly series. Raw Alpha Vantage prices are not redistributed. The 2026-09-01 IBM valuation and 2026-12-01 retrieved portfolio sample are different information vintages; the combined case is illustrative. IBM remains outside the original mandate and Portfolio D retains REVIEW HOLD.

**AI.** Purdue findings need exact supplied source excerpts, numerical checks and student disposition. The recorded Demo response is historical, tied to one context and has no student approval. AI cannot calculate portfolio metrics or clear deterministic gates. See `docs/validation-and-ai-use.md` for actual API tests and limits.""")
    with st.expander("Sources and validation files"):
        st.code("requirements/capstone-requirements.md\ndocs/validation-and-ai-use.md\noutput/reference-case.md", language="text")


def main() -> None:
    st.set_page_config(page_title="FIN43900 Investment Workbench", page_icon="◈", layout="wide",
                       initial_sidebar_state="expanded")
    load_local_env()
    if "mode" not in st.session_state:
        st.session_state.mode = "Demo"
    st.session_state["_widget_keys_this_run"] = set()
    theme()
    with st.sidebar:
        st.markdown("## FIN43900")
        st.caption("Investment decision workbench")
        st.radio("Operating mode", ("Demo", "Live"), key="mode")
        st.divider()
        workspace = st.radio("Workspace", WORKSPACES, key="workspace")
        with st.expander("More", expanded=False):
            secondary = st.radio("Reference", ("", *SECONDARY), key="secondary_nav")
        st.caption("Offline reference · no credentials required" if st.session_state.mode == "Demo"
                   else "Live research · external services optional")
    if secondary in SECONDARY:
        {"Settings": settings, "Data and Methodology": methodology}[secondary]()
    else:
        {"Overview": overview, "Portfolio": portfolio,
         "Research": research, "Investment Lab": investment_lab}[workspace]()
    saved = st.session_state.setdefault("_saved_inputs", {})
    for name in st.session_state["_widget_keys_this_run"]:
        if name.startswith(("demo_", "live_")) and not name.endswith("_holdings_editor"):
            saved[name] = st.session_state[name]
