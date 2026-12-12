"""LBO Model Automator - Streamlit app.   Run:  streamlit run app.py"""
from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from lbo.data import Company, DataError, from_manual, from_yfinance
from lbo.engine import (SCENARIOS, Assumptions, apply_scenario, breakeven_exit_multiple,
                        fade_path, max_entry_multiple_for_irr, run_lbo, sensitivity)
from lbo.excel_export import export_excel

st.set_page_config(page_title="LBO Model Automator", page_icon="📈", layout="wide")

# Validated categorical slots 1-3 (blue, orange, aqua) from the dataviz reference palette,
# plus a single-hue blue ramp for heatmaps.
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"
BLUE_RAMP = [[0, "#eaf2fc"], [0.5, "#7fb2ee"], [1, "#0f4c9a"]]


def style(fig: go.Figure, height=360) -> go.Figure:
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=40, b=10), plot_bgcolor="white",
        paper_bgcolor="white", font=dict(color=INK, size=13),
        legend=dict(orientation="h", y=-0.15), title_font=dict(size=15),
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zeroline=False)
    return fig


def m(x: float) -> str:
    return f"{x:,.0f}" if abs(x) >= 100 else f"{x:,.1f}"


def pct(x: float) -> str:
    return "n/a" if x is None or pd.isna(x) else f"{x:.1%}"


# ----------------------------------------------------------------------
# data loading
# ----------------------------------------------------------------------
@st.cache_data(ttl=3600, show_spinner="Pulling financials...")
def fetch(ticker: str) -> Company:
    return from_yfinance(ticker)


st.sidebar.title("LBO Automator")
mode = st.sidebar.radio("Company data", ["Live ticker", "Manual entry"], horizontal=True)
company: Company | None = None

if mode == "Live ticker":
    t = st.sidebar.text_input("Ticker", value=st.session_state.get("ticker", ""),
                              placeholder="e.g. AAPL, RELIANCE.NS, ASIANPAINT.NS",
                              help="Yahoo Finance tickers. Indian listings need .NS or .BO.")
    if st.sidebar.button("Load financials", type="primary") and t:
        st.session_state["ticker"] = t.strip().upper()
        st.session_state.pop("fetch_error", None)
    if st.session_state.get("ticker"):
        try:
            company = fetch(st.session_state["ticker"])
        except DataError as e:
            st.sidebar.error(str(e))
            st.sidebar.caption("Switch to Manual entry to type the numbers in yourself.")
else:
    with st.sidebar.expander("Company financials (millions)", expanded=True):
        name = st.text_input("Name", "My target")
        rev = st.number_input("Revenue", min_value=0.0, value=1000.0, step=50.0)
        ebd = st.number_input("EBITDA", min_value=0.0, value=200.0, step=10.0)
        c1, c2 = st.columns(2)
        da_i = c1.number_input("D&A % rev", 0.0, 25.0, 4.0, 0.5) / 100
        cx_i = c2.number_input("Capex % rev", 0.0, 40.0, 5.0, 0.5) / 100
        nw_i = c1.number_input("NWC % of Δrev", 0.0, 40.0, 10.0, 1.0) / 100
        tx_i = c2.number_input("Tax rate %", 0.0, 50.0, 25.0, 1.0) / 100
        cash_i = c1.number_input("Cash", 0.0, value=50.0)
        debt_i = c2.number_input("Existing debt", 0.0, value=300.0)
        mc_i = st.number_input("Market cap (0 = private)", 0.0, value=0.0)
        cur_i = st.text_input("Currency", "")
    try:
        company = from_manual(name, rev, ebd, da_i, cx_i, nw_i, tx_i, cash_i, debt_i,
                              mc_i or None, cur_i)
    except DataError as e:
        st.sidebar.error(str(e))

if company is None:
    st.title("LBO Model Automator")
    st.write("Pull a company's financials, then flex leverage, exit multiple and hold period "
             "and watch IRR, MOIC and the value bridge respond.")
    st.info("Enter a ticker in the sidebar and press **Load financials**, or switch to **Manual entry**.")
    st.stop()

ck = company.ticker  # widget keys include the ticker so defaults reset when the company changes
cur = company.currency

# ----------------------------------------------------------------------
# assumptions
# ----------------------------------------------------------------------
sb = st.sidebar
sb.divider()
sb.subheader("Deal")
has_mc = company.market_ev is not None
entry_mode = sb.radio("Entry price set by", ["Premium to market cap", "EV / EBITDA multiple"]
                      if has_mc else ["EV / EBITDA multiple"], key=f"em{ck}")
if entry_mode == "Premium to market cap":
    prem = sb.slider("Takeover premium", 0, 60, 25, 5, format="%d%%", key=f"pr{ck}",
                     help="Paid over the current market cap. Existing net debt is refinanced.") / 100
    entry_ev = company.market_cap * (1 + prem) + company.debt - company.cash
else:
    default_mult = float(np.clip(round(company.market_ev / company.ebitda, 1), 4, 25)) if has_mc else 10.0
    mult_in = sb.slider("Entry EV / EBITDA", 4.0, 25.0, default_mult, 0.1, format="%.1fx", key=f"en{ck}")
    entry_ev = mult_in * company.ebitda
fee1 = sb.slider("Transaction fees (% of EV)", 0.0, 5.0, 2.0, 0.25, key=f"f1{ck}") / 100
fee2 = sb.slider("Financing fees (% of debt)", 0.0, 5.0, 2.0, 0.25, key=f"f2{ck}") / 100
min_cash = sb.number_input("Minimum cash kept in business", 0.0, value=float(round(company.cash * 0.5, 1)),
                           key=f"mc{ck}")
entry_mult = entry_ev / company.ebitda

sb.subheader("Financing")
lev = sb.slider("Total leverage (x EBITDA)", 0.0, 9.0, 5.0, 0.25, format="%.2fx", key=f"lv{ck}",
                help="More debt = smaller equity cheque = higher IRR if things go well, bigger risk if not.")
sr_share = sb.slider("Senior share of debt", 0, 100, 65, 5, format="%d%%", key=f"ss{ck}") / 100
sr_rate = sb.slider("Senior rate", 3.0, 15.0, 9.0, 0.25, format="%.2f%%", key=f"sr{ck}") / 100
sub_rate = sb.slider("Subordinated rate", 6.0, 20.0, 12.0, 0.25, format="%.2f%%", key=f"sb{ck}") / 100
amort = sb.slider("Senior mandatory amortisation (%/yr)", 0.0, 10.0, 1.0, 0.5, key=f"am{ck}") / 100
sweep = sb.slider("Cash sweep (% of excess cash)", 0, 100, 100, 10, format="%d%%", key=f"sw{ck}") / 100

sb.subheader("Exit")
hold = sb.slider("Hold period (years)", 1, 10, 5, 1, key=f"hp{ck}")
exit_default = float(np.clip(round(entry_mult, 1), 3.0, 30.0))
exit_mult = sb.slider("Exit EV / EBITDA", 3.0, 30.0, exit_default, 0.1, format="%.1fx", key=f"ex{ck}",
                      help="Defaults to the entry multiple, i.e. no multiple expansion.")
target_irr = sb.slider("Target IRR", 10, 35, 20, 1, format="%d%%", key=f"ti{ck}") / 100

sb.subheader("Operations")
scenario = sb.radio("Scenario", list(SCENARIOS), horizontal=True, key=f"sc{ck}",
                    help="Upside: +2pt growth, +1pt margin. Downside: -3pt growth, -2pt margin.")
g_def = float(np.clip(company.revenue_cagr, -0.05, 0.25))
g1 = sb.slider("Revenue growth, year 1", -10.0, 30.0, round(g_def * 100, 1), 0.5, format="%.1f%%", key=f"g1{ck}") / 100
g2 = sb.slider("Revenue growth at exit year", -10.0, 30.0, round(min(g_def, 0.04) * 100, 1), 0.5,
               format="%.1f%%", key=f"g2{ck}") / 100
mt = sb.slider("EBITDA margin at exit year", 2.0, 60.0, round(company.margin * 100, 1), 0.5,
               format="%.1f%%", key=f"mt{ck}") / 100
with sb.expander("Cash flow ratios"):
    da_p = st.slider("D&A % revenue", 0.0, 25.0, round(company.da_pct * 100, 1), 0.5, key=f"da{ck}") / 100
    cx_p = st.slider("Capex % revenue", 0.0, 40.0, round(company.capex_pct * 100, 1), 0.5, key=f"cx{ck}") / 100
    nw_p = st.slider("NWC % of Δ revenue", 0.0, 40.0, round(company.nwc_pct * 100, 1), 1.0, key=f"nw{ck}") / 100
    tx_p = st.slider("Tax rate", 0.0, 50.0, round(company.tax_rate * 100, 1), 1.0, key=f"tx{ck}") / 100

base = Assumptions(
    revenue0=company.revenue, ebitda0=company.ebitda,
    growth=fade_path(g1, g2, hold), margin=fade_path(company.margin, mt, hold),
    da_pct=da_p, capex_pct=cx_p, nwc_pct=nw_p, tax_rate=tx_p,
    entry_ev=entry_ev, txn_fee_pct=fee1, fin_fee_pct=fee2, min_cash=min_cash,
    total_leverage=lev, senior_pct=sr_share, senior_rate=sr_rate, sub_rate=sub_rate,
    senior_amort_pct=amort, sweep_pct=sweep, exit_multiple=exit_mult, hold_years=hold,
)
a = apply_scenario(base, scenario)

try:
    res = run_lbo(a)
except ValueError as e:
    st.title(company.name)
    st.error(str(e))
    st.stop()

# ----------------------------------------------------------------------
# header + KPIs
# ----------------------------------------------------------------------
st.title(f"{company.name}  ·  LBO")
st.caption(f"{company.ticker} · figures in millions {cur} · scenario: {scenario} · "
           f"{hold}-year hold · interest on opening balances")
for n_ in company.notes:
    st.caption(f"Data note: {n_}")
for w in res.warnings:
    st.warning(w)

k = st.columns(5)
k[0].metric("IRR", pct(res.irr), delta=f"{(res.irr - target_irr) * 100:+.1f} pts vs target")
k[1].metric("MOIC", f"{res.moic:.2f}x")
k[2].metric("Sponsor equity", m(res.sponsor_equity), help="Total uses minus new debt")
k[3].metric("Entry EV / EBITDA", f"{entry_mult:.1f}x")
k[4].metric("Exit equity", m(res.exit_equity))

tabs = st.tabs(["Overview", "Operating model & debt", "Sensitivities", "Scenarios", "Company", "Learn", "Export"])

# ---------------------------------------------------------------- Overview
with tabs[0]:
    c1, c2 = st.columns([1, 1.15])
    with c1:
        st.subheader("Sources & uses")
        su = res.sources_uses.copy()
        su["Amount"] = su["Amount"].map(m)
        su["% of total"] = su["% of total"].map(pct)
        st.dataframe(su, hide_index=True)
        st.markdown(
            f"**Entry leverage:** {a.total_leverage:.1f}x EBITDA · "
            f"**Equity cheque:** {res.sponsor_equity / (res.sponsor_equity + a.total_debt):.0%} of capital"
        )
    with c2:
        st.subheader("Where the return comes from")
        b = res.bridge
        fig = go.Figure(go.Waterfall(
            x=["Sponsor equity"] + list(b["Driver"]) + ["Exit equity"],
            measure=["absolute"] + ["relative"] * len(b) + ["total"],
            y=[res.sponsor_equity] + list(b["Value created"]) + [0],
            text=[m(res.sponsor_equity)] + [f"{v:+,.0f}" for v in b["Value created"]] + [m(res.exit_equity)],
            textposition="outside",
            increasing=dict(marker=dict(color=BLUE)), decreasing=dict(marker=dict(color=ORANGE)),
            totals=dict(marker=dict(color=MUTED)), connector=dict(line=dict(color=GRID)),
        ))
        st.plotly_chart(style(fig, 380))
        top = b.loc[b["Value created"].idxmax()]
        st.caption(f"Biggest driver: **{top['Driver']}** ({pct(top['% of total'])} of value created).")

    c3, c4 = st.columns(2)
    with c3:
        st.metric(f"Exit multiple needed for {target_irr:.0%} IRR", f"{breakeven_exit_multiple(a, target_irr):.1f}x",
                  help="Holding everything else fixed.")
    with c4:
        mx = max_entry_multiple_for_irr(a, target_irr)
        st.metric(f"Max entry multiple for {target_irr:.0%} IRR",
                  "not reachable" if np.isnan(mx) else f"{mx:.1f}x",
                  help="The most you could pay (EV/EBITDA) and still clear your target, same financing and exit.")

# ---------------------------------------------------------------- Operating model
with tabs[1]:
    show_all = st.toggle("Show all 10 projected years", value=False)
    last = 10 if show_all else hold
    s = res.schedule.loc[:, 0:last]
    money_rows = [r for r in s.index if r not in ("Growth %", "EBITDA margin %", "Net debt / EBITDA",
                                                   "Total debt / EBITDA", "EBITDA / interest")]
    disp = pd.DataFrame(index=s.index, columns=[f"Year {c}" for c in s.columns], dtype=object)
    for r in s.index:
        for c in s.columns:
            v = s.loc[r, c]
            if pd.isna(v):
                txt = ""
            elif r in ("Growth %", "EBITDA margin %"):
                txt = pct(v)
            elif r.endswith("/ EBITDA") or r == "EBITDA / interest":
                txt = f"{v:.1f}x"
            else:
                txt = m(v)
            disp.loc[r, f"Year {c}"] = txt
    st.dataframe(disp, height=36 * len(disp) + 40)

    c1, c2 = st.columns(2)
    yrs = list(range(0, last + 1))
    with c1:
        fig = go.Figure()
        fig.add_bar(x=yrs, y=s.loc["Senior debt (end)", yrs], name="Senior", marker_color=BLUE)
        fig.add_bar(x=yrs, y=s.loc["Sub debt (end)", yrs], name="Subordinated", marker_color=ORANGE)
        fig.add_scatter(x=yrs, y=s.loc["Cash (end)", yrs], name="Cash", mode="lines+markers",
                        line=dict(color=AQUA, width=2), marker=dict(size=8))
        fig.update_layout(barmode="stack", title="Debt paydown", bargap=0.4)
        fig.update_traces(marker_line_color="white", marker_line_width=2, selector=dict(type="bar"))
        st.plotly_chart(style(fig))
    with c2:
        fig = go.Figure()
        fig.add_scatter(x=yrs, y=s.loc["Net debt / EBITDA", yrs], name="Net debt / EBITDA",
                        mode="lines+markers", line=dict(color=BLUE, width=2), marker=dict(size=8))
        fig.update_layout(title="Leverage over time (x EBITDA)")
        st.plotly_chart(style(fig))
        cov = s.loc["EBITDA / interest", 1]
        st.caption(f"Year-1 interest cover is **{cov:.1f}x**. Lenders usually want at least ~2x.")

# ---------------------------------------------------------------- Sensitivities
def heat(grid: pd.DataFrame, xlab: str, ylab: str, title: str, metric="irr", xf="{:.1f}x", yf="{:.1f}x"):
    z = grid.values.astype(float)
    txt = [[("" if np.isnan(v) else (f"{v:.1%}" if metric == "irr" else f"{v:.2f}x")) for v in row] for row in z]
    fig = go.Figure(go.Heatmap(
        z=z, x=[xf.format(x) for x in grid.columns], y=[yf.format(y) for y in grid.index],
        text=txt, texttemplate="%{text}", colorscale=BLUE_RAMP, showscale=False,
        xgap=2, ygap=2, hovertemplate=f"{xlab}: %{{x}}<br>{ylab}: %{{y}}<br>%{{text}}<extra></extra>"))
    fig.update_layout(title=title, xaxis_title=xlab, yaxis_title=ylab)
    fig.update_yaxes(autorange="reversed")
    return style(fig, 380)


with tabs[2]:
    st.caption("Each cell re-runs the full model. The middle cell is your current setting.")
    xs = [round(exit_mult + d, 1) for d in (-2, -1, 0, 1, 2)]
    ys = [round(max(0.0, lev + d), 2) for d in (-2, -1, 0, 1, 2)]
    hs = sorted({int(np.clip(hold + d, 1, 10)) for d in (-2, -1, 0, 1, 2)})
    g_lev = sensitivity(a, "exit_multiple", xs, "total_leverage", ys, "irr")
    g_hold = sensitivity(a, "exit_multiple", xs, "hold_years", hs, "irr")
    ents = [round(entry_mult + d, 1) for d in (-2, -1, 0, 1, 2)]
    ents_ev = {e: e * company.ebitda for e in ents}
    g_ent = sensitivity(a, "exit_multiple", xs, "entry_ev", list(ents_ev.values()), "irr")
    g_ent.index = ents
    c1, c2 = st.columns(2)
    c1.plotly_chart(heat(g_lev, "Exit multiple", "Leverage", "IRR: leverage × exit multiple"))
    c2.plotly_chart(heat(g_hold, "Exit multiple", "Hold (years)", "IRR: hold period × exit multiple", yf="{:.0f}"))
    c3, c4 = st.columns(2)
    c3.plotly_chart(heat(g_ent, "Exit multiple", "Entry multiple", "IRR: entry price × exit multiple"))
    g_m = sensitivity(a, "exit_multiple", xs, "total_leverage", ys, "moic")
    c4.plotly_chart(heat(g_m, "Exit multiple", "Leverage", "MOIC: leverage × exit multiple", metric="moic"))

# ---------------------------------------------------------------- Scenarios
with tabs[3]:
    rows = {}
    for name_ in SCENARIOS:
        try:
            r_ = run_lbo(apply_scenario(base, name_))
            rows[name_] = {"IRR": pct(r_.irr), "MOIC": f"{r_.moic:.2f}x",
                           "Exit EBITDA": m(r_.exit_ebitda), "Exit equity": m(r_.exit_equity),
                           "Exit net debt / EBITDA": f"{r_.exit_net_debt / r_.exit_ebitda:.1f}x"}
        except ValueError:
            rows[name_] = {"IRR": "n/a"}
    st.dataframe(pd.DataFrame(rows).T)
    st.caption("Same deal and financing, only the operating path changes.")
    irrs = [run_lbo(apply_scenario(base, n_)).irr for n_ in SCENARIOS]
    fig = go.Figure(go.Bar(x=list(SCENARIOS), y=irrs, marker_color=[MUTED, BLUE, ORANGE],
                           text=[pct(v) for v in irrs], textposition="outside"))
    fig.update_layout(title="IRR by scenario", bargap=0.5)
    st.plotly_chart(style(fig, 340))

# ---------------------------------------------------------------- Company
with tabs[4]:
    st.subheader("Last fiscal year, as used for entry")
    d = st.columns(4)
    d[0].metric("Revenue", m(company.revenue))
    d[1].metric("EBITDA", m(company.ebitda), help=f"Margin {pct(company.margin)}")
    d[2].metric("Net debt", m(company.debt - company.cash))
    d[3].metric("Market EV", m(company.market_ev) if has_mc else "private")
    if not company.history.empty:
        h = company.history
        fig = go.Figure()
        fig.add_bar(x=h.index.astype(str), y=h["Revenue"], name="Revenue", marker_color=BLUE)
        fig.add_bar(x=h.index.astype(str), y=h["EBITDA"], name="EBITDA", marker_color=ORANGE)
        fig.update_layout(barmode="group", title="History", bargap=0.35)
        fig.update_traces(marker_line_color="white", marker_line_width=2)
        st.plotly_chart(style(fig, 340))
        hd = h.copy()
        for col in hd.columns:
            hd[col] = hd[col].map(lambda v, col=col: pct(v) if col in ("EBITDA margin", "Growth", "Capex % rev") else m(v) if pd.notna(v) else "")
        st.dataframe(hd)
    st.caption("Ratios used as defaults: "
               f"D&A {pct(company.da_pct)}, capex {pct(company.capex_pct)}, "
               f"NWC {pct(company.nwc_pct)} of Δrevenue, tax {pct(company.tax_rate)}. Edit them in the sidebar.")

# ---------------------------------------------------------------- Learn
with tabs[5]:
    st.markdown("Think of an LBO as **buying a rental flat with a big mortgage**.")
    with st.expander("Why does leverage boost returns?", expanded=True):
        st.write("You put down a small deposit (sponsor equity) and the bank funds the rest. The flat's rent "
                 "(free cash flow) pays the mortgage down, and when you sell, you keep everything above the "
                 "remaining loan. A small deposit means any gain in the flat's value is a big % of *your* money.")
    with st.expander("What is the cash sweep?"):
        st.write("Spare cash above your minimum balance goes straight to repaying the senior loan, like "
                 "making extra mortgage payments. It saves interest and raises equity value at exit.")
    with st.expander("Where does IRR come from? (the bridge)"):
        st.write("Only three engines: **EBITDA growth** (the business earns more), **multiple expansion** "
                 "(the next buyer pays more per £ of EBITDA) and **deleveraging** (debt shrinks). Good PE "
                 "deals lean on the first and third. Relying on multiple expansion is hoping, not underwriting.")
    with st.expander("MOIC vs IRR"):
        st.write("MOIC is how many times you multiply your money. IRR is how fast. 2.5x in 3 years is a much "
                 "better IRR than 2.5x in 7 years, which is why the hold-period slider moves IRR but barely moves MOIC.")
    with st.expander("What this model simplifies"):
        st.write("Interest is charged on opening balances (no circularity, matches the Excel export). "
                 "One senior tranche and one bullet sub tranche, no revolver, no management rollover or "
                 "options, no dividends, fees are expensed at close, and exit proceeds are not taxed at the "
                 "fund level. Good enough to learn and to screen deals, not a substitute for a full "
                 "banker model on a live deal.")

# ---------------------------------------------------------------- Export
with tabs[6]:
    st.write("Download a workbook with **live formulas**: change any blue input in Excel and the debt schedule, "
             "returns, bridge and exit-multiple × hold-period grid recalculate. The leverage grids are pasted as "
             "static values, because they need a full re-run of the debt schedule.")
    static = {
        "IRR: leverage x exit multiple": (g_lev, "0.0%", "exit multiple", "total leverage"),
        "MOIC: leverage x exit multiple": (g_m, '0.00"x"', "exit multiple", "total leverage"),
        "IRR: entry multiple x exit multiple": (g_ent, "0.0%", "exit multiple", "entry multiple"),
    }
    data = export_excel(a, company.name, cur, static)
    safe = "".join(ch for ch in company.ticker if ch.isalnum() or ch in "._-") or "model"
    st.download_button("Download Excel model", data, file_name=f"LBO_{safe}.xlsx",
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                       type="primary")
