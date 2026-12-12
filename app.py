import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# -----------------------------------------------------------------------------
# 1. PAGE CONFIG & CUSTOM OBSIDIAN / ROYAL PURPLE THEME
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="LeverageLabs · Institutional LBO Automator",
    page_icon="🟣",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    /* Main Pitch-Black & Deep-Violet Canvas */
    .stApp {
        background: radial-gradient(circle at 15% 10%, #160D28 0%, #08070D 45%, #050408 100%);
        color: #F3F0FF;
    }

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #0B0914 !important;
        border-right: 1px solid rgba(168, 85, 247, 0.22);
    }
    section[data-testid="stSidebar"] .stMarkdown h1,
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3 {
        color: #E9D5FF !important;
    }

    /* Top Header Bar Transparent */
    header[data-testid="stHeader"] {
        background: rgba(8, 7, 13, 0.7) !important;
        backdrop-filter: blur(10px);
    }

    /* Glassmorphism Metric Cards */
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, rgba(24, 16, 44, 0.85), rgba(12, 10, 20, 0.95));
        border: 1px solid rgba(168, 85, 247, 0.30);
        border-radius: 12px;
        padding: 16px 20px;
        box-shadow: 0 4px 24px rgba(139, 92, 246, 0.10);
        transition: transform 0.15s ease, border-color 0.15s ease;
    }
    div[data-testid="stMetric"]:hover {
        border-color: #A855F7;
        transform: translateY(-2px);
    }
    div[data-testid="stMetricLabel"] {
        color: #A78BFA !important;
        font-size: 0.82rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.04em;
        text-transform: uppercase;
    }
    div[data-testid="stMetricValue"] {
        color: #FFFFFF !important;
        font-size: 1.85rem !important;
        font-weight: 700 !important;
    }

    /* Navigation Tabs */
    button[data-baseweb="tab"] {
        background-color: transparent !important;
        color: #9CA3AF !important;
        font-weight: 600 !important;
        font-size: 0.92rem !important;
        padding: 10px 16px !important;
        border-bottom: 2px solid transparent !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #C084FC !important;
        border-bottom: 2px solid #A855F7 !important;
        background: linear-gradient(180deg, rgba(168, 85, 247, 0.0) 0%, rgba(168, 85, 247, 0.12) 100%) !important;
    }

    /* Expanders & Containers */
    details {
        background-color: rgba(17, 13, 31, 0.75) !important;
        border: 1px solid rgba(168, 85, 247, 0.22) !important;
        border-radius: 10px !important;
    }
    summary {
        color: #E9D5FF !important;
        font-weight: 600 !important;
    }

    /* Inputs & Sliders */
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {
        background-color: #130F22 !important;
        border-color: rgba(168, 85, 247, 0.30) !important;
        color: #F3F0FF !important;
        border-radius: 8px !important;
    }

    /* Tables / Dataframes */
    div[data-testid="stDataFrame"] {
        border: 1px solid rgba(168, 85, 247, 0.25);
        border-radius: 10px;
        overflow: hidden;
    }

    /* Buttons */
    .stButton > button, .stDownloadButton > button {
        background: linear-gradient(90deg, #7E22CE 0%, #9333EA 100%) !important;
        color: #FFFFFF !important;
        border: 1px solid #C084FC !important;
        border-radius: 8px !important;
        font-weight: 600 !important;
        padding: 0.5rem 1.1rem !important;
        box-shadow: 0 0 15px rgba(147, 51, 234, 0.35);
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        background: linear-gradient(90deg, #9333EA 0%, #A855F7 100%) !important;
        box-shadow: 0 0 22px rgba(168, 85, 247, 0.6);
    }

    /* Custom Section Headers & Badges */
    .deal-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        background: rgba(168, 85, 247, 0.15);
        border: 1px solid rgba(168, 85, 247, 0.4);
        color: #D8B4FE;
        font-size: 0.78rem;
        font-weight: 600;
        letter-spacing: 0.04em;
        margin-right: 6px;
        margin-bottom: 12px;
    }
    .card-box {
        background: rgba(17, 13, 30, 0.8);
        border: 1px solid rgba(168, 85, 247, 0.25);
        border-radius: 12px;
        padding: 18px;
        margin-bottom: 14px;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 2. DATA FETCHING ENGINE (CACHED)
# -----------------------------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner=False)
def load_company_data(ticker: str):
    try:
        tk = yf.Ticker(ticker)
        info = tk.info or {}
        fin = tk.financials
        hist = tk.history(period="1y")

        name = info.get("shortName") or info.get("longName") or ticker.upper()
        rev = (info.get("totalRevenue") or 0) / 1e6
        ebitda = (info.get("ebitda") or 0) / 1e6
        cash = (info.get("totalCash") or 0) / 1e6
        debt = (info.get("totalDebt") or 0) / 1e6

        if rev == 0 and fin is not None and not fin.empty and "Total Revenue" in fin.index:
            rev = float(fin.loc["Total Revenue"].iloc[0]) / 1e6
        if ebitda == 0 and fin is not None and not fin.empty and "EBITDA" in fin.index:
            ebitda = float(fin.loc["EBITDA"].iloc[0]) / 1e6

        return {
            "ok": rev > 0 and ebitda > 0,
            "name": name,
            "sector": info.get("sector", "Technology / Industrials"),
            "industry": info.get("industry", "Enterprise Software & Services"),
            "mkt_cap": (info.get("marketCap") or 0) / 1e6,
            "ev": (info.get("enterpriseValue") or 0) / 1e6,
            "pe": info.get("trailingPE", None),
            "ev_ebitda": info.get("enterpriseToEbitda", None),
            "gross_margin": (info.get("grossMargins") or 0) * 100,
            "op_margin": (info.get("operatingMargins") or 0) * 100,
            "summary": info.get("longBusinessSummary", "No company description returned."),
            "rev": round(float(rev), 2) if rev > 0 else 1000.0,
            "ebitda": round(float(ebitda), 2) if ebitda > 0 else 200.0,
            "cash": round(float(cash), 2) if cash > 0 else 50.0,
            "debt": round(float(debt), 2) if debt > 0 else 300.0,
            "hist": hist,
        }
    except Exception:
        return {
            "ok": False,
            "name": ticker.upper(),
            "sector": "N/A",
            "industry": "N/A",
            "mkt_cap": 0.0,
            "ev": 0.0,
            "pe": None,
            "ev_ebitda": None,
            "gross_margin": 0.0,
            "op_margin": 0.0,
            "summary": "Live feed unavailable. Running in manual financial mode.",
            "rev": 1000.0,
            "ebitda": 200.0,
            "cash": 50.0,
            "debt": 300.0,
            "hist": pd.DataFrame(),
        }

# -----------------------------------------------------------------------------
# 3. SIDEBAR CONTROLS ("LBO AUTOMATOR")
# -----------------------------------------------------------------------------
with st.sidebar:
    st.markdown("## 🟣 LBO Automator")
    st.caption("Institutional Buyout & Debt Sizing Engine")

    data_mode = st.radio(
        "Company data",
        ["Live ticker", "Manual entry"],
        horizontal=True,
    )

    live_payload = None
    if data_mode == "Live ticker":
        col_t1, col_t2 = st.columns([2, 1])
        with col_t1:
            ticker_symbol = st.text_input("Ticker", value="DELL", label_visibility="collapsed").strip().upper()
        with col_t2:
            preset = st.selectbox("Quick", ["DELL", "HLT", "TGT", "CRM", "AAPL"], label_visibility="collapsed")
        active_ticker = ticker_symbol if ticker_symbol else preset
        with st.spinner("Pulling SEC / Market data..."):
            live_payload = load_company_data(active_ticker)
        if live_payload["ok"]:
            st.success(f"Connected: **{live_payload['name']}**")
        else:
            st.warning("Ticker incomplete — fallback values loaded.")

    scenario_choice = st.selectbox(
        "Operating Scenario",
        ["Base", "Upside", "Downside"],
        index=0,
    )

    target_hurdle_irr = st.number_input("Sponsor Hurdle IRR (%)", min_value=5.0, max_value=40.0, value=20.0, step=1.0)

    # Defaults from live ticker or manual baseline
    def_name = live_payload["name"] if (data_mode == "Live ticker" and live_payload) else "My target"
    def_rev = live_payload["rev"] if (data_mode == "Live ticker" and live_payload) else 1000.0
    def_ebitda = live_payload["ebitda"] if (data_mode == "Live ticker" and live_payload) else 200.0
    def_cash = live_payload["cash"] if (data_mode == "Live ticker" and live_payload) else 50.0
    def_debt = live_payload["debt"] if (data_mode == "Live ticker" and live_payload) else 300.0

    with st.expander("Company financials (millions)", expanded=True):
        target_name = st.text_input("Name", value=def_name)
        c1, c2 = st.columns(2)
        with c1:
            ltm_rev = st.number_input("Revenue", min_value=1.0, value=float(def_rev), step=50.0)
            da_pct = st.number_input("D&A % rev", min_value=0.0, max_value=30.0, value=4.0, step=0.5)
            nwc_pct = st.number_input("NWC % of Δrev", min_value=-20.0, max_value=50.0, value=10.0, step=1.0)
            cash_bs = st.number_input("Cash", min_value=0.0, value=float(def_cash), step=10.0)
        with c2:
            ltm_ebitda = st.number_input("EBITDA", min_value=1.0, value=float(def_ebitda), step=10.0)
            capex_pct = st.number_input("Capex % rev", min_value=0.0, max_value=30.0, value=5.0, step=0.5)
            tax_rate = st.number_input("Tax rate %", min_value=0.0, max_value=50.0, value=25.0, step=1.0)
            existing_debt = st.number_input("Existing debt", min_value=0.0, value=float(def_debt), step=10.0)

    with st.expander("Valuation & Hold Period", expanded=True):
        entry_mult = st.slider("Entry EV / EBITDA (x)", 4.0, 22.0, 10.0, 0.5)
        exit_mult = st.slider("Exit EV / EBITDA (x)", 4.0, 22.0, 10.5, 0.5)
        hold_years = st.slider("Hold Period (Years)", 3, 7, 5, 1)
        tx_fee_pct = st.slider("Transaction Fees (% EV)", 0.0, 5.0, 2.0, 0.25)
        fin_fee_pct = st.slider("Financing Fees (% Debt)", 0.0, 5.0, 2.0, 0.25)
        min_cash = st.number_input("Minimum Cash on B/S ($M)", min_value=0.0, value=25.0, step=5.0)

    with st.expander("Debt Tranches & Cash Sweep", expanded=False):
        senior_x = st.slider("Senior Term Loan (x EBITDA)", 0.0, 6.0, 3.25, 0.25)
        senior_rate = st.slider("Senior Interest Rate (%)", 3.0, 14.0, 6.5, 0.25)
        senior_amort = st.slider("Senior Mandatory Amort (%/yr)", 0.0, 20.0, 5.0, 1.0)
        sub_x = st.slider("Subordinated Notes (x EBITDA)", 0.0, 4.0, 1.75, 0.25)
        sub_rate = st.slider("Subordinated Interest Rate (%)", 5.0, 18.0, 10.5, 0.25)
        cash_sweep = st.slider("Excess FCF Cash Sweep (%)", 0.0, 100.0, 80.0, 5.0)

    with st.expander("Operating Growth & Margins", expanded=False):
        base_margin_default = round((ltm_ebitda / ltm_rev) * 100, 1)
        rev_growth = st.slider("Annual Revenue Growth (%)", -5.0, 25.0, 6.0, 0.5)
        ebitda_margin = st.slider("Target EBITDA Margin (%)", 5.0, 60.0, float(min(max(base_margin_default, 5.0), 60.0)), 0.5)

# Apply Scenario Deltas dynamically
scen_adj = {
    "Base": {"g_delta": 0.0, "m_delta": 0.0, "exit_delta": 0.0},
    "Upside": {"g_delta": 2.5, "m_delta": 1.5, "exit_delta": 1.0},
    "Downside": {"g_delta": -2.5, "m_delta": -1.5, "exit_delta": -1.0},
}[scenario_choice]

eff_growth = (rev_growth + scen_adj["g_delta"]) / 100.0
eff_margin = max((ebitda_margin + scen_adj["m_delta"]) / 100.0, 0.01)
eff_exit_mult = max(exit_mult + scen_adj["exit_delta"], 2.0)

# -----------------------------------------------------------------------------
# 4. CORE LBO CALCULATION ENGINE
# -----------------------------------------------------------------------------
def compute_lbo(
    e_mult: float,
    x_mult: float,
    years: int,
    s_lev: float,
    sub_lev: float,
    g_rate: float,
    m_rate: float,
):
    purchase_ev = ltm_ebitda * e_mult
    senior_init = ltm_ebitda * s_lev
    sub_init = ltm_ebitda * sub_lev
    total_new_debt = senior_init + sub_init

    tx_fees = purchase_ev * (tx_fee_pct / 100.0)
    fin_fees = total_new_debt * (fin_fee_pct / 100.0)

    total_uses = purchase_ev + existing_debt + tx_fees + fin_fees + min_cash
    cash_used = min(cash_bs, total_uses)
    sponsor_equity = max(total_uses - total_new_debt - cash_used, 1.0)
    total_sources = senior_init + sub_init + cash_used + sponsor_equity

    rows = []
    prev_rev = ltm_rev
    s_open = senior_init
    sub_open = sub_init
    cum_cash = min_cash

    for yr in range(1, years + 1):
        rev = prev_rev * (1.0 + g_rate)
        ebitda = rev * m_rate
        da = rev * (da_pct / 100.0)
        ebit = ebitda - da

        s_int = s_open * (senior_rate / 100.0)
        sub_int = sub_open * (sub_rate / 100.0)
        tot_int = s_int + sub_int

        ebt = ebit - tot_int
        taxes = max(0.0, ebt * (tax_rate / 100.0))
        net_inc = ebt - taxes

        capex = rev * (capex_pct / 100.0)
        d_nwc = (rev - prev_rev) * (nwc_pct / 100.0)
        fcf = net_inc + da - capex - d_nwc

        mand_amort = min(s_open, senior_init * (senior_amort / 100.0))
        rem_fcf = fcf - mand_amort

        opt_s = 0.0
        opt_sub = 0.0
        cash_build = 0.0

        if rem_fcf >= 0:
            sweep_pool = rem_fcf * (cash_sweep / 100.0)
            opt_s = min(max(s_open - mand_amort, 0.0), sweep_pool)
            leftover = sweep_pool - opt_s
            opt_sub = min(sub_open, leftover)
            cash_build = rem_fcf - opt_s - opt_sub
        else:
            # Deficit absorbed by cash first, then revolving senior draw
            deficit = abs(rem_fcf)
            cash_draw = min(max(cum_cash - min_cash, 0.0), deficit)
            cum_cash -= cash_draw
            revolver_draw = deficit - cash_draw
            s_open += revolver_draw

        s_close = max(s_open - mand_amort - opt_s, 0.0)
        sub_close = max(sub_open - opt_sub, 0.0)
        cum_cash += cash_build
        tot_debt_close = s_close + sub_close
        net_debt_close = tot_debt_close - cum_cash

        rows.append({
            "Year": f"Year {yr}",
            "Yr_Num": yr,
            "Revenue": rev,
            "EBITDA": ebitda,
            "D&A": da,
            "EBIT": ebit,
            "Interest": tot_int,
            "EBT": ebt,
            "Taxes": taxes,
            "Net Income": net_inc,
            "CapEx": capex,
            "Δ NWC": d_nwc,
            "Levered FCF": fcf,
            "Senior Open": s_open,
            "Senior Paydown": mand_amort + opt_s,
            "Senior Close": s_close,
            "Sub Close": sub_close,
            "Total Debt": tot_debt_close,
            "Cash": cum_cash,
            "Net Debt": net_debt_close,
            "Net Lev (x)": net_debt_close / ebitda if ebitda > 0 else 0.0,
            "Int Coverage (x)": ebitda / tot_int if tot_int > 0 else 99.0,
        })

        prev_rev = rev
        s_open = s_close
        sub_open = sub_close

    df_sched = pd.DataFrame(rows)
    exit_ebitda = df_sched["EBITDA"].iloc[-1]
    exit_ev = exit_ebitda * x_mult
    end_debt = df_sched["Total Debt"].iloc[-1]
    end_cash = df_sched["Cash"].iloc[-1]
    exit_equity = exit_ev - end_debt + end_cash

    moic = exit_equity / sponsor_equity if sponsor_equity > 0 else 0.0
    irr = ((moic ** (1.0 / years)) - 1.0) * 100.0 if moic > 0 else -100.0

    # Exact Attribution Bridge (sums algebraically from Sponsor Equity to Exit Equity)
    attr_ebitda = (exit_ebitda - ltm_ebitda) * e_mult
    attr_multiple = (x_mult - e_mult) * exit_ebitda
    attr_debt_cash = (total_new_debt - end_debt) + (end_cash - cash_used)
    attr_fees = -(tx_fees + fin_fees)

    return {
        "purchase_ev": purchase_ev,
        "senior_init": senior_init,
        "sub_init": sub_init,
        "total_new_debt": total_new_debt,
        "tx_fees": tx_fees,
        "fin_fees": fin_fees,
        "cash_used": cash_used,
        "sponsor_equity": sponsor_equity,
        "total_sources": total_sources,
        "total_uses": total_uses,
        "df": df_sched,
        "exit_ebitda": exit_ebitda,
        "exit_ev": exit_ev,
        "end_debt": end_debt,
        "end_cash": end_cash,
        "exit_equity": exit_equity,
        "moic": moic,
        "irr": irr,
        "attr_ebitda": attr_ebitda,
        "attr_multiple": attr_multiple,
        "attr_debt_cash": attr_debt_cash,
        "attr_fees": attr_fees,
    }

res = compute_lbo(entry_mult, eff_exit_mult, hold_years, senior_x, sub_x, eff_growth, eff_margin)
df_model = res["df"]

# -----------------------------------------------------------------------------
# 5. MAIN DASHBOARD HEADER & KPI RIBBON
# -----------------------------------------------------------------------------
st.markdown(f"# {target_name} · LBO")
mode_label = f"LIVE TICKER ({active_ticker})" if data_mode == "Live ticker" else "MANUAL MODEL"
st.markdown(
    f'<span class="deal-badge">{mode_label}</span>'
    f'<span class="deal-badge">FIGURES IN $ MILLIONS</span>'
    f'<span class="deal-badge">SCENARIO: {scenario_choice.upper()}</span>'
    f'<span class="deal-badge">{hold_years}-YEAR HOLD</span>'
    f'<span class="deal-badge">OPENING-BALANCE INTEREST</span>',
    unsafe_allow_html=True,
)

irr_spread = res["irr"] - target_hurdle_irr
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("IRR", f"{res['irr']:.1f}%", f"{irr_spread:+.1f} pts vs {target_hurdle_irr:.0f}% target")
m2.metric("MOIC", f"{res['moic']:.2f}x", f"${res['exit_equity'] - res['sponsor_equity']:,.0f}M net gain")
m3.metric("Sponsor equity", f"${res['sponsor_equity']:,.0f}M", f"{(res['sponsor_equity']/res['total_sources'])*100:.1f}% of cap")
m4.metric("Entry / Exit EV", f"{entry_mult:.1f}x → {eff_exit_mult:.1f}x", f"${res['purchase_ev']:,.0f}M → ${res['exit_ev']:,.0f}M")
m5.metric("Exit equity", f"${res['exit_equity']:,.0f}M", f"Net debt: ${res['end_debt'] - res['end_cash']:,.0f}M")

st.markdown("<br>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 6. SEVEN INTERACTIVE TABS
# -----------------------------------------------------------------------------
tab_over, tab_op, tab_sens, tab_scen, tab_comp, tab_learn, tab_exp = st.tabs([
    "Overview",
    "Operating model & debt",
    "Sensitivities",
    "Scenarios",
    "Company",
    "Learn",
    "Export",
])

# === TAB 1: OVERVIEW ===
with tab_over:
    col_su, col_wf = st.columns([1.05, 1.15], gap="large")

    with col_su:
        st.subheader("Sources & uses")
        su_rows = [
            ("Source", "Senior term loan", res["senior_init"], res["senior_init"] / res["total_sources"] * 100),
            ("Source", "Subordinated notes", res["sub_init"], res["sub_init"] / res["total_sources"] * 100),
            ("Source", "Existing cash utilized", res["cash_used"], res["cash_used"] / res["total_sources"] * 100),
            ("Source", "Sponsor equity", res["sponsor_equity"], res["sponsor_equity"] / res["total_sources"] * 100),
            ("Source", "Total sources", res["total_sources"], 100.0),
            ("Use", "Purchase enterprise value", res["purchase_ev"], res["purchase_ev"] / res["total_uses"] * 100),
            ("Use", "Refinanced existing debt", existing_debt, existing_debt / res["total_uses"] * 100),
            ("Use", "Transaction fees", res["tx_fees"], res["tx_fees"] / res["total_uses"] * 100),
            ("Use", "Financing fees", res["fin_fees"], res["fin_fees"] / res["total_uses"] * 100),
            ("Use", "Minimum cash to balance sheet", min_cash, min_cash / res["total_uses"] * 100),
            ("Use", "Total uses", res["total_uses"], 100.0),
        ]
        df_su = pd.DataFrame(su_rows, columns=["Side", "Item", "Amount ($M)", "% of total"])
        st.dataframe(
            df_su.style.format({"Amount ($M)": "{:,.1f}", "% of total": "{:.1f}%"}),
            use_container_width=True,
            hide_index=True,
            height=425,
        )

    with col_wf:
        st.subheader("Where the return comes from")
        wf_labels = [
            "Sponsor<br>equity",
            "EBITDA<br>growth",
            "Multiple<br>expansion",
            "Debt paydown<br>& cash",
            "Fees<br>drag",
            "Exit<br>equity",
        ]
        wf_values = [
            res["sponsor_equity"],
            res["attr_ebitda"],
            res["attr_multiple"],
            res["attr_debt_cash"],
            res["attr_fees"],
            res["exit_equity"],
        ]
        wf_measures = ["absolute", "relative", "relative", "relative", "relative", "total"]

        fig_wf = go.Figure(
            go.Waterfall(
                orientation="v",
                measure=wf_measures,
                x=wf_labels,
                y=wf_values,
                text=[f"{v:+,.0f}" if m == "relative" else f"{v:,.0f}" for v, m in zip(wf_values, wf_measures)],
                textposition="outside",
                textfont=dict(color="#F3F0FF", size=12, family="sans-serif"),
                connector=dict(line=dict(color="rgba(192, 132, 252, 0.35)", width=1.5, dash="dot")),
                increasing=dict(marker=dict(color="#9333EA", line=dict(color="#C084FC", width=1.5))),
                decreasing=dict(marker=dict(color="#F43F5E", line=dict(color="#FDA4AF", width=1.5))),
                totals=dict(marker=dict(color="#3B0764", line=dict(color="#A855F7", width=2))),
            )
        )
        max_y = max(res["exit_equity"], res["sponsor_equity"]) * 1.25
        fig_wf.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(17,13,30,0.65)",
            font=dict(color="#E9D5FF"),
            height=425,
            margin=dict(l=20, r=20, t=30, b=20),
            yaxis=dict(
                gridcolor="rgba(168, 85, 247, 0.14)",
                zerolinecolor="rgba(168, 85, 247, 0.3)",
                range=[0, max(max_y, 100)],
                title="$ Millions",
            ),
            xaxis=dict(gridcolor="rgba(0,0,0,0)"),
            showlegend=False,
        )
        st.plotly_chart(fig_wf, use_container_width=True)

    # Credit & Covenant Diagnostics Strip
    entry_lev_total = res["total_new_debt"] / ltm_ebitda
    yr1_cov = df_model["Int Coverage (x)"].iloc[0]
    exit_net_lev = df_model["Net Lev (x)"].iloc[-1]
    c_diag1, c_diag2, c_diag3 = st.columns(3)
    with c_diag1:
        st.info(f"**Opening Leverage:** {entry_lev_total:.2f}x EBITDA ({senior_x:.2f}x Senior / {sub_x:.2f}x Sub)")
    with c_diag2:
        if yr1_cov >= 2.0:
            st.success(f"**Year 1 Interest Coverage:** {yr1_cov:.2f}x (Healthy > 2.0x covenant)")
        else:
            st.error(f"**Year 1 Interest Coverage:** {yr1_cov:.2f}x (Tight < 2.0x covenant)")
    with c_diag3:
        st.info(f"**Exit Net Leverage:** {exit_net_lev:.2f}x EBITDA (De-leveraged by {entry_lev_total - exit_net_lev:+.2f}x)")

# === TAB 2: OPERATING MODEL & DEBT ===
with tab_op:
    st.subheader("Projected Income Statement, Cash Flow & Debt Schedule ($M)")

    disp_cols = [
        "Year", "Revenue", "EBITDA", "EBIT", "Interest",
        "Taxes", "Net Income", "CapEx", "Δ NWC", "Levered FCF",
        "Senior Close", "Sub Close", "Cash", "Net Debt", "Net Lev (x)"
    ]
    fmt_dict = {col: "{:,.1f}" for col in disp_cols if col not in ["Year", "Net Lev (x)"]}
    fmt_dict["Net Lev (x)"] = "{:.2f}x"

    st.dataframe(
        df_model[disp_cols].style.format(fmt_dict),
        use_container_width=True,
        hide_index=True,
    )

    st.markdown("<br>", unsafe_allow_html=True)
    ch1, ch2 = st.columns(2, gap="large")

    with ch1:
        st.subheader("De-Leveraging Trajectory")
        fig_debt = go.Figure()
        fig_debt.add_trace(go.Bar(
            x=df_model["Year"],
            y=df_model["Senior Close"],
            name="Senior Term Loan",
            marker_color="#7E22CE",
        ))
        fig_debt.add_trace(go.Bar(
            x=df_model["Year"],
            y=df_model["Sub Close"],
            name="Subordinated Notes",
            marker_color="#C084FC",
        ))
        fig_debt.add_trace(go.Scatter(
            x=df_model["Year"],
            y=df_model["Net Lev (x)"],
            name="Net Debt / EBITDA (x)",
            yaxis="y2",
            mode="lines+markers",
            line=dict(color="#38BDF8", width=3),
            marker=dict(size=8),
        ))
        fig_debt.update_layout(
            barmode="stack",
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(17,13,30,0.65)",
            font=dict(color="#E9D5FF"),
            height=360,
            margin=dict(l=15, r=15, t=25, b=15),
            legend=dict(orientation="h", y=1.12),
            yaxis=dict(title="Debt ($M)", gridcolor="rgba(168,85,247,0.14)"),
            yaxis2=dict(title="Leverage (x)", overlaying="y", side="right", showgrid=False),
        )
        st.plotly_chart(fig_debt, use_container_width=True)

    with ch2:
        st.subheader("Revenue, EBITDA & Levered FCF")
        fig_op = go.Figure()
        fig_op.add_trace(go.Bar(
            x=df_model["Year"],
            y=df_model["Revenue"],
            name="Revenue",
            marker_color="rgba(139, 92, 246, 0.35)",
            marker_line=dict(color="#8B5CF6", width=1.5),
        ))
        fig_op.add_trace(go.Scatter(
            x=df_model["Year"],
            y=df_model["EBITDA"],
            name="EBITDA",
            mode="lines+markers",
            line=dict(color="#C084FC", width=3),
        ))
        fig_op.add_trace(go.Scatter(
            x=df_model["Year"],
            y=df_model["Levered FCF"],
            name="Levered FCF",
            mode="lines+markers",
            line=dict(color="#34D399", width=3),
        ))
        fig_op.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(17,13,30,0.65)",
            font=dict(color="#E9D5FF"),
            height=360,
            margin=dict(l=15, r=15, t=25, b=15),
            legend=dict(orientation="h", y=1.12),
            yaxis=dict(title="$ Millions", gridcolor="rgba(168,85,247,0.14)"),
        )
        st.plotly_chart(fig_op, use_container_width=True)

# === TAB 3: SENSITIVITIES ===
with tab_sens:
    st.subheader("Sponsor IRR Sensitivity Matrices")
    st.caption("Purple-to-emerald cells indicate deals exceeding your hurdle rate; crimson cells fall below target.")

    def color_irr_matrix(val):
        if pd.isna(val):
            return ""
        if val >= target_hurdle_irr + 5:
            return "background-color: rgba(16, 185, 129, 0.32); color: #A7F3D0; font-weight: 700;"
        elif val >= target_hurdle_irr:
            return "background-color: rgba(168, 85, 247, 0.35); color: #F3E8FF; font-weight: 700;"
        elif val >= target_hurdle_irr - 5:
            return "background-color: rgba(139, 92, 246, 0.15); color: #DDD6FE;"
        else:
            return "background-color: rgba(244, 63, 94, 0.25); color: #FECDD3;"

    s_col1, s_col2 = st.columns(2, gap="large")

    # Matrix 1: Entry Multiple vs Exit Multiple
    with s_col1:
        st.markdown("**1. Entry EV/EBITDA (Rows) vs. Exit EV/EBITDA (Columns)**")
        entry_grid = [round(entry_mult + d, 1) for d in [-2.0, -1.0, 0.0, 1.0, 2.0] if entry_mult + d > 2.0]
        exit_grid = [round(eff_exit_mult + d, 1) for d in [-2.0, -1.0, 0.0, 1.0, 2.0] if eff_exit_mult + d > 2.0]

        mat1 = {}
        for xm in exit_grid:
            col_vals = []
            for em in entry_grid:
                sim = compute_lbo(em, xm, hold_years, senior_x, sub_x, eff_growth, eff_margin)
                col_vals.append(sim["irr"])
            mat1[f"Exit {xm:.1f}x"] = col_vals

        df_mat1 = pd.DataFrame(mat1, index=[f"Entry {em:.1f}x" for em in entry_grid])
        st.dataframe(
            df_mat1.style.format("{:.1f}%").map(color_irr_matrix),
            use_container_width=True,
        )

    # Matrix 2: Total Leverage vs Exit Multiple
    with s_col2:
        st.markdown("**2. Senior Leverage (Rows) vs. Exit EV/EBITDA (Columns)**")
        lev_grid = [round(max(senior_x + d, 0.0), 2) for d in [-1.5, -0.75, 0.0, 0.75, 1.5]]
        lev_grid = sorted(list(set(lev_grid)))

        mat2 = {}
        for xm in exit_grid:
            col_vals = []
            for lv in lev_grid:
                sim = compute_lbo(entry_mult, xm, hold_years, lv, sub_x, eff_growth, eff_margin)
                col_vals.append(sim["irr"])
            mat2[f"Exit {xm:.1f}x"] = col_vals

        df_mat2 = pd.DataFrame(mat2, index=[f"Senior {lv:.2f}x" for lv in lev_grid])
        st.dataframe(
            df_mat2.style.format("{:.1f}%").map(color_irr_matrix),
            use_container_width=True,
        )

    # Matrix 3: Revenue Growth vs EBITDA Margin
    st.markdown("<br>**3. Annual Revenue Growth (Rows) vs. Target EBITDA Margin (Columns)**", unsafe_allow_html=True)
    g_grid = [round((eff_growth * 100) + d, 1) for d in [-4.0, -2.0, 0.0, 2.0, 4.0]]
    m_grid = [round(max((eff_margin * 100) + d, 2.0), 1) for d in [-4.0, -2.0, 0.0, 2.0, 4.0]]
    mat3 = {}
    for mg in m_grid:
        col_vals = []
        for gr in g_grid:
            sim = compute_lbo(entry_mult, eff_exit_mult, hold_years, senior_x, sub_x, gr / 100.0, mg / 100.0)
            col_vals.append(sim["irr"])
        mat3[f"Margin {mg:.1f}%"] = col_vals
    df_mat3 = pd.DataFrame(mat3, index=[f"Growth {gr:+.1f}%" for gr in g_grid])
    st.dataframe(df_mat3.style.format("{:.1f}%").map(color_irr_matrix), use_container_width=True)

# === TAB 4: SCENARIOS ===
with tab_scen:
    st.subheader("Downside vs. Base vs. Upside Case Comparison")
    scen_specs = [
        ("Downside Case", -2.5, -1.5, -1.0),
        ("Base Case", 0.0, 0.0, 0.0),
        ("Upside Case", 2.5, 1.5, 1.0),
    ]
    scen_table = []
    for label, gd, md, xd in scen_specs:
        g_s = (rev_growth + gd) / 100.0
        m_s = max((ebitda_margin + md) / 100.0, 0.01)
        x_s = max(exit_mult + xd, 2.0)
        out = compute_lbo(entry_mult, x_s, hold_years, senior_x, sub_x, g_s, m_s)
        scen_table.append({
            "Scenario": label,
            "Rev Growth": f"{g_s*100:.1f}%",
            "EBITDA Margin": f"{m_s*100:.1f}%",
            "Exit Multiple": f"{x_s:.1f}x",
            "Exit EBITDA ($M)": out["exit_ebitda"],
            "Exit EV ($M)": out["exit_ev"],
            "Ending Net Debt ($M)": out["end_debt"] - out["end_cash"],
            "Exit Equity ($M)": out["exit_equity"],
            "MOIC": out["moic"],
            "IRR (%)": out["irr"],
        })
    df_scen = pd.DataFrame(scen_table)
    st.dataframe(
        df_scen.style.format({
            "Exit EBITDA ($M)": "{:,.1f}",
            "Exit EV ($M)": "{:,.1f}",
            "Ending Net Debt ($M)": "{:,.1f}",
            "Exit Equity ($M)": "{:,.1f}",
            "MOIC": "{:.2f}x",
            "IRR (%)": "{:.1f}%",
        }),
        use_container_width=True,
        hide_index=True,
    )

    fig_sc = go.Figure()
    fig_sc.add_trace(go.Bar(
        x=df_scen["Scenario"],
        y=df_scen["IRR (%)"],
        name="Sponsor IRR (%)",
        marker_color=["#F43F5E", "#9333EA", "#10B981"],
        text=[f"{v:.1f}%" for v in df_scen["IRR (%)"]],
        textposition="outside",
    ))
    fig_sc.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(17,13,30,0.65)",
        font=dict(color="#E9D5FF"),
        height=340,
        yaxis=dict(title="IRR (%)", gridcolor="rgba(168,85,247,0.14)", range=[0, max(df_scen["IRR (%)"].max() * 1.25, 25)]),
    )
    st.plotly_chart(fig_sc, use_container_width=True)

# === TAB 5: COMPANY ===
with tab_comp:
    st.subheader(f"Target Profile · {target_name}")
    if data_mode == "Live ticker" and live_payload and live_payload["ok"]:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Market Cap", f"${live_payload['mkt_cap']:,.0f}M")
        k2.metric("Enterprise Value", f"${live_payload['ev']:,.0f}M")
        k3.metric("Trading EV/EBITDA", f"{live_payload['ev_ebitda']:.1f}x" if live_payload["ev_ebitda"] else "N/A")
        k4.metric("Operating Margin", f"{live_payload['op_margin']:.1f}%")

        st.markdown(f"**Sector:** {live_payload['sector']} &nbsp;|&nbsp; **Industry:** {live_payload['industry']}")
        st.write(live_payload["summary"])

        if not live_payload["hist"].empty:
            hist_df = live_payload["hist"].reset_index()
            fig_px = go.Figure(
                go.Scatter(
                    x=hist_df["Date"],
                    y=hist_df["Close"],
                    fill="tozeroy",
                    fillcolor="rgba(147, 51, 234, 0.18)",
                    line=dict(color="#A855F7", width=2.5),
                    name="Close Price",
                )
            )
            fig_px.update_layout(
                title=f"{active_ticker} · 1-Year Public Trading History",
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(17,13,30,0.65)",
                font=dict(color="#E9D5FF"),
                height=320,
                yaxis=dict(title="Share Price ($)", gridcolor="rgba(168,85,247,0.14)"),
            )
            st.plotly_chart(fig_px, use_container_width=True)
    else:
        st.info("Switch sidebar **Company data** to **Live ticker** to pull real-time SEC financials, trading multiples, and a 1-year price chart.")
        st.markdown(f"""
        * **Implied Entry Enterprise Value:** ${res['purchase_ev']:,.1f}M (`{entry_mult:.1f}x` LTM EBITDA)
        * **Implied LTM EBITDA Margin:** `{(ltm_ebitda/ltm_rev)*100:.1f}%`
        * **Total Debt Financing Raised:** ${res['total_new_debt']:,.1f}M (`{(senior_x + sub_x):.2f}x` EBITDA)
        """)

# === TAB 6: LEARN ===
with tab_learn:
    st.subheader("Private Equity LBO Mechanics — Quick Reference")
    st.markdown("""
    **1. The Three Engines of LBO Value Creation**
    * **De-Leveraging (Debt Paydown):** Using the company's own free cash flow over the hold period to pay off acquisition debt, transferring enterprise value from lenders to equity sponsors.
    * **Operational Improvement (EBITDA Growth):** Expanding revenue and EBITDA margins so that even at a flat exit multiple, Enterprise Value rises substantially.
    * **Multiple Expansion:** Acquiring a business at a disciplined entry multiple (e.g., `10.0x`) and exiting at a higher valuation (e.g., `11.5x`) due to scale or market re-rating.

    **2. Debt Tranche Hierarchy**
    * **Senior Term Loan:** Lowest interest rate, secured by company assets, requires mandatory annual principal amortization (`5%/yr`), and receives first priority in the Excess Cash Flow sweep.
    * **Subordinated / Mezzanine Notes:** Higher interest rate to compensate for junior priority; typically bullet maturity (paid off only after Senior Debt is retired or at exit).
    """)

# === TAB 7: EXPORT ===
with tab_exp:
    st.subheader("Export Model & Investment Committee (IC) Memo")

    memo_text = f"""# INVESTMENT COMMITTEE DEAL SUMMARY: {target_name.upper()}
- **Model Mode:** {mode_label} | **Scenario:** {scenario_choice} | **Hold Period:** {hold_years} Years
- **Entry Valuation:** ${res['purchase_ev']:,.1f}M ({entry_mult:.1f}x LTM EBITDA of ${ltm_ebitda:,.1f}M)
- **Exit Valuation:** ${res['exit_ev']:,.1f}M ({eff_exit_mult:.1f}x Year {hold_years} EBITDA of ${res['exit_ebitda']:,.1f}M)

## CAPITALIZATION & RETURNS
- **Sponsor Equity Check:** ${res['sponsor_equity']:,.1f}M ({(res['sponsor_equity']/res['total_sources'])*100:.1f}% of Sources)
- **Total Acquisition Debt:** ${res['total_new_debt']:,.1f}M ({senior_x + sub_x:.2f}x EBITDA)
- **Exit Equity Proceeds:** ${res['exit_equity']:,.1f}M
- **Projected Returns:** **{res['irr']:.1f}% IRR** | **{res['moic']:.2f}x MOIC**

## VALUE CREATION BRIDGE
- EBITDA Growth Contribution: ${res['attr_ebitda']:+,.1f}M
- Multiple Expansion Contribution: ${res['attr_multiple']:+,.1f}M
- Debt Paydown & Cash Generation: ${res['attr_debt_cash']:+,.1f}M
- Transaction & Financing Fees Drag: ${res['attr_fees']:+,.1f}M
"""
    st.text_area("Generated IC Deal Memo", value=memo_text, height=300)

    e1, e2, e3 = st.columns(3)
    with e1:
        st.download_button(
            "Download Operating & Debt CSV",
            data=df_model.to_csv(index=False).encode("utf-8"),
            file_name=f"{target_name.lower().replace(' ', '_')}_lbo_schedule.csv",
            mime="text/csv",
        )
    with e2:
        st.download_button(
            "Download Sensitivity Matrix CSV",
            data=df_mat1.to_csv().encode("utf-8"),
            file_name=f"{target_name.lower().replace(' ', '_')}_irr_sensitivity.csv",
            mime="text/csv",
        )
    with e3:
        st.download_button(
            "Download IC Deal Memo (.md)",
            data=memo_text.encode("utf-8"),
            file_name=f"{target_name.lower().replace(' ', '_')}_ic_memo.md",
            mime="text/markdown",
        )
