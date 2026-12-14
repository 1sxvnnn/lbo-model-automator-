
   import io
import re
import inspect

import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

# -----------------------------------------------------------------------------
# 1. PAGE CONFIG & GROWW-STYLE DESIGN SYSTEM
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="LeverageLabs · LBO Terminal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Market palette (green = up / good, red = down / bad)
GREEN = "#00B386"
GREEN_D = "#00916C"
GREEN_L = "#E5F8F3"
RED = "#EB5B3C"
RED_L = "#FDECE8"
BLUE = "#5367FF"
BLUE_L = "#EEF0FF"
AMBER = "#F5A524"
INK = "#1B1D2A"
MUTED = "#7C7E8C"
LINE = "#E8E8EE"
BG = "#F8F9FB"

CUSTOM_CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root{
  --g:#00B386; --gd:#00916C; --gl:#E5F8F3; --r:#EB5B3C; --rl:#FDECE8;
  --b:#5367FF; --bl:#EEF0FF; --ink:#1B1D2A; --mut:#7C7E8C; --line:#E8E8EE; --bg:#F8F9FB;
}
html, body, .stApp { background:#FFFFFF; color:var(--ink); }
h1,h2,h3,h4,h5,p,label,li,button,input,textarea,
[data-testid="stMarkdownContainer"], [data-testid="stCaptionContainer"],
[data-testid="stMetricValue"], [data-testid="stMetricLabel"], [data-testid="stMetricDelta"],
button[data-baseweb="tab"], .hero, .stat, .scard, .marquee, .brandbar, .verdict, .desk-note {
  font-family:'Inter', -apple-system, 'Segoe UI', sans-serif !important;
}
.block-container{ padding-top:3.6rem; padding-bottom:3rem; max-width:1440px; }
#MainMenu, footer { visibility:hidden; }
header[data-testid="stHeader"]{ background:rgba(255,255,255,.88); backdrop-filter:blur(8px); border-bottom:1px solid var(--line); }
h1,h2,h3{ color:var(--ink); letter-spacing:-0.01em; font-weight:700; }
h1{ font-size:1.7rem !important; }
h3{ font-size:1.12rem !important; }

/* Sidebar */
section[data-testid="stSidebar"]{ background:var(--bg) !important; border-right:1px solid var(--line); }
section[data-testid="stSidebar"] [data-testid="stExpander"]{ background:#fff; }

/* Brand bar */
.brandbar{ display:flex; align-items:center; justify-content:space-between; margin-bottom:12px; }
.brand{ display:flex; align-items:center; gap:10px; }
.logo{ width:36px; height:36px; border-radius:10px; background:linear-gradient(135deg,#00B386,#00D09C);
  color:#fff; font-weight:800; display:flex; align-items:center; justify-content:center; font-size:1.1rem; }
.brand-t{ font-weight:800; font-size:1.2rem; color:var(--ink); line-height:1.1; }
.brand-s{ font-size:.74rem; color:var(--mut); }
.live-pill{ display:inline-flex; align-items:center; gap:6px; background:var(--gl); color:var(--gd);
  border-radius:999px; padding:4px 12px; font-size:.76rem; font-weight:600; }
.live-dot{ width:8px; height:8px; border-radius:50%; background:var(--g); animation:pulse 1.6s infinite; }
@keyframes pulse{ 0%{box-shadow:0 0 0 0 rgba(0,179,134,.55);} 70%{box-shadow:0 0 0 8px rgba(0,179,134,0);} 100%{box-shadow:0 0 0 0 rgba(0,179,134,0);} }

/* Scrolling index ticker */
.marquee{ overflow:hidden; border:1px solid var(--line); border-radius:12px; background:#fff; padding:10px 0; margin-bottom:14px; }
.marquee-track{ display:inline-flex; white-space:nowrap; animation:scroll 38s linear infinite; }
.marquee:hover .marquee-track{ animation-play-state:paused; }
@keyframes scroll{ from{transform:translateX(0);} to{transform:translateX(-50%);} }
.tk{ padding:0 26px; font-size:.84rem; color:var(--ink); border-right:1px solid var(--line); }
.tk b{ color:var(--mut); font-weight:600; margin-right:6px; }
.up{ color:var(--g); font-weight:700; } .down{ color:var(--r); font-weight:700; }

/* Hero */
.hero{ display:flex; justify-content:space-between; align-items:center; flex-wrap:wrap; gap:14px;
  padding:6px 2px 14px 2px; }
.hero-l{ display:flex; align-items:center; gap:14px; }
.avatar{ width:52px; height:52px; border-radius:14px; color:#fff; font-weight:800; font-size:1.15rem;
  display:flex; align-items:center; justify-content:center; }
.hero-name{ font-size:1.55rem; font-weight:800; color:var(--ink); line-height:1.15; }
.hero-sub{ color:var(--mut); font-size:.84rem; margin-top:2px; }
.hero-r{ text-align:right; }
.hero-px{ font-size:1.9rem; font-weight:800; color:var(--ink); line-height:1.1; }
.pill{ display:inline-block; padding:3px 10px; border-radius:8px; font-size:.82rem; font-weight:700; }
.pill.up{ background:var(--gl); color:var(--gd); } .pill.down{ background:var(--rl); color:var(--r); }
.pill.flat{ background:#F0F1F5; color:var(--mut); }

/* Stat strip */
.stats{ display:grid; grid-template-columns:repeat(auto-fit,minmax(165px,1fr)); gap:12px; margin-bottom:14px; }
.stat{ border:1px solid var(--line); border-radius:14px; padding:12px 14px; background:#fff; transition:all .15s ease; }
.stat:hover{ box-shadow:0 6px 20px rgba(27,29,42,.07); transform:translateY(-2px); }
.stat .l{ font-size:.70rem; color:var(--mut); text-transform:uppercase; letter-spacing:.05em; font-weight:600; }
.stat .v{ font-size:1.08rem; font-weight:700; color:var(--ink); margin-top:2px; }
.rng{ position:relative; height:5px; background:linear-gradient(90deg,#FDECE8,#E5F8F3); border-radius:4px; margin-top:9px; }
.rng i{ position:absolute; top:-4px; width:3px; height:13px; background:var(--ink); border-radius:2px; }

/* Badges */
.badge{ display:inline-block; padding:4px 11px; border-radius:999px; background:var(--bl); color:var(--b);
  font-size:.72rem; font-weight:700; letter-spacing:.03em; margin:0 6px 8px 0; }
.badge.g{ background:var(--gl); color:var(--gd); }

/* Metric cards */
div[data-testid="stMetric"]{ background:#fff; border:1px solid var(--line); border-radius:14px; padding:14px 16px;
  transition:all .15s ease; }
div[data-testid="stMetric"]:hover{ box-shadow:0 8px 24px rgba(27,29,42,.08); transform:translateY(-2px); border-color:#D5D8E2; }
div[data-testid="stMetricLabel"]{ color:var(--mut) !important; font-size:.74rem !important; font-weight:600 !important;
  text-transform:uppercase; letter-spacing:.05em; }
div[data-testid="stMetricValue"]{ color:var(--ink) !important; font-size:1.55rem !important; font-weight:800 !important; }

div[data-testid="stMetricValue"] *, div[data-testid="stMetricDelta"] *, div[data-testid="stMetricLabel"] *{
  white-space:normal !important; overflow:visible !important; text-overflow:clip !important; }
div[data-testid="stMetricValue"]{ font-size:1.4rem !important; }
section[data-testid="stSidebar"] .stButton > button{ padding:0.25rem 0.4rem !important; min-height:2.3rem; }
section[data-testid="stSidebar"] .stButton > button p{ white-space:nowrap; font-size:.85rem; }
/* Tabs */
div[data-baseweb="tab-list"]{ gap:6px; border-bottom:1px solid var(--line); }
button[data-baseweb="tab"]{ background:transparent !important; color:var(--mut) !important; font-weight:600 !important;
  font-size:.92rem !important; padding:10px 14px !important; }
button[data-baseweb="tab"][aria-selected="true"]{ color:var(--g) !important; }
div[data-baseweb="tab-highlight"]{ background-color:var(--g) !important; height:3px !important; border-radius:3px; }

/* Buttons */
.stButton > button, .stDownloadButton > button{ background:#fff !important; color:var(--gd) !important;
  border:1px solid var(--g) !important; border-radius:10px !important; font-weight:600 !important; transition:all .15s ease; }
.stButton > button:hover, .stDownloadButton > button:hover{ background:var(--g) !important; color:#fff !important;
  box-shadow:0 6px 16px rgba(0,179,134,.28); transform:translateY(-1px); }
.stButton > button[kind="primary"]{ background:var(--g) !important; color:#fff !important; }
.stButton > button[kind="primary"]:hover{ background:var(--gd) !important; }

/* Inputs */
div[data-baseweb="input"] > div, div[data-baseweb="select"] > div{ background:#fff !important; border-color:var(--line) !important;
  border-radius:10px !important; }
div[data-baseweb="input"] > div:focus-within, div[data-baseweb="select"] > div:focus-within{ border-color:var(--g) !important; }
div[data-testid="stSlider"] [role="slider"]{ background:var(--g) !important; }

/* Expanders / frames */
details{ background:#fff !important; border:1px solid var(--line) !important; border-radius:14px !important; }
summary{ font-weight:600 !important; color:var(--ink) !important; }
div[data-testid="stDataFrame"]{ border:1px solid var(--line); border-radius:12px; overflow:hidden; }
div[data-testid="stPlotlyChart"]{ border:1px solid var(--line); border-radius:14px; padding:6px; background:#fff; }

/* Stock cards */
.scard{ border:1px solid var(--line); border-radius:14px; padding:14px; background:#fff; margin-bottom:6px; transition:all .15s ease; }
.scard:hover{ box-shadow:0 8px 24px rgba(27,29,42,.09); transform:translateY(-2px); }
.scard.active{ border:1.5px solid var(--g); background:linear-gradient(180deg,#fff,#F4FCF9); }
.scard .top{ display:flex; align-items:center; gap:10px; }
.scard .av{ width:38px; height:38px; border-radius:10px; color:#fff; font-weight:800; font-size:.85rem;
  display:flex; align-items:center; justify-content:center; flex-shrink:0; }
.scard .nm{ font-weight:700; font-size:.92rem; color:var(--ink); line-height:1.15; }
.scard .sc{ font-size:.72rem; color:var(--mut); }
.scard .px{ display:flex; justify-content:space-between; align-items:flex-end; margin-top:12px; }
.scard .p{ font-weight:800; font-size:1.05rem; color:var(--ink); }

/* Verdict & notes */
.verdict{ border-radius:14px; padding:16px 18px; margin-bottom:10px; }
.verdict.ok{ background:var(--gl); border:1px solid #BDEBDD; } .verdict.bad{ background:var(--rl); border:1px solid #F7C7BC; }
.verdict .h{ font-weight:800; font-size:1.02rem; } .verdict.ok .h{ color:var(--gd); } .verdict.bad .h{ color:var(--r); }
.verdict .s{ font-size:.85rem; color:#4B4E5E; margin-top:4px; }
.desk-note{ background:var(--bg); border-left:3px solid var(--g); border-radius:0 12px 12px 0;
  padding:12px 16px; margin-top:10px; font-size:.86rem; color:#44475B; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


def html(s: str):
    """Render an HTML snippet (whitespace collapsed so Markdown never treats it as code)."""
    st.markdown(" ".join(s.split()), unsafe_allow_html=True)


# Streamlit renamed use_container_width -> width="stretch" in newer releases.
_STRETCH = (
    {"width": "stretch"}
    if "width" in inspect.signature(st.plotly_chart).parameters
    and "width" in inspect.signature(st.button).parameters
    and "width" in inspect.signature(st.dataframe).parameters
    else {"use_container_width": True}
)

AVATAR_COLORS = ["#5367FF", "#00B386", "#F5A524", "#EB5B3C", "#8B5CF6", "#0EA5E9", "#EC4899", "#14B8A6"]


def initials(name: str) -> str:
    parts = re.findall(r"[A-Za-z0-9]+", name or "")
    if not parts:
        return "?"
    return (parts[0][0] + (parts[1][0] if len(parts) > 1 else parts[0][1:2])).upper()


def avatar_bg(key: str) -> str:
    return AVATAR_COLORS[sum(ord(c) for c in key) % len(AVATAR_COLORS)]


def pill(val: float, fmt: str = "{:.2f}%") -> str:
    if val is None or (isinstance(val, float) and np.isnan(val)) or val == 0:
        return '<span class="pill flat">— 0.00%</span>'
    cls = "up" if val > 0 else "down"
    arrow = "▲" if val > 0 else "▼"
    return f'<span class="pill {cls}">{arrow} {fmt.format(abs(val))}</span>'


def style_fig(fig, height=None, legend_top=True):
    """Apply the shared light 'trading terminal' look to any Plotly figure."""
    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color="#44475B", size=12),
        margin=dict(l=14, r=14, t=34, b=14),
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor=LINE, font=dict(color=INK, size=12)),
        hovermode="x unified" if legend_top else "closest",
    )
    if height:
        fig.update_layout(height=height)
    if legend_top:
        fig.update_layout(legend=dict(orientation="h", y=1.14, x=0, bgcolor="rgba(0,0,0,0)"))
    fig.update_xaxes(gridcolor="#F0F1F5", linecolor=LINE, zeroline=False)
    fig.update_yaxes(gridcolor="#F0F1F5", linecolor=LINE, zerolinecolor=LINE)
    return fig


# -----------------------------------------------------------------------------
# 2. GLOBAL MARKET DIRECTORY, MACRO REGIMES & CURATED PE TARGET LISTS
# -----------------------------------------------------------------------------
GLOBAL_MARKETS = {
    "United States": {
        "iso3": "USA",
        "continent": "North America",
        "exchange": "NYSE / NASDAQ",
        "index_name": "S&P 500",
        "index_ticker": "^GSPC",
        "currency": "USD",
        "curr_sym": "$",
        "senior_rate": 6.50,
        "sub_rate": 10.50,
        "tax_rate": 24.0,
        "typical_lev": 5.0,
        "desk_note": "Deepest leveraged loan & high-yield bond market globally. Sponsors routinely structure 5.0x–6.0x EBITDA leverage with covenant-lite Term Loan B tranches and aggressive FCF cash sweeps.",
        "companies": [
            {"ticker": "DELL", "name": "Dell Technologies", "sector": "Enterprise Hardware"},
            {"ticker": "CRM", "name": "Salesforce", "sector": "Enterprise SaaS"},
            {"ticker": "HLT", "name": "Hilton Worldwide", "sector": "Hospitality"},
            {"ticker": "TGT", "name": "Target Corporation", "sector": "Omnichannel Retail"},
            {"ticker": "UBER", "name": "Uber Technologies", "sector": "Mobility & Delivery"},
            {"ticker": "AAPL", "name": "Apple Inc.", "sector": "Consumer Tech"},
            {"ticker": "MSFT", "name": "Microsoft Corp.", "sector": "Cloud & Software"},
            {"ticker": "NVDA", "name": "NVIDIA Corp.", "sector": "Semiconductors"},
            {"ticker": "COST", "name": "Costco Wholesale", "sector": "Membership Retail"},
            {"ticker": "HD", "name": "Home Depot", "sector": "Specialty Retail"},
            {"ticker": "MCD", "name": "McDonald's Corp.", "sector": "Franchised QSR"},
            {"ticker": "ORCL", "name": "Oracle Corp.", "sector": "Database & Cloud"},
            {"ticker": "ABNB", "name": "Airbnb Inc.", "sector": "Travel Marketplace"},
        ],
    },
    "India": {
        "iso3": "IND",
        "continent": "Asia-Pacific",
        "exchange": "NSE / BSE",
        "index_name": "Nifty 50",
        "index_ticker": "^NSEI",
        "currency": "INR",
        "curr_sym": "₹",
        "senior_rate": 9.50,
        "sub_rate": 13.50,
        "tax_rate": 25.2,
        "typical_lev": 3.0,
        "desk_note": "RBI restrictions on domestic bank funding for share acquisitions mean Indian buyouts use lower initial leverage (2.5x–3.5x) via NBFCs/private credit, driving IRR through 12–18% organic EBITDA growth and multiple expansion.",
        "companies": [
            {"ticker": "RELIANCE.NS", "name": "Reliance Industries", "sector": "Conglomerate & Telecom"},
            {"ticker": "TCS.NS", "name": "Tata Consultancy Services", "sector": "IT Services"},
            {"ticker": "INFY.NS", "name": "Infosys Ltd.", "sector": "IT Services"},
            {"ticker": "TATAMOTORS.NS", "name": "Tata Motors", "sector": "Automotive & EV"},
            {"ticker": "BHARTIARTL.NS", "name": "Bharti Airtel", "sector": "Telecom"},
            {"ticker": "ITC.NS", "name": "ITC Limited", "sector": "FMCG & Consumer"},
            {"ticker": "LT.NS", "name": "Larsen & Toubro", "sector": "Engineering & Infra"},
            {"ticker": "SUNPHARMA.NS", "name": "Sun Pharmaceutical", "sector": "Healthcare & Pharma"},
            {"ticker": "TITAN.NS", "name": "Titan Company", "sector": "Consumer Discretionary"},
            {"ticker": "TRENT.NS", "name": "Trent Limited", "sector": "Apparel Retail"},
            {"ticker": "M&M.NS", "name": "Mahindra & Mahindra", "sector": "Auto & Farm"},
            {"ticker": "ZOMATO.NS", "name": "Zomato / Eternal", "sector": "Consumer Tech"},
        ],
    },
    "Japan": {
        "iso3": "JPN",
        "continent": "Asia-Pacific",
        "exchange": "Tokyo Stock Exchange",
        "index_name": "Nikkei 225",
        "index_ticker": "^N225",
        "currency": "JPY",
        "curr_sym": "¥",
        "senior_rate": 2.25,
        "sub_rate": 5.50,
        "tax_rate": 30.6,
        "typical_lev": 5.5,
        "desk_note": "Premier global buyout market for corporate carve-outs and TSE governance take-privates. Ultra-low JPY senior debt (~2.0%–2.5%) creates massive positive carry and rapid de-leveraging.",
        "companies": [
            {"ticker": "7203.T", "name": "Toyota Motor Corp.", "sector": "Automotive"},
            {"ticker": "6758.T", "name": "Sony Group Corp.", "sector": "Electronics & Media"},
            {"ticker": "6501.T", "name": "Hitachi Ltd.", "sector": "Industrial Tech"},
            {"ticker": "9983.T", "name": "Fast Retailing (Uniqlo)", "sector": "Apparel Retail"},
            {"ticker": "6861.T", "name": "Keyence Corp.", "sector": "Industrial Automation"},
            {"ticker": "4502.T", "name": "Takeda Pharmaceutical", "sector": "Pharmaceuticals"},
            {"ticker": "8035.T", "name": "Tokyo Electron", "sector": "Semicon Equipment"},
            {"ticker": "6098.T", "name": "Recruit Holdings", "sector": "HR Tech"},
            {"ticker": "7974.T", "name": "Nintendo Co.", "sector": "Interactive Entertainment"},
        ],
    },
    "United Kingdom": {
        "iso3": "GBR",
        "continent": "Europe",
        "exchange": "London Stock Exchange",
        "index_name": "FTSE 100",
        "index_ticker": "^FTSE",
        "currency": "GBP",
        "curr_sym": "£",
        "senior_rate": 6.75,
        "sub_rate": 10.75,
        "tax_rate": 25.0,
        "typical_lev": 4.75,
        "desk_note": "Discounted UK public valuations relative to US peers have sparked heavy sponsor take-private activity across FTSE 250/100 software, business services, and consumer names.",
        "companies": [
            {"ticker": "REL.L", "name": "RELX plc", "sector": "Data & Analytics"},
            {"ticker": "CPG.L", "name": "Compass Group", "sector": "Contract Foodservice"},
            {"ticker": "AZN.L", "name": "AstraZeneca", "sector": "Biopharma"},
            {"ticker": "ULVR.L", "name": "Unilever plc", "sector": "Consumer Staples"},
            {"ticker": "EXPN.L", "name": "Experian plc", "sector": "Credit & Data Services"},
            {"ticker": "DGE.L", "name": "Diageo plc", "sector": "Spirits & Beverages"},
            {"ticker": "NXT.L", "name": "Next plc", "sector": "Omnichannel Retail"},
            {"ticker": "SHEL.L", "name": "Shell plc", "sector": "Integrated Energy"},
            {"ticker": "BA.L", "name": "BAE Systems", "sector": "Aerospace & Defense"},
        ],
    },
    "Germany": {
        "iso3": "DEU",
        "continent": "Europe",
        "exchange": "XETRA Frankfurt",
        "index_name": "DAX",
        "index_ticker": "^GDAXI",
        "currency": "EUR",
        "curr_sym": "€",
        "senior_rate": 5.50,
        "sub_rate": 9.50,
        "tax_rate": 29.8,
        "typical_lev": 4.75,
        "desk_note": "European direct lending funds & Eurozone syndicated banks actively finance German industrial technology, B2B software, and Mittelstand succession buyouts at ~5.5% EURIBOR-linked rates.",
        "companies": [
            {"ticker": "SAP.DE", "name": "SAP SE", "sector": "Enterprise Software"},
            {"ticker": "SIE.DE", "name": "Siemens AG", "sector": "Industrial Automation"},
            {"ticker": "ADS.DE", "name": "Adidas AG", "sector": "Sportswear & Apparel"},
            {"ticker": "DTE.DE", "name": "Deutsche Telekom", "sector": "Telecom & Infra"},
            {"ticker": "MBG.DE", "name": "Mercedes-Benz Group", "sector": "Luxury Automotive"},
            {"ticker": "IFX.DE", "name": "Infineon Technologies", "sector": "Semiconductors"},
            {"ticker": "HEN3.DE", "name": "Henkel AG", "sector": "Consumer & Adhesives"},
            {"ticker": "MTX.DE", "name": "MTU Aero Engines", "sector": "Aerospace"},
        ],
    },
    "France": {
        "iso3": "FRA",
        "continent": "Europe",
        "exchange": "Euronext Paris",
        "index_name": "CAC 40",
        "index_ticker": "^FCHI",
        "currency": "EUR",
        "curr_sym": "€",
        "senior_rate": 5.50,
        "sub_rate": 9.25,
        "tax_rate": 25.8,
        "typical_lev": 4.75,
        "desk_note": "Strong cash-generative industrials, IT services, and luxury/consumer champions supported by deep Parisian private credit and Unitranche financing markets.",
        "companies": [
            {"ticker": "MC.PA", "name": "LVMH Moët Hennessy", "sector": "Luxury Goods"},
            {"ticker": "SU.PA", "name": "Schneider Electric", "sector": "Energy Management"},
            {"ticker": "OR.PA", "name": "L'Oréal SA", "sector": "Beauty & Personal Care"},
            {"ticker": "DSY.PA", "name": "Dassault Systèmes", "sector": "Industrial Software"},
            {"ticker": "CAP.PA", "name": "Capgemini SE", "sector": "IT Consulting"},
            {"ticker": "AIR.PA", "name": "Airbus SE", "sector": "Aerospace"},
            {"ticker": "EL.PA", "name": "EssilorLuxottica", "sector": "Eyewear & MedTech"},
        ],
    },
    "Canada": {
        "iso3": "CAN",
        "continent": "North America",
        "exchange": "Toronto Stock Exchange",
        "index_name": "S&P/TSX",
        "index_ticker": "^GSPTSE",
        "currency": "CAD",
        "curr_sym": "C$",
        "senior_rate": 6.00,
        "sub_rate": 9.75,
        "tax_rate": 26.5,
        "typical_lev": 4.75,
        "desk_note": "Home to marquee Canadian pension sponsors (CPPIB, OTPP, Brookfield) and disciplined roll-up platforms with cross-border USD/CAD debt execution.",
        "companies": [
            {"ticker": "CSU.TO", "name": "Constellation Software", "sector": "Vertical Market SaaS"},
            {"ticker": "SHOP.TO", "name": "Shopify Inc.", "sector": "E-Commerce Infra"},
            {"ticker": "ATD.TO", "name": "Alimentation Couche-Tard", "sector": "Convenience Retail"},
            {"ticker": "WCN.TO", "name": "Waste Connections", "sector": "Environmental Services"},
            {"ticker": "DOL.TO", "name": "Dollarama Inc.", "sector": "Value Retail"},
            {"ticker": "CNR.TO", "name": "Canadian National Railway", "sector": "Rail & Logistics"},
            {"ticker": "OTEX.TO", "name": "Open Text Corp.", "sector": "Enterprise Info Mgmt"},
        ],
    },
    "South Korea": {
        "iso3": "KOR",
        "continent": "Asia-Pacific",
        "exchange": "Korea Exchange (KRX)",
        "index_name": "KOSPI",
        "index_ticker": "^KS11",
        "currency": "KRW",
        "curr_sym": "₩",
        "senior_rate": 5.25,
        "sub_rate": 8.75,
        "tax_rate": 24.2,
        "typical_lev": 4.25,
        "desk_note": "Active North Asian buyout hub (MBK Partners, Hahn & Co.) focused on Chaebol non-core divestitures, semiconductor supply chain, and consumer platforms.",
        "companies": [
            {"ticker": "005930.KS", "name": "Samsung Electronics", "sector": "Semiconductors & Tech"},
            {"ticker": "000660.KS", "name": "SK Hynix", "sector": "Memory Semicon"},
            {"ticker": "005380.KS", "name": "Hyundai Motor", "sector": "Automotive"},
            {"ticker": "035420.KS", "name": "NAVER Corp.", "sector": "Internet & Cloud"},
            {"ticker": "035720.KS", "name": "Kakao Corp.", "sector": "Mobile Ecosystem"},
            {"ticker": "051910.KS", "name": "LG Chem", "sector": "Battery & Chemicals"},
        ],
    },
    "Hong Kong": {
        "iso3": "HKG",
        "continent": "Asia-Pacific",
        "exchange": "HKEX",
        "index_name": "Hang Seng",
        "index_ticker": "^HSI",
        "currency": "HKD",
        "curr_sym": "HK$",
        "senior_rate": 6.25,
        "sub_rate": 10.25,
        "tax_rate": 16.5,
        "typical_lev": 4.25,
        "desk_note": "Low 16.5% territorial corporate tax rate and USD-pegged HKD liquidity make HKEX a major center for pan-Asian take-privates and cross-border consortium buyouts.",
        "companies": [
            {"ticker": "0700.HK", "name": "Tencent Holdings", "sector": "Gaming & Social"},
            {"ticker": "9988.HK", "name": "Alibaba Group", "sector": "Cloud & E-Commerce"},
            {"ticker": "3690.HK", "name": "Meituan", "sector": "Local Commerce"},
            {"ticker": "1211.HK", "name": "BYD Company", "sector": "EV & Batteries"},
            {"ticker": "9618.HK", "name": "JD.com", "sector": "Supply Chain Retail"},
            {"ticker": "0027.HK", "name": "Galaxy Entertainment", "sector": "Hospitality & Gaming"},
        ],
    },
    "Australia": {
        "iso3": "AUS",
        "continent": "Asia-Pacific",
        "exchange": "ASX Sydney",
        "index_name": "ASX 200",
        "index_ticker": "^AXJO",
        "currency": "AUD",
        "curr_sym": "A$",
        "senior_rate": 6.75,
        "sub_rate": 10.50,
        "tax_rate": 30.0,
        "typical_lev": 4.5,
        "desk_note": "Highly transparent public-to-private market via Schemes of Arrangement, favored for healthcare, SaaS, infrastructure, and consumer staples.",
        "companies": [
            {"ticker": "WES.AX", "name": "Wesfarmers Ltd.", "sector": "Retail & Industrials"},
            {"ticker": "WOW.AX", "name": "Woolworths Group", "sector": "Supermarkets"},
            {"ticker": "CSL.AX", "name": "CSL Limited", "sector": "Biotech & Plasma"},
            {"ticker": "WTC.AX", "name": "WiseTech Global", "sector": "Logistics Software"},
            {"ticker": "ALL.AX", "name": "Aristocrat Leisure", "sector": "Gaming Tech"},
            {"ticker": "TLS.AX", "name": "Telstra Group", "sector": "Telecom"},
            {"ticker": "BHP.AX", "name": "BHP Group", "sector": "Global Resources"},
        ],
    },
    "Brazil": {
        "iso3": "BRA",
        "continent": "South America",
        "exchange": "B3 São Paulo",
        "index_name": "Ibovespa",
        "index_ticker": "^BVSP",
        "currency": "BRL",
        "curr_sym": "R$",
        "senior_rate": 13.50,
        "sub_rate": 17.00,
        "tax_rate": 34.0,
        "typical_lev": 2.5,
        "desk_note": "High Selic base rates make debt expensive; Latin American PE funds focus on low-leverage operational turnarounds, consolidation roll-ups, and strong local cash conversion.",
        "companies": [
            {"ticker": "WEGE3.SA", "name": "WEG S.A.", "sector": "Industrial Equipment"},
            {"ticker": "RENT3.SA", "name": "Localiza Rent a Car", "sector": "Mobility & Fleet"},
            {"ticker": "RADL3.SA", "name": "Raia Drogasil", "sector": "Healthcare Retail"},
            {"ticker": "ABEV3.SA", "name": "Ambev S.A.", "sector": "Beverages"},
            {"ticker": "VALE3.SA", "name": "Vale S.A.", "sector": "Mining & Metals"},
            {"ticker": "PETR4.SA", "name": "Petrobras", "sector": "Energy"},
        ],
    },
}

ISO_TO_COUNTRY = {v["iso3"]: k for k, v in GLOBAL_MARKETS.items()}
CONTINENTS = ["All Continents", "North America", "Europe", "Asia-Pacific", "South America"]

# -----------------------------------------------------------------------------
# 3. SESSION STATE INITIALIZATION
# -----------------------------------------------------------------------------
if "selected_continent" not in st.session_state:
    st.session_state.selected_continent = "All Continents"
if "selected_country" not in st.session_state:
    st.session_state.selected_country = "United States"
if "selected_ticker" not in st.session_state:
    st.session_state.selected_ticker = "DELL"

# -----------------------------------------------------------------------------
# 4. LIVE MARKET DATA HELPERS (CACHED)
# -----------------------------------------------------------------------------
def pick_row(df: pd.DataFrame, candidates: list[str]) -> float:
    if df is None or df.empty:
        return 0.0
    idx_map = {str(idx).strip().lower(): idx for idx in df.index}
    for cand in candidates:
        key = cand.strip().lower()
        if key in idx_map:
            series = df.loc[idx_map[key]].dropna()
            if not series.empty:
                try:
                    val = float(series.iloc[0])
                    if not np.isnan(val) and val != 0.0:
                        return val
                except Exception:
                    continue
    return 0.0

@st.cache_data(ttl=900, show_spinner=False)
def load_macro_indices():
    indices = [
        ("S&P 500", "^GSPC"),
        ("Nifty 50", "^NSEI"),
        ("FTSE 100", "^FTSE"),
        ("DAX", "^GDAXI"),
        ("Nikkei 225", "^N225"),
        ("Hang Seng", "^HSI"),
    ]
    tickers = [t for _, t in indices]
    out = []
    try:
        df = yf.download(tickers, period="5d", progress=False, group_by="ticker", threads=True)
        for label, sym in indices:
            try:
                sub = df[sym]["Close"].dropna()
                if len(sub) >= 2:
                    last_p = float(sub.iloc[-1])
                    prev_p = float(sub.iloc[-2])
                    chg = ((last_p - prev_p) / prev_p) * 100.0
                    out.append({"name": label, "price": last_p, "chg": chg, "ok": True})
                elif len(sub) == 1:
                    out.append({"name": label, "price": float(sub.iloc[-1]), "chg": 0.0, "ok": True})
            except Exception:
                continue
    except Exception:
        pass
    return out

@st.cache_data(ttl=900, show_spinner=False)
def load_country_board(country_name: str):
    """Fetches live price & 1D/5D performance for all curated companies in the selected country."""
    meta = GLOBAL_MARKETS[country_name]
    comp_list = meta["companies"]
    tickers = [c["ticker"] for c in comp_list]
    is_gbp = meta["currency"] == "GBP"
    board = []
    try:
        df = yf.download(tickers, period="5d", progress=False, group_by="ticker", threads=True)
        for c in comp_list:
            tk = c["ticker"]
            price = 0.0
            chg_1d = 0.0
            chg_5d = 0.0
            try:
                closes = df[tk]["Close"].dropna() if len(tickers) > 1 else df["Close"].dropna()
                if len(closes) >= 1:
                    price = float(closes.iloc[-1])
                    if is_gbp and price > 100:  # Convert London pence (GBp) to GBP
                        price /= 100.0
                if len(closes) >= 2:
                    prev = float(closes.iloc[-2])
                    if is_gbp and prev > 100:
                        prev /= 100.0
                    chg_1d = ((price - prev) / prev) * 100.0 if prev > 0 else 0.0
                if len(closes) >= 2:
                    first = float(closes.iloc[0])
                    if is_gbp and first > 100:
                        first /= 100.0
                    chg_5d = ((price - first) / first) * 100.0 if first > 0 else 0.0
            except Exception:
                pass
            board.append({
                "Ticker": tk,
                "Company": c["name"],
                "Sector": c["sector"],
                "Live Price": price,
                "1D %": chg_1d,
                "5D %": chg_5d,
            })
    except Exception:
        for c in comp_list:
            board.append({
                "Ticker": c["ticker"],
                "Company": c["name"],
                "Sector": c["sector"],
                "Live Price": 0.0,
                "1D %": 0.0,
                "5D %": 0.0,
            })
    return pd.DataFrame(board)

@st.cache_data(ttl=900, show_spinner=False)
def load_live_company(ticker: str, country_name: str):
    """3-layer resilient fetcher for full LBO fundamentals + live price."""
    sym = ticker.strip().upper()
    meta = GLOBAL_MARKETS[country_name]
    curr_sym = meta["curr_sym"]
    currency = meta["currency"]
    tk = yf.Ticker(sym)

    price = 0.0
    prev_close = 0.0
    mkt_cap = 0.0
    high_52 = 0.0
    low_52 = 0.0

    try:
        fi = tk.fast_info
        price = float(fi.get("lastPrice") or 0.0)
        prev_close = float(fi.get("previousClose") or price)
        mkt_cap = float(fi.get("marketCap") or 0.0)
        high_52 = float(fi.get("yearHigh") or 0.0)
        low_52 = float(fi.get("yearLow") or 0.0)
    except Exception:
        pass

    hist = pd.DataFrame()
    try:
        hist = tk.history(period="1y")
        if not hist.empty:
            if price == 0.0:
                price = float(hist["Close"].iloc[-1])
            if prev_close == 0.0 and len(hist) > 1:
                prev_close = float(hist["Close"].iloc[-2])
            if high_52 == 0.0:
                high_52 = float(hist["High"].max())
            if low_52 == 0.0:
                low_52 = float(hist["Low"].min())
    except Exception:
        pass

    if currency == "GBP" and price > 100:
        price /= 100.0
        prev_close /= 100.0
        high_52 /= 100.0
        low_52 /= 100.0
        if not hist.empty:
            hist["Close"] = hist["Close"] / 100.0

    day_chg_pct = ((price - prev_close) / prev_close * 100.0) if prev_close > 0 else 0.0

    inc = pd.DataFrame()
    bs = pd.DataFrame()
    cf = pd.DataFrame()
    try:
        inc = tk.income_stmt
    except Exception:
        pass
    try:
        bs = tk.balance_sheet
    except Exception:
        pass
    try:
        cf = tk.cashflow
    except Exception:
        pass

    rev_raw = pick_row(inc, ["Total Revenue", "Operating Revenue", "Revenue"])
    ebitda_raw = pick_row(inc, ["EBITDA", "Normalized EBITDA"])
    ebit_raw = pick_row(inc, ["Operating Income", "EBIT", "Total Operating Income As Reported"])
    da_raw = abs(pick_row(cf, ["Depreciation And Amortization", "Depreciation Amortization Depletion", "Reconciled Depreciation"]))
    if da_raw == 0.0:
        da_raw = abs(pick_row(inc, ["Reconciled Depreciation", "Depreciation And Amortization In Income Statement"]))
    if ebitda_raw == 0.0 and ebit_raw != 0.0:
        ebitda_raw = ebit_raw + da_raw

    cash_raw = pick_row(bs, [
        "Cash Cash Equivalents And Short Term Investments",
        "Cash And Cash Equivalents",
        "Cash Financial",
    ])
    debt_raw = pick_row(bs, ["Total Debt"])
    if debt_raw == 0.0:
        debt_raw = pick_row(bs, ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"]) + pick_row(bs, ["Current Debt", "Current Debt And Capital Lease Obligation"])

    capex_raw = abs(pick_row(cf, ["Capital Expenditure", "Purchase Of PPE"]))

    info = {}
    try:
        info = tk.info or {}
    except Exception:
        info = {}

    if rev_raw == 0.0:
        rev_raw = float(info.get("totalRevenue") or 0.0)
    if ebitda_raw == 0.0:
        ebitda_raw = float(info.get("ebitda") or 0.0)
    if cash_raw == 0.0:
        cash_raw = float(info.get("totalCash") or 0.0)
    if debt_raw == 0.0:
        debt_raw = float(info.get("totalDebt") or 0.0)
    if mkt_cap == 0.0:
        mkt_cap = float(info.get("marketCap") or 0.0)

    rev_m = rev_raw / 1e6
    ebitda_m = ebitda_raw / 1e6
    cash_m = cash_raw / 1e6
    debt_m = debt_raw / 1e6
    mkt_cap_m = mkt_cap / 1e6

    live_ev_m = (mkt_cap_m + debt_m - cash_m) if mkt_cap_m > 0 else float(info.get("enterpriseValue") or 0.0) / 1e6
    trading_ev_ebitda = (live_ev_m / ebitda_m) if (live_ev_m > 0 and ebitda_m > 0) else None

    da_pct_est = round(min(max((da_raw / rev_raw) * 100.0, 0.5), 25.0), 1) if (rev_raw > 0 and da_raw > 0) else 4.0
    capex_pct_est = round(min(max((capex_raw / rev_raw) * 100.0, 0.5), 25.0), 1) if (rev_raw > 0 and capex_raw > 0) else 5.0

    # Match friendly name from curated directory if available
    curated_match = next((c for c in meta["companies"] if c["ticker"] == sym), None)
    name = curated_match["name"] if curated_match else (info.get("shortName") or sym)
    sector = curated_match["sector"] if curated_match else (info.get("sector") or "Global Equities")

    return {
        "symbol": sym,
        "name": name,
        "exchange": meta["exchange"],
        "currency": currency,
        "curr_sym": curr_sym,
        "price": price,
        "day_chg_pct": day_chg_pct,
        "high_52": high_52,
        "low_52": low_52,
        "mkt_cap_m": mkt_cap_m,
        "live_ev_m": live_ev_m,
        "trading_ev_ebitda": trading_ev_ebitda,
        "sector": sector,
        "industry": info.get("industry") or sector,
        "summary": info.get("longBusinessSummary") or f"{name} ({sym}) listed on {meta['exchange']}.",
        "has_live_price": price > 0,
        "has_financials": rev_m > 0 and ebitda_m > 0,
        "rev": round(rev_m, 2) if rev_m > 0 else 1000.0,
        "ebitda": round(ebitda_m, 2) if ebitda_m > 0 else 200.0,
        "cash": round(cash_m, 2) if cash_m >= 0 else 50.0,
        "debt": round(debt_m, 2) if debt_m >= 0 else 300.0,
        "da_pct": da_pct_est,
        "capex_pct": capex_pct_est,
        "hist": hist,
    }


# -----------------------------------------------------------------------------
# 4b. EXTRA STATE + HISTORY LOADER
# -----------------------------------------------------------------------------
if "custom_ticker" not in st.session_state:
    st.session_state.custom_ticker = ""


@st.cache_data(ttl=900, show_spinner=False)
def load_history(sym: str, period: str, currency: str):
    interval = "1wk" if period in ("5y", "max") else "1d"
    try:
        h = yf.Ticker(sym).history(period=period, interval=interval)
    except Exception:
        return pd.DataFrame()
    if h is None or h.empty:
        return pd.DataFrame()
    if currency == "GBP" and float(h["Close"].iloc[-1]) > 100:
        for c in ["Open", "High", "Low", "Close"]:
            h[c] = h[c] / 100.0
    return h


def select_target(tk: str):
    st.session_state.selected_ticker = tk
    st.session_state.custom_ticker = ""
    st.toast(f"Loaded {tk} into the LBO model", icon="✅")


def clear_custom():
    st.session_state.custom_ticker = ""


# -----------------------------------------------------------------------------
# 5. BRAND BAR, MARKET TICKER & INTERACTIVE MARKET EXPLORER
# -----------------------------------------------------------------------------
html(
    """
    <div class="brandbar">
      <div class="brand"><div class="logo">L</div>
        <div><div class="brand-t">LeverageLabs</div><div class="brand-s">Global PE &amp; LBO terminal</div></div></div>
      <div class="live-pill"><span class="live-dot"></span>Live market data</div>
    </div>
    """
)

macro_data = load_macro_indices()
if macro_data:
    cells = "".join(
        f'<span class="tk"><b>{m["name"]}</b>{m["price"]:,.0f} '
        f'<span class="{"up" if m["chg"] >= 0 else "down"}">{"▲" if m["chg"] >= 0 else "▼"} {abs(m["chg"]):.2f}%</span></span>'
        for m in macro_data
    )
    html(f'<div class="marquee"><div class="marquee-track">{cells}{cells}{cells}{cells}</div></div>')

with st.expander("🌍 Market explorer — pick a continent, click a country on the map, choose a target", expanded=True):
    cont_cols = st.columns(len(CONTINENTS))
    for i, cont in enumerate(CONTINENTS):
        is_active = st.session_state.selected_continent == cont
        if cont_cols[i].button(
            cont, key=f"cont_btn_{cont}", **_STRETCH, type="primary" if is_active else "secondary"
        ):
            st.session_state.selected_continent = cont
            valid_countries = [
                k for k, v in GLOBAL_MARKETS.items() if cont == "All Continents" or v["continent"] == cont
            ]
            if st.session_state.selected_country not in valid_countries and valid_countries:
                new_c = valid_countries[0]
                st.session_state.selected_country = new_c
                st.session_state.selected_ticker = GLOBAL_MARKETS[new_c]["companies"][0]["ticker"]
                st.session_state.custom_ticker = ""
            st.rerun()

    map_col, list_col = st.columns([1.3, 1.0], gap="large")

    with map_col:
        filtered_countries = {
            k: v
            for k, v in GLOBAL_MARKETS.items()
            if st.session_state.selected_continent == "All Continents"
            or v["continent"] == st.session_state.selected_continent
        }
        iso_list, z_vals, hover_texts = [], [], []
        for c_name, c_info in filtered_countries.items():
            iso_list.append(c_info["iso3"])
            z_vals.append(100 if c_name == st.session_state.selected_country else 30)
            hover_texts.append(
                f"<b>{c_name}</b> · {c_info['exchange']}<br>"
                f"Currency {c_info['currency']} · Tax {c_info['tax_rate']:.1f}%<br>"
                f"Senior debt {c_info['senior_rate']:.2f}% · Typical lev {c_info['typical_lev']:.1f}x<br>"
                f"{len(c_info['companies'])} curated targets<br><i>Click to select</i>"
            )

        fig_map = go.Figure(
            go.Choropleth(
                locations=iso_list,
                z=z_vals,
                locationmode="ISO-3",
                text=hover_texts,
                hoverinfo="text",
                colorscale=[[0.0, "#BFEBDD"], [1.0, GREEN]],
                zmin=0,
                zmax=100,
                showscale=False,
                marker_line_color="#FFFFFF",
                marker_line_width=1.0,
            )
        )
        scope_map = {
            "All Continents": "world",
            "North America": "north america",
            "Europe": "europe",
            "Asia-Pacific": "asia",
            "South America": "south america",
        }
        fig_map.update_geos(
            scope=scope_map.get(st.session_state.selected_continent, "world"),
            bgcolor="rgba(0,0,0,0)",
            showframe=False,
            showcoastlines=False,
            showland=True,
            landcolor="#EEF0F4",
            showocean=True,
            oceancolor="#F8FAFD",
            showcountries=True,
            countrycolor="#FFFFFF",
            projection_type="natural earth",
        )
        fig_map.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=0, b=0),
            height=350,
            clickmode="event+select",
            hoverlabel=dict(bgcolor="#FFFFFF", font=dict(color=INK)),
        )
        try:
            map_event = st.plotly_chart(
                fig_map, on_select="rerun", selection_mode="points", key="global_market_map", **_STRETCH
            )
            pts = map_event.get("selection", {}).get("points", []) if isinstance(map_event, dict) else []
            if not pts and hasattr(map_event, "selection"):
                pts = map_event.selection.get("points", []) if map_event.selection else []
            if pts:
                clicked_iso = pts[0].get("location")
                if clicked_iso in ISO_TO_COUNTRY:
                    clicked_country = ISO_TO_COUNTRY[clicked_iso]
                    if clicked_country != st.session_state.selected_country:
                        st.session_state.selected_country = clicked_country
                        st.session_state.selected_ticker = GLOBAL_MARKETS[clicked_country]["companies"][0]["ticker"]
                        st.session_state.custom_ticker = ""
                        st.rerun()
        except TypeError:
            st.plotly_chart(fig_map, **_STRETCH)

    with list_col:
        country_options = list(filtered_countries.keys())
        curr_idx = (
            country_options.index(st.session_state.selected_country)
            if st.session_state.selected_country in country_options
            else 0
        )
        chosen_country = st.selectbox(
            "Country / exchange",
            country_options,
            index=curr_idx,
            format_func=lambda c: f"{c} — {GLOBAL_MARKETS[c]['exchange']} ({GLOBAL_MARKETS[c]['currency']})",
            on_change=clear_custom,
        )
        if chosen_country != st.session_state.selected_country:
            st.session_state.selected_country = chosen_country
            st.session_state.selected_ticker = GLOBAL_MARKETS[chosen_country]["companies"][0]["ticker"]
            st.session_state.custom_ticker = ""
            st.rerun()

        c_meta = GLOBAL_MARKETS[st.session_state.selected_country]
        all_country_cos = c_meta["companies"]
        sectors = ["All sectors"] + sorted(set(c["sector"] for c in all_country_cos))
        chosen_sector = st.selectbox("Sector", sectors, index=0)
        filtered_cos = [c for c in all_country_cos if chosen_sector == "All sectors" or c["sector"] == chosen_sector]
        if not filtered_cos:
            filtered_cos = all_country_cos

        co_tickers = [c["ticker"] for c in filtered_cos]
        tk_idx = co_tickers.index(st.session_state.selected_ticker) if st.session_state.selected_ticker in co_tickers else 0
        chosen_tk = st.selectbox(
            f"Target company ({len(filtered_cos)} in {st.session_state.selected_country})",
            co_tickers,
            index=tk_idx,
            format_func=lambda t: next(
                (f"{c['name']} ({c['ticker']}) · {c['sector']}" for c in filtered_cos if c["ticker"] == t), t
            ),
            on_change=clear_custom,
        )
        if chosen_tk != st.session_state.selected_ticker:
            st.session_state.selected_ticker = chosen_tk
            st.rerun()

        cc1, cc2 = st.columns([2.2, 1])
        with cc1:
            custom_in = st.text_input(
                "Or analyse any Yahoo Finance ticker",
                value="",
                placeholder="e.g. AAPL, INFY.NS, 7203.T",
                label_visibility="visible",
            )
        with cc2:
            st.markdown("<div style='height:1.65rem'></div>", unsafe_allow_html=True)
            if st.button("Analyse →", **_STRETCH, type="primary"):
                if custom_in.strip():
                    st.session_state.custom_ticker = custom_in.strip().upper()
                    st.toast(f"Analysing {st.session_state.custom_ticker}", icon="🔎")
                    st.rerun()
        if st.session_state.custom_ticker:
            st.caption(
                f"Custom ticker **{st.session_state.custom_ticker}** is active (using {st.session_state.selected_country} debt & tax assumptions). "
                "Pick any curated company above to go back."
            )

        html(
            f'<div class="desk-note"><b>🏛️ {st.session_state.selected_country} capital markets:</b> {c_meta["desk_note"]}</div>'
        )

# -----------------------------------------------------------------------------
# 6. LOAD LIVE DATA FOR SELECTED TARGET & SIDEBAR LBO CONTROLS
# -----------------------------------------------------------------------------
active_country = st.session_state.selected_country
active_ticker = st.session_state.custom_ticker or st.session_state.selected_ticker
country_cfg = GLOBAL_MARKETS[active_country]
curr_sym = country_cfg["curr_sym"]
curr_code = country_cfg["currency"]


def set_preset(preset: dict):
    st.session_state[f"k_sr_{active_country}"] = preset["sr"]
    st.session_state[f"k_sub_{active_country}"] = preset["sub"]
    st.session_state["k_sweep"] = preset["sweep"]
    st.session_state["k_hold"] = preset["hold"]
    st.toast(f"{preset['label']} structure applied", icon="⚙️")


with st.sidebar:
    html('<div class="brand"><div class="logo">L</div><div><div class="brand-t">LBO Automator</div>'
         f'<div class="brand-s">{active_country} · {country_cfg["exchange"]}</div></div></div>')
    st.write("")

    c_mode, c_ref = st.columns([3, 1])
    with c_mode:
        data_mode = st.radio("Data source", ["Live market", "Manual override"], horizontal=True)
    with c_ref:
        st.markdown("<div style='height:1.65rem'></div>", unsafe_allow_html=True)
        if st.button("↻", help="Refresh live market quotes & filings", **_STRETCH):
            st.cache_data.clear()
            st.toast("Live data refreshed", icon="🔄")
            st.rerun()

    auto_local_rates = st.toggle(
        "Auto-calibrate local debt & tax rates",
        value=True,
        help="Sets senior/sub interest rates, leverage and tax to the selected country's market benchmark.",
    )

    with st.spinner(f"Loading live financials for {active_ticker}..."):
        live_payload = load_live_company(active_ticker, active_country)

    if data_mode == "Live market":
        if live_payload["has_live_price"] and live_payload["has_financials"]:
            st.success(f"Live: **{live_payload['name']}** ({live_payload['symbol']})")
        elif live_payload["has_live_price"]:
            st.info(f"Live price connected for **{live_payload['symbol']}** (using baseline financials).")
        else:
            st.warning(f"Using baseline figures for {active_ticker}.")

    scenario_choice = st.radio("Operating scenario", ["Downside", "Base", "Upside"], index=1, horizontal=True)
    target_hurdle_irr = st.number_input("Sponsor hurdle IRR (%)", min_value=5.0, max_value=45.0, value=20.0, step=1.0)

    def_name = live_payload["name"] if data_mode == "Live market" else "Custom Target"
    def_rev = live_payload["rev"] if data_mode == "Live market" else 1000.0
    def_ebitda = live_payload["ebitda"] if data_mode == "Live market" else 200.0
    def_cash = live_payload["cash"] if data_mode == "Live market" else 50.0
    def_debt = live_payload["debt"] if data_mode == "Live market" else 300.0
    def_da = live_payload["da_pct"] if data_mode == "Live market" else 4.0
    def_capex = live_payload["capex_pct"] if data_mode == "Live market" else 5.0

    def_tax = float(country_cfg["tax_rate"]) if auto_local_rates else 25.0
    def_sr_rate = float(country_cfg["senior_rate"]) if auto_local_rates else 6.5
    def_sub_rate = float(country_cfg["sub_rate"]) if auto_local_rates else 10.5
    def_sr_lev = float(round(country_cfg["typical_lev"] * 0.65 * 4) / 4) if auto_local_rates else 3.25
    def_sub_lev = float(round(country_cfg["typical_lev"] * 0.35 * 4) / 4) if auto_local_rates else 1.75

    default_entry = 10.0
    if data_mode == "Live market" and live_payload["trading_ev_ebitda"]:
        default_entry = float(round(min(max(live_payload["trading_ev_ebitda"], 5.0), 22.0) * 2) / 2)

    st.markdown("**Quick capital structure**")
    p1, p2, p3 = st.columns(3)
    presets = {
        "Safe": dict(label="Conservative", sr=2.5, sub=0.5, sweep=100.0, hold=5),
        "Market": dict(label="Market", sr=def_sr_lev, sub=def_sub_lev, sweep=80.0, hold=5),
        "Max": dict(label="Aggressive", sr=4.5, sub=2.0, sweep=60.0, hold=5),
    }
    p1.button("Safe", on_click=set_preset, args=(presets["Safe"],), **_STRETCH)
    p2.button("Market", on_click=set_preset, args=(presets["Market"],), **_STRETCH)
    p3.button("Max", on_click=set_preset, args=(presets["Max"],), **_STRETCH)

    with st.expander(f"Company financials ({curr_sym} millions)", expanded=False):
        target_name = st.text_input("Target name", value=def_name, key=f"k_name_{active_ticker}_{data_mode}")
        c1, c2 = st.columns(2)
        with c1:
            ltm_rev = st.number_input("LTM revenue", min_value=0.1, value=float(def_rev), step=50.0, key=f"k_rev_{active_ticker}_{data_mode}")
            da_pct = st.number_input("D&A % rev", min_value=0.0, max_value=40.0, value=float(def_da), step=0.5, key=f"k_da_{active_ticker}_{data_mode}")
            nwc_pct = st.number_input("NWC % of Δrev", min_value=-20.0, max_value=50.0, value=10.0, step=1.0)
            cash_bs = st.number_input("Cash", min_value=0.0, value=float(def_cash), step=10.0, key=f"k_cash_{active_ticker}_{data_mode}")
        with c2:
            ltm_ebitda = st.number_input("LTM EBITDA", min_value=0.1, value=float(def_ebitda), step=10.0, key=f"k_ebitda_{active_ticker}_{data_mode}")
            capex_pct = st.number_input("Capex % rev", min_value=0.0, max_value=40.0, value=float(def_capex), step=0.5, key=f"k_capex_{active_ticker}_{data_mode}")
            tax_rate = st.number_input("Corp tax %", min_value=0.0, max_value=50.0, value=def_tax, step=0.5, key=f"k_tax_{active_country}_{auto_local_rates}")
            existing_debt = st.number_input("Existing debt", min_value=0.0, value=float(def_debt), step=10.0, key=f"k_debt_{active_ticker}_{data_mode}")

    with st.expander("Valuation & hold period", expanded=True):
        entry_mult = st.slider("Entry EV / EBITDA (x)", 3.0, 28.0, default_entry, 0.5, key=f"k_entry_{active_ticker}_{data_mode}")
        exit_mult = st.slider("Exit EV / EBITDA (x)", 3.0, 28.0, default_entry, 0.5, key=f"k_exit_{active_ticker}_{data_mode}")
        hold_years = st.slider("Hold period (years)", 3, 7, 5, 1, key="k_hold")
        tx_fee_pct = st.slider("Transaction fees (% EV)", 0.0, 5.0, 2.0, 0.25)
        fin_fee_pct = st.slider("Financing fees (% debt)", 0.0, 5.0, 2.0, 0.25)
        min_cash = st.number_input(f"Minimum cash ({curr_sym}M)", min_value=0.0, value=round(ltm_rev * 0.02, 1), step=5.0, key=f"k_mincash_{active_ticker}_{ltm_rev}")

    with st.expander("Debt tranches & cash sweep", expanded=True):
        senior_x = st.slider("Senior term loan (x EBITDA)", 0.0, 6.5, def_sr_lev, 0.25, key=f"k_sr_{active_country}")
        senior_rate = st.slider("Senior interest rate (%)", 1.0, 18.0, def_sr_rate, 0.25, key=f"k_srr_{active_country}_{auto_local_rates}")
        senior_amort = st.slider("Senior mandatory amort (%/yr)", 0.0, 20.0, 5.0, 1.0)
        sub_x = st.slider("Subordinated notes (x EBITDA)", 0.0, 4.0, def_sub_lev, 0.25, key=f"k_sub_{active_country}")
        sub_rate = st.slider("Subordinated interest rate (%)", 3.0, 22.0, def_sub_rate, 0.25, key=f"k_subr_{active_country}_{auto_local_rates}")
        cash_sweep = st.slider("Excess FCF cash sweep (%)", 0.0, 100.0, 80.0, 5.0, key="k_sweep")

    with st.expander("Operating growth & margins", expanded=False):
        base_margin_default = round((ltm_ebitda / ltm_rev) * 100, 1) if ltm_rev > 0 else 20.0
        rev_growth = st.slider("Annual revenue growth (%)", -5.0, 30.0, 6.5, 0.5)
        ebitda_margin = st.slider(
            "Target EBITDA margin (%)", 2.0, 70.0, float(min(max(base_margin_default, 2.0), 70.0)), 0.5,
            key=f"k_margin_{active_ticker}_{ltm_ebitda}_{ltm_rev}",
        )

scen_adj = {
    "Base": {"g_delta": 0.0, "m_delta": 0.0, "exit_delta": 0.0},
    "Upside": {"g_delta": 2.5, "m_delta": 1.5, "exit_delta": 1.0},
    "Downside": {"g_delta": -2.5, "m_delta": -1.5, "exit_delta": -1.0},
}[scenario_choice]

eff_growth = (rev_growth + scen_adj["g_delta"]) / 100.0
eff_margin = max((ebitda_margin + scen_adj["m_delta"]) / 100.0, 0.01)
eff_exit_mult = max(exit_mult + scen_adj["exit_delta"], 2.0)

# -----------------------------------------------------------------------------
# 7. CORE LBO ENGINE
# -----------------------------------------------------------------------------
def compute_lbo(e_mult, x_mult, years, s_lev, sub_lev, g_rate, m_rate):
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

        tot_int = (s_open * (senior_rate / 100.0)) + (sub_open * (sub_rate / 100.0))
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
            deficit = abs(rem_fcf)
            cash_draw = min(max(cum_cash - min_cash, 0.0), deficit)
            cum_cash -= cash_draw
            s_open += (deficit - cash_draw)

        s_close = max(s_open - mand_amort - opt_s, 0.0)
        sub_close = max(sub_open - opt_sub, 0.0)
        cum_cash += cash_build
        tot_debt_close = s_close + sub_close
        net_debt_close = tot_debt_close - cum_cash

        rows.append({
            "Year": f"Year {yr}",
            "Revenue": rev,
            "EBITDA": ebitda,
            "EBIT": ebit,
            "Interest": tot_int,
            "Taxes": taxes,
            "Net Income": net_inc,
            "CapEx": capex,
            "Δ NWC": d_nwc,
            "Levered FCF": fcf,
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
# 7b. EXTRA ANALYTICS HELPERS
# -----------------------------------------------------------------------------
def max_entry_for_hurdle(target_irr: float):
    """Highest entry multiple that still clears the hurdle IRR (bisection)."""
    lo, hi = 2.0, 40.0
    if compute_lbo(lo, eff_exit_mult, hold_years, senior_x, sub_x, eff_growth, eff_margin)["irr"] < target_irr:
        return None
    for _ in range(28):
        mid = (lo + hi) / 2
        irr_mid = compute_lbo(mid, eff_exit_mult, hold_years, senior_x, sub_x, eff_growth, eff_margin)["irr"]
        if irr_mid >= target_irr:
            lo = mid
        else:
            hi = mid
    return lo


def heat(df: pd.DataFrame) -> go.Figure:
    z = df.values
    fig = go.Figure(
        go.Heatmap(
            z=z,
            x=list(df.columns),
            y=list(df.index),
            colorscale=[[0, RED], [0.5, "#FFFFFF"], [1, GREEN]],
            zmin=target_hurdle_irr - 15,
            zmax=target_hurdle_irr + 15,
            text=[[f"{v:.1f}%" for v in row] for row in z],
            texttemplate="%{text}",
            textfont=dict(size=13, color=INK),
            hovertemplate="%{y}  ×  %{x}<br><b>IRR %{z:.1f}%</b><extra></extra>",
            showscale=False,
            xgap=3,
            ygap=3,
        )
    )
    fig.update_yaxes(autorange="reversed")
    style_fig(fig, 330, legend_top=False)
    return fig


def build_xlsx():
    try:
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as xw:
            pd.DataFrame(
                {
                    "Metric": ["Target", "Ticker", "Market", "Scenario", "Hold (yrs)", "Entry EV/EBITDA", "Exit EV/EBITDA",
                               "Purchase EV", "Sponsor equity", "Exit equity", "MOIC", "IRR %"],
                    "Value": [target_name, active_ticker, active_country, scenario_choice, hold_years, entry_mult,
                              eff_exit_mult, res["purchase_ev"], res["sponsor_equity"], res["exit_equity"],
                              round(res["moic"], 3), round(res["irr"], 2)],
                }
            ).to_excel(xw, sheet_name="Summary", index=False)
            df_su.to_excel(xw, sheet_name="Sources & Uses", index=False)
            df_model.to_excel(xw, sheet_name="Operating & Debt", index=False)
            df_mat1.to_excel(xw, sheet_name="IRR Sensitivity")
            df_scen.to_excel(xw, sheet_name="Scenarios", index=False)
        return buf.getvalue()
    except Exception:
        return None


# -----------------------------------------------------------------------------
# 8. DEAL HERO, STAT STRIP & KPI RIBBON
# -----------------------------------------------------------------------------
lp = live_payload
if lp["has_live_price"]:
    chg = lp["day_chg_pct"]
    price_html = (
        f'<div class="hero-px">{curr_sym}{lp["price"]:,.2f}</div>{pill(chg)}'
    )
else:
    price_html = '<span class="pill flat">Baseline figures · no live quote</span>'

html(
    f"""
    <div class="hero">
      <div class="hero-l">
        <div class="avatar" style="background:{avatar_bg(active_ticker)}">{initials(target_name)}</div>
        <div><div class="hero-name">{target_name}</div>
        <div class="hero-sub">{lp["symbol"]} · {lp["exchange"]} · {lp["sector"]}</div></div>
      </div>
      <div class="hero-r">{price_html}</div>
    </div>
    """
)

if lp["has_live_price"]:
    rng_pos = 0.5
    if lp["high_52"] > lp["low_52"] > 0:
        rng_pos = min(max((lp["price"] - lp["low_52"]) / (lp["high_52"] - lp["low_52"]), 0.0), 1.0)
    tr = lp["trading_ev_ebitda"]
    tr_txt = f"{tr:.1f}x" if tr else "N/A"
    diff = ""
    if tr:
        d = (entry_mult / tr - 1.0) * 100.0
        diff = f'<span class="{"up" if d <= 0 else "down"}" style="font-size:.74rem"> LBO entry {d:+.0f}%</span>'
    html(
        f"""
        <div class="stats">
          <div class="stat"><div class="l">Market cap</div><div class="v">{curr_sym}{lp["mkt_cap_m"]:,.0f}M</div></div>
          <div class="stat"><div class="l">Enterprise value</div><div class="v">{curr_sym}{lp["live_ev_m"]:,.0f}M</div></div>
          <div class="stat"><div class="l">Public EV / EBITDA</div><div class="v">{tr_txt}{diff}</div></div>
          <div class="stat"><div class="l">LTM revenue · EBITDA</div><div class="v">{curr_sym}{ltm_rev:,.0f}M · {curr_sym}{ltm_ebitda:,.0f}M</div></div>
          <div class="stat"><div class="l">52-week range</div>
            <div class="v" style="font-size:.88rem">{curr_sym}{lp["low_52"]:,.2f} – {curr_sym}{lp["high_52"]:,.2f}</div>
            <div class="rng"><i style="left:{rng_pos*100:.0f}%"></i></div></div>
        </div>
        """
    )

html(
    f'<span class="badge g">{active_country.upper()} · {curr_code} ({curr_sym}M)</span>'
    f'<span class="badge">SCENARIO · {scenario_choice.upper()}</span>'
    f'<span class="badge">{hold_years}-YEAR HOLD</span>'
    f'<span class="badge">SENIOR {senior_rate:.2f}% · SUB {sub_rate:.2f}% · TAX {tax_rate:.1f}%</span>'
)

irr_spread = res["irr"] - target_hurdle_irr
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("IRR", f"{res['irr']:.1f}%", f"{irr_spread:+.1f} pts vs {target_hurdle_irr:.0f}% hurdle")
m2.metric("MOIC", f"{res['moic']:.2f}x", f"{curr_sym}{res['exit_equity'] - res['sponsor_equity']:,.0f}M gain")
m3.metric("Sponsor equity", f"{curr_sym}{res['sponsor_equity']:,.0f}M", f"{(res['sponsor_equity']/res['total_sources'])*100:.1f}% of capital", delta_color="off")
m4.metric("Entry → exit EV", f"{entry_mult:.1f}x → {eff_exit_mult:.1f}x", f"{curr_sym}{res['purchase_ev']:,.0f}M → {curr_sym}{res['exit_ev']:,.0f}M", delta_color="off")
m5.metric("Exit equity", f"{curr_sym}{res['exit_equity']:,.0f}M", f"Net debt {curr_sym}{res['end_debt'] - res['end_cash']:,.0f}M", delta_color="off")

st.write("")

# -----------------------------------------------------------------------------
# 9. INTERACTIVE TABS
# -----------------------------------------------------------------------------
tab_over, tab_board, tab_op, tab_sens, tab_scen, tab_mc, tab_comp, tab_exp = st.tabs(
    ["Overview", f"{active_country} market", "Operating & debt", "Sensitivities", "Scenarios", "Monte Carlo", "Company & chart", "Export"]
)

# === OVERVIEW ===
with tab_over:
    col_a, col_b = st.columns([1.55, 1], gap="large")

    with col_a:
        st.subheader("Where the return comes from")
        wf_labels = ["Sponsor equity", "EBITDA growth", "Multiple expansion", "Debt paydown & cash", "Fees drag", "Exit equity"]
        wf_values = [res["sponsor_equity"], res["attr_ebitda"], res["attr_multiple"], res["attr_debt_cash"], res["attr_fees"], res["exit_equity"]]
        wf_measures = ["absolute", "relative", "relative", "relative", "relative", "total"]
        fig_wf = go.Figure(
            go.Waterfall(
                orientation="v", measure=wf_measures, x=wf_labels, y=wf_values,
                text=[f"{curr_sym}{v:+,.0f}M" if m == "relative" else f"{curr_sym}{v:,.0f}M" for v, m in zip(wf_values, wf_measures)],
                textposition="outside", textfont=dict(color=INK, size=12),
                connector=dict(line=dict(color="#D5D8E2", width=1.2, dash="dot")),
                increasing=dict(marker=dict(color=GREEN)),
                decreasing=dict(marker=dict(color=RED)),
                totals=dict(marker=dict(color=BLUE)),
                hovertemplate="%{x}<br><b>%{y:,.1f}</b><extra></extra>",
            )
        )
        lo_y = min(0.0, min(np.cumsum([wf_values[0]] + wf_values[1:5]))) * 1.2
        fig_wf.update_layout(yaxis=dict(title=f"{curr_sym} millions", range=[lo_y, max(res["exit_equity"], res["sponsor_equity"]) * 1.3 + 1]), showlegend=False)
        style_fig(fig_wf, 400, legend_top=False)
        st.plotly_chart(fig_wf, **_STRETCH)

    with col_b:
        st.subheader("Deal verdict")
        max_entry = max_entry_for_hurdle(target_hurdle_irr)
        if irr_spread >= 0:
            html(
                f'<div class="verdict ok"><div class="h">✓ Clears the {target_hurdle_irr:.0f}% hurdle</div>'
                f'<div class="s">IRR of {res["irr"]:.1f}% is {irr_spread:.1f} pts above target, returning {res["moic"]:.2f}x in {hold_years} years.</div></div>'
            )
        else:
            html(
                f'<div class="verdict bad"><div class="h">✗ Misses the {target_hurdle_irr:.0f}% hurdle</div>'
                f'<div class="s">IRR of {res["irr"]:.1f}% is {abs(irr_spread):.1f} pts short. Try a lower entry price, more leverage or a longer sweep.</div></div>'
            )
        if max_entry:
            max_ev = max_entry * ltm_ebitda
            st.metric(f"Max entry multiple for {target_hurdle_irr:.0f}% IRR", f"{max_entry:.1f}x", f"{curr_sym}{max_ev:,.0f}M walk-away EV", delta_color="off")
        else:
            st.metric(f"Max entry multiple for {target_hurdle_irr:.0f}% IRR", "Not reachable", "Hurdle too high for these assumptions", delta_color="off")

        gmax = max(40.0, res["irr"] * 1.25, target_hurdle_irr * 1.6)
        fig_g = go.Figure(
            go.Indicator(
                mode="gauge+number+delta",
                value=res["irr"],
                number=dict(suffix="%", font=dict(size=34, color=INK)),
                delta=dict(reference=target_hurdle_irr, suffix=" pts", increasing=dict(color=GREEN), decreasing=dict(color=RED)),
                gauge=dict(
                    axis=dict(range=[min(0, res["irr"]), gmax], tickcolor=MUTED),
                    bar=dict(color=GREEN if irr_spread >= 0 else RED, thickness=0.28),
                    bgcolor="#FFFFFF",
                    borderwidth=0,
                    steps=[
                        dict(range=[min(0, res["irr"]), target_hurdle_irr * 0.75], color=RED_L),
                        dict(range=[target_hurdle_irr * 0.75, target_hurdle_irr], color="#FFF4D6"),
                        dict(range=[target_hurdle_irr, gmax], color=GREEN_L),
                    ],
                    threshold=dict(line=dict(color=INK, width=3), thickness=0.8, value=target_hurdle_irr),
                ),
            )
        )
        style_fig(fig_g, 215, legend_top=False)
        fig_g.update_layout(margin=dict(l=20, r=20, t=20, b=0))
        st.plotly_chart(fig_g, **_STRETCH)

    col_su, col_cap = st.columns([1.35, 1], gap="large")
    with col_su:
        st.subheader("Sources & uses")
        su_rows = [
            ("Source", "Senior term loan", res["senior_init"], res["senior_init"] / res["total_sources"] * 100),
            ("Source", "Subordinated notes", res["sub_init"], res["sub_init"] / res["total_sources"] * 100),
            ("Source", "Existing cash utilised", res["cash_used"], res["cash_used"] / res["total_sources"] * 100),
            ("Source", "Sponsor equity", res["sponsor_equity"], res["sponsor_equity"] / res["total_sources"] * 100),
            ("Source", "Total sources", res["total_sources"], 100.0),
            ("Use", "Purchase enterprise value", res["purchase_ev"], res["purchase_ev"] / res["total_uses"] * 100),
            ("Use", "Refinanced existing debt", existing_debt, existing_debt / res["total_uses"] * 100),
            ("Use", "Transaction fees", res["tx_fees"], res["tx_fees"] / res["total_uses"] * 100),
            ("Use", "Financing fees", res["fin_fees"], res["fin_fees"] / res["total_uses"] * 100),
            ("Use", "Minimum cash to balance sheet", min_cash, min_cash / res["total_uses"] * 100),
            ("Use", "Total uses", res["total_uses"], 100.0),
        ]
        df_su = pd.DataFrame(su_rows, columns=["Side", "Item", f"Amount ({curr_sym}M)", "% of total"])
        st.dataframe(
            df_su,
            hide_index=True,
            height=425,
            column_config={
                f"Amount ({curr_sym}M)": st.column_config.NumberColumn(format="%,.1f"),
                "% of total": st.column_config.ProgressColumn(format="%.1f%%", min_value=0, max_value=100),
            },
            **_STRETCH,
        )

    with col_cap:
        st.subheader("Capital structure at close")
        fig_cap = go.Figure(
            go.Pie(
                labels=["Senior loan", "Subordinated notes", "Balance-sheet cash", "Sponsor equity"],
                values=[res["senior_init"], res["sub_init"], res["cash_used"], res["sponsor_equity"]],
                hole=0.62,
                marker=dict(colors=[BLUE, "#9AA5FF", "#C9CCD8", GREEN], line=dict(color="#FFFFFF", width=2)),
                textinfo="percent",
                hovertemplate="%{label}<br>%{value:,.1f}M · %{percent}<extra></extra>",
                sort=False,
            )
        )
        fig_cap.update_layout(
            annotations=[dict(text=f"<b>{curr_sym}{res['total_sources']:,.0f}M</b><br>total", showarrow=False, font=dict(size=15, color=INK))],
            legend=dict(orientation="h", y=-0.05),
        )
        style_fig(fig_cap, 425, legend_top=False)
        st.plotly_chart(fig_cap, **_STRETCH)

    entry_lev_total = res["total_new_debt"] / ltm_ebitda
    yr1_cov = df_model["Int Coverage (x)"].iloc[0]
    exit_net_lev = df_model["Net Lev (x)"].iloc[-1]
    d1, d2, d3 = st.columns(3)
    d1.metric("Opening leverage", f"{entry_lev_total:.2f}x", f"{senior_x:.2f}x senior · {sub_x:.2f}x sub", delta_color="off")
    d2.metric("Year-1 interest cover", f"{yr1_cov:.2f}x", "Healthy (>2.0x)" if yr1_cov >= 2 else "Tight (<2.0x)", delta_color="normal" if yr1_cov >= 2 else "inverse")
    d3.metric("Exit net leverage", f"{exit_net_lev:.2f}x", f"{exit_net_lev - entry_lev_total:+.2f}x vs entry", delta_color="inverse")

# === MARKET BOARD ===
with tab_board:
    st.subheader(f"Live screener · {active_country} ({country_cfg['exchange']})")
    df_board = load_country_board(active_country)

    bc1, bc2 = st.columns([1, 2])
    with bc1:
        sort_by = st.selectbox("Sort by", ["Default", "Top gainers (1D)", "Top losers (1D)", "Best 5-day", "Price: high → low"])
    sorted_board = df_board.copy()
    if sort_by == "Top gainers (1D)":
        sorted_board = sorted_board.sort_values("1D %", ascending=False)
    elif sort_by == "Top losers (1D)":
        sorted_board = sorted_board.sort_values("1D %", ascending=True)
    elif sort_by == "Best 5-day":
        sorted_board = sorted_board.sort_values("5D %", ascending=False)
    elif sort_by == "Price: high → low":
        sorted_board = sorted_board.sort_values("Live Price", ascending=False)

    rows_list = sorted_board.to_dict("records")
    for i in range(0, len(rows_list), 3):
        cols = st.columns(3, gap="medium")
        for col, row in zip(cols, rows_list[i : i + 3]):
            with col:
                is_active = row["Ticker"] == st.session_state.selected_ticker and not st.session_state.custom_ticker
                price_txt = f"{curr_sym}{row['Live Price']:,.2f}" if row["Live Price"] > 0 else "—"
                html(
                    f"""
                    <div class="scard {'active' if is_active else ''}">
                      <div class="top"><div class="av" style="background:{avatar_bg(row['Ticker'])}">{initials(row['Company'])}</div>
                        <div><div class="nm">{row['Company']}</div><div class="sc">{row['Ticker']} · {row['Sector']}</div></div></div>
                      <div class="px"><div class="p">{price_txt}</div>
                        <div style="text-align:right">{pill(row['1D %'])}<div class="sc" style="margin-top:3px">5D <span class="{'up' if row['5D %'] >= 0 else 'down'}">{row['5D %']:+.2f}%</span></div></div></div>
                    </div>
                    """
                )
                st.button(
                    "✓ Active in LBO" if is_active else "Run LBO →",
                    key=f"run_{row['Ticker']}",
                    on_click=select_target,
                    args=(row["Ticker"],),
                    **_STRETCH,
                    disabled=is_active,
                )

    st.write("")
    st.subheader("1-day movers")
    mv = df_board.sort_values("1D %")
    fig_mv = go.Figure(
        go.Bar(
            x=mv["1D %"], y=mv["Company"], orientation="h",
            marker_color=[GREEN if v >= 0 else RED for v in mv["1D %"]],
            text=[f"{v:+.2f}%" for v in mv["1D %"]], textposition="outside",
            hovertemplate="%{y}<br><b>%{x:+.2f}%</b><extra></extra>",
        )
    )
    fig_mv.update_layout(xaxis_title="1D change (%)")
    style_fig(fig_mv, max(280, 34 * len(mv) + 80), legend_top=False)
    st.plotly_chart(fig_mv, **_STRETCH)

# === OPERATING MODEL & DEBT ===
with tab_op:
    st.subheader(f"Income statement, cash flow & debt schedule ({curr_sym}M)")
    disp_cols = ["Year", "Revenue", "EBITDA", "EBIT", "Interest", "Taxes", "Net Income", "CapEx", "Δ NWC",
                 "Levered FCF", "Senior Close", "Sub Close", "Cash", "Net Debt", "Net Lev (x)"]
    fmt_dict = {col: "{:,.1f}" for col in disp_cols if col not in ["Year", "Net Lev (x)"]}
    fmt_dict["Net Lev (x)"] = "{:.2f}x"

    def color_sign(v):
        if isinstance(v, (int, float, np.floating)) and not pd.isna(v) and v != 0:
            return f"color:{GREEN};font-weight:600" if v > 0 else f"color:{RED};font-weight:600"
        return ""

    st.dataframe(
        df_model[disp_cols].style.format(fmt_dict).map(color_sign, subset=["Levered FCF"]),
        hide_index=True, **_STRETCH,
    )
    st.write("")
    ch1, ch2 = st.columns(2, gap="large")
    with ch1:
        st.subheader("De-leveraging path")
        fig_debt = go.Figure()
        fig_debt.add_trace(go.Bar(x=df_model["Year"], y=df_model["Senior Close"], name="Senior loan", marker_color=BLUE))
        fig_debt.add_trace(go.Bar(x=df_model["Year"], y=df_model["Sub Close"], name="Subordinated notes", marker_color="#9AA5FF"))
        fig_debt.add_trace(go.Scatter(x=df_model["Year"], y=df_model["Net Lev (x)"], name="Net debt / EBITDA", yaxis="y2",
                                      mode="lines+markers", line=dict(color=GREEN, width=3), marker=dict(size=8)))
        fig_debt.update_layout(barmode="stack", yaxis=dict(title=f"Debt ({curr_sym}M)"),
                               yaxis2=dict(title="Leverage (x)", overlaying="y", side="right", showgrid=False))
        style_fig(fig_debt, 360)
        st.plotly_chart(fig_debt, **_STRETCH)
    with ch2:
        st.subheader("Revenue, EBITDA & levered FCF")
        fig_op = go.Figure()
        fig_op.add_trace(go.Bar(x=df_model["Year"], y=df_model["Revenue"], name="Revenue", marker_color=BLUE_L, marker_line=dict(color=BLUE, width=1.2)))
        fig_op.add_trace(go.Scatter(x=df_model["Year"], y=df_model["EBITDA"], name="EBITDA", mode="lines+markers", line=dict(color=BLUE, width=3)))
        fig_op.add_trace(go.Scatter(x=df_model["Year"], y=df_model["Levered FCF"], name="Levered FCF", mode="lines+markers", line=dict(color=GREEN, width=3)))
        fig_op.update_layout(yaxis=dict(title=f"{curr_sym} millions"))
        style_fig(fig_op, 360)
        st.plotly_chart(fig_op, **_STRETCH)

# === SENSITIVITIES ===
with tab_sens:
    st.subheader("IRR sensitivity heatmaps")
    st.caption(f"Green cells beat your {target_hurdle_irr:.0f}% hurdle, red cells miss it. Hover for exact IRR.")
    entry_grid = [round(entry_mult + d, 1) for d in [-2.0, -1.0, 0.0, 1.0, 2.0] if entry_mult + d > 1.5]
    exit_grid = [round(eff_exit_mult + d, 1) for d in [-2.0, -1.0, 0.0, 1.0, 2.0] if eff_exit_mult + d > 1.5]
    s1, s2 = st.columns(2, gap="large")
    with s1:
        st.markdown("**Entry multiple (rows) × exit multiple (columns)**")
        mat1 = {f"Exit {xm:.1f}x": [compute_lbo(em, xm, hold_years, senior_x, sub_x, eff_growth, eff_margin)["irr"] for em in entry_grid] for xm in exit_grid}
        df_mat1 = pd.DataFrame(mat1, index=[f"Entry {em:.1f}x" for em in entry_grid])
        st.plotly_chart(heat(df_mat1), **_STRETCH)
    with s2:
        st.markdown("**Senior leverage (rows) × exit multiple (columns)**")
        lev_grid = sorted(set(round(max(senior_x + d, 0.0), 2) for d in [-1.5, -0.75, 0.0, 0.75, 1.5]))
        mat2 = {f"Exit {xm:.1f}x": [compute_lbo(entry_mult, xm, hold_years, lv, sub_x, eff_growth, eff_margin)["irr"] for lv in lev_grid] for xm in exit_grid}
        df_mat2 = pd.DataFrame(mat2, index=[f"Senior {lv:.2f}x" for lv in lev_grid])
        st.plotly_chart(heat(df_mat2), **_STRETCH)

    st.markdown("**Revenue growth (rows) × EBITDA margin (columns)**")
    g_grid = [round(eff_growth * 100 + d, 1) for d in [-4.0, -2.0, 0.0, 2.0, 4.0]]
    m_grid = [round(max(eff_margin * 100 + d, 2.0), 1) for d in [-4.0, -2.0, 0.0, 2.0, 4.0]]
    mat3 = {f"Margin {mg:.1f}%": [compute_lbo(entry_mult, eff_exit_mult, hold_years, senior_x, sub_x, gr / 100.0, mg / 100.0)["irr"] for gr in g_grid] for mg in m_grid}
    df_mat3 = pd.DataFrame(mat3, index=[f"Growth {gr:+.1f}%" for gr in g_grid])
    st.plotly_chart(heat(df_mat3), **_STRETCH)

    st.markdown("**IRR vs. entry price** — how much headroom do you have?")
    ent_range = np.arange(max(3.0, entry_mult - 5), entry_mult + 5.01, 0.5)
    irr_curve = [compute_lbo(float(e), eff_exit_mult, hold_years, senior_x, sub_x, eff_growth, eff_margin)["irr"] for e in ent_range]
    fig_curve = go.Figure()
    fig_curve.add_trace(go.Scatter(x=ent_range, y=irr_curve, mode="lines+markers", line=dict(color=BLUE, width=3), name="IRR",
                                   fill="tozeroy", fillcolor="rgba(83,103,255,.08)", hovertemplate="Entry %{x:.1f}x<br><b>IRR %{y:.1f}%</b><extra></extra>"))
    fig_curve.add_hline(y=target_hurdle_irr, line=dict(color=RED, dash="dash"), annotation_text=f"Hurdle {target_hurdle_irr:.0f}%")
    fig_curve.add_vline(x=entry_mult, line=dict(color=GREEN, dash="dot"), annotation_text="Current")
    fig_curve.update_layout(xaxis_title="Entry EV/EBITDA (x)", yaxis_title="IRR (%)")
    style_fig(fig_curve, 330, legend_top=False)
    st.plotly_chart(fig_curve, **_STRETCH)

# === SCENARIOS ===
with tab_scen:
    st.subheader("Downside vs base vs upside")
    scen_specs = [("Downside", -2.5, -1.5, -1.0), ("Base", 0.0, 0.0, 0.0), ("Upside", 2.5, 1.5, 1.0)]
    scen_table = []
    for label, gd, md, xd in scen_specs:
        g_s = (rev_growth + gd) / 100.0
        m_s = max((ebitda_margin + md) / 100.0, 0.01)
        x_s = max(exit_mult + xd, 2.0)
        out = compute_lbo(entry_mult, x_s, hold_years, senior_x, sub_x, g_s, m_s)
        scen_table.append({
            "Scenario": label, "Rev growth": f"{g_s*100:.1f}%", "EBITDA margin": f"{m_s*100:.1f}%", "Exit multiple": f"{x_s:.1f}x",
            f"Exit EBITDA ({curr_sym}M)": out["exit_ebitda"], f"Exit EV ({curr_sym}M)": out["exit_ev"],
            f"Exit equity ({curr_sym}M)": out["exit_equity"], "MOIC": out["moic"], "IRR (%)": out["irr"],
        })
    df_scen = pd.DataFrame(scen_table)
    st.dataframe(
        df_scen.style.format({
            f"Exit EBITDA ({curr_sym}M)": "{:,.1f}", f"Exit EV ({curr_sym}M)": "{:,.1f}", f"Exit equity ({curr_sym}M)": "{:,.1f}",
            "MOIC": "{:.2f}x", "IRR (%)": "{:.1f}%",
        }),
        hide_index=True, **_STRETCH,
    )

    sc1, sc2 = st.columns(2, gap="large")
    with sc1:
        st.markdown("**IRR by scenario**")
        fig_sc = go.Figure(
            go.Bar(
                x=df_scen["Scenario"], y=df_scen["IRR (%)"],
                marker_color=[RED, BLUE, GREEN],
                text=[f"{v:.1f}%" for v in df_scen["IRR (%)"]], textposition="outside",
                hovertemplate="%{x}<br><b>IRR %{y:.1f}%</b><extra></extra>",
            )
        )
        fig_sc.add_hline(y=target_hurdle_irr, line=dict(color=INK, dash="dash"), annotation_text="Hurdle")
        fig_sc.update_layout(yaxis=dict(title="IRR (%)", range=[min(0, df_scen["IRR (%)"].min() * 1.2), max(df_scen["IRR (%)"].max() * 1.25, target_hurdle_irr * 1.3)]))
        style_fig(fig_sc, 340, legend_top=False)
        st.plotly_chart(fig_sc, **_STRETCH)
    with sc2:
        st.markdown("**Returns by exit year** (sell earlier or later?)")
        yrs = list(range(3, 8))
        by_year = [compute_lbo(entry_mult, eff_exit_mult, y, senior_x, sub_x, eff_growth, eff_margin) for y in yrs]
        fig_yr = make_subplots(specs=[[{"secondary_y": True}]])
        fig_yr.add_trace(go.Bar(x=[f"Year {y}" for y in yrs], y=[r["moic"] for r in by_year], name="MOIC (x)",
                                marker_color=["#BFC5FF" if y != hold_years else BLUE for y in yrs],
                                hovertemplate="%{x}<br>MOIC %{y:.2f}x<extra></extra>"), secondary_y=False)
        fig_yr.add_trace(go.Scatter(x=[f"Year {y}" for y in yrs], y=[r["irr"] for r in by_year], name="IRR (%)", mode="lines+markers",
                                    line=dict(color=GREEN, width=3), hovertemplate="%{x}<br>IRR %{y:.1f}%<extra></extra>"), secondary_y=True)
        fig_yr.update_yaxes(title_text="MOIC (x)", secondary_y=False)
        fig_yr.update_yaxes(title_text="IRR (%)", secondary_y=True, showgrid=False)
        style_fig(fig_yr, 340)
        st.plotly_chart(fig_yr, **_STRETCH)

# === MONTE CARLO ===
with tab_mc:
    st.subheader("Monte Carlo risk simulation")
    st.caption("Stress-test the deal: growth, margin and exit multiple are drawn from normal distributions around your current assumptions.")
    mc1, mc2, mc3, mc4 = st.columns(4)
    n_sims = mc1.slider("Simulations", 100, 1500, 500, 100)
    g_sd = mc2.slider("Growth volatility (± pts)", 0.5, 8.0, 2.5, 0.5)
    m_sd = mc3.slider("Margin volatility (± pts)", 0.5, 6.0, 1.5, 0.5)
    x_sd = mc4.slider("Exit multiple volatility (± x)", 0.25, 3.0, 1.0, 0.25)

    mc_sig = (active_ticker, round(entry_mult, 2), round(eff_exit_mult, 2), hold_years, senior_x, sub_x,
              round(eff_growth, 4), round(eff_margin, 4), n_sims, g_sd, m_sd, x_sd, ltm_ebitda, ltm_rev)

    if st.button("▶ Run simulation", type="primary"):
        rng = np.random.default_rng(42)
        gs = rng.normal(eff_growth, g_sd / 100.0, n_sims)
        ms = np.clip(rng.normal(eff_margin, m_sd / 100.0, n_sims), 0.01, None)
        xs = np.clip(rng.normal(eff_exit_mult, x_sd, n_sims), 2.0, None)
        prog = st.progress(0, text="Running simulations...")
        recs = []
        for i in range(n_sims):
            o = compute_lbo(entry_mult, float(xs[i]), hold_years, senior_x, sub_x, float(gs[i]), float(ms[i]))
            recs.append((o["irr"], o["moic"], gs[i] * 100, ms[i] * 100, xs[i]))
            if i % 50 == 0:
                prog.progress(i / n_sims, text=f"Running simulations... {i}/{n_sims}")
        prog.empty()
        st.session_state["mc_df"] = pd.DataFrame(recs, columns=["IRR", "MOIC", "Growth", "Margin", "Exit"])
        st.session_state["mc_sig"] = mc_sig
        st.toast("Simulation complete", icon="🎲")

    if "mc_df" in st.session_state:
        if st.session_state.get("mc_sig") != mc_sig:
            st.warning("Inputs have changed since this run. Press **Run simulation** to refresh.")
        mdf = st.session_state["mc_df"]
        p_hurdle = (mdf["IRR"] >= target_hurdle_irr).mean() * 100
        p_loss = (mdf["MOIC"] < 1.0).mean() * 100
        q5, q50, q95 = mdf["IRR"].quantile([0.05, 0.5, 0.95])
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Chance of beating hurdle", f"{p_hurdle:.0f}%", f"hurdle {target_hurdle_irr:.0f}%", delta_color="off")
        k2.metric("Median IRR", f"{q50:.1f}%", f"{q50 - target_hurdle_irr:+.1f} pts vs hurdle")
        k3.metric("5th – 95th percentile", f"{q5:.0f}% → {q95:.0f}%", delta_color="off", delta="range of outcomes")
        k4.metric("Chance of losing money", f"{p_loss:.1f}%", "MOIC below 1.0x", delta_color="inverse" if p_loss > 0 else "off")

        h1, h2 = st.columns(2, gap="large")
        with h1:
            fig_h = go.Figure(go.Histogram(x=mdf["IRR"], nbinsx=40, marker=dict(color=BLUE, line=dict(color="#FFFFFF", width=1)),
                                           hovertemplate="IRR %{x:.1f}%<br>%{y} runs<extra></extra>"))
            fig_h.add_vline(x=target_hurdle_irr, line=dict(color=RED, dash="dash"), annotation_text="Hurdle")
            fig_h.add_vline(x=q50, line=dict(color=GREEN, width=2), annotation_text="Median", annotation_position="top left")
            fig_h.update_layout(xaxis_title="IRR (%)", yaxis_title="Runs", bargap=0.03)
            style_fig(fig_h, 360, legend_top=False)
            st.plotly_chart(fig_h, **_STRETCH)
        with h2:
            fig_s = go.Figure(go.Scatter(
                x=mdf["Exit"], y=mdf["IRR"], mode="markers",
                marker=dict(size=6, opacity=0.6, color=[GREEN if v >= target_hurdle_irr else RED for v in mdf["IRR"]]),
                hovertemplate="Exit %{x:.1f}x<br>IRR %{y:.1f}%<extra></extra>",
            ))
            fig_s.add_hline(y=target_hurdle_irr, line=dict(color=INK, dash="dash"))
            fig_s.update_layout(xaxis_title="Exit multiple (x)", yaxis_title="IRR (%)")
            style_fig(fig_s, 360, legend_top=False)
            st.plotly_chart(fig_s, **_STRETCH)
    else:
        st.info("Set the volatility sliders and press **Run simulation** to see the distribution of returns.")

# === COMPANY & CHART ===
with tab_comp:
    st.subheader(f"Market intelligence · {target_name}")
    if lp["has_live_price"]:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Share price", f"{curr_sym}{lp['price']:,.2f}", f"{lp['day_chg_pct']:+.2f}% today")
        k2.metric("Market cap", f"{curr_sym}{lp['mkt_cap_m']:,.0f}M")
        k3.metric("Enterprise value", f"{curr_sym}{lp['live_ev_m']:,.0f}M")
        k4.metric("Public EV / EBITDA", f"{lp['trading_ev_ebitda']:.1f}x" if lp["trading_ev_ebitda"] else "N/A")

        cc1, cc2, cc3, cc4 = st.columns([2.2, 1.2, 1, 1])
        period_label = cc1.radio("Range", ["1M", "3M", "6M", "1Y", "5Y"], index=3, horizontal=True)
        chart_type = cc2.radio("Chart", ["Line", "Candles"], horizontal=True)
        show_ma = cc3.toggle("Moving avgs", value=True)
        show_vol = cc4.toggle("Volume", value=True)
        period_map = {"1M": "1mo", "3M": "3mo", "6M": "6mo", "1Y": "1y", "5Y": "5y"}
        hdf = load_history(lp["symbol"], period_map[period_label], curr_code)

        if not hdf.empty:
            first_c, last_c = float(hdf["Close"].iloc[0]), float(hdf["Close"].iloc[-1])
            up_col = GREEN if last_c >= first_c else RED
            fig_px = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.76, 0.24], vertical_spacing=0.03)
            if chart_type == "Candles":
                fig_px.add_trace(go.Candlestick(x=hdf.index, open=hdf["Open"], high=hdf["High"], low=hdf["Low"], close=hdf["Close"],
                                                increasing_line_color=GREEN, decreasing_line_color=RED, name="Price"), row=1, col=1)
            else:
                fig_px.add_trace(go.Scatter(x=hdf.index, y=hdf["Close"], name="Close", line=dict(color=up_col, width=2.4),
                                            fill="tozeroy", fillcolor="rgba(0,179,134,.08)" if up_col == GREEN else "rgba(235,91,60,.08)"), row=1, col=1)
                fig_px.update_yaxes(range=[hdf["Close"].min() * 0.97, hdf["Close"].max() * 1.02], row=1, col=1)
            if show_ma:
                if len(hdf) >= 20:
                    fig_px.add_trace(go.Scatter(x=hdf.index, y=hdf["Close"].rolling(20).mean(), name="SMA 20", line=dict(color=AMBER, width=1.4)), row=1, col=1)
                if len(hdf) >= 50:
                    fig_px.add_trace(go.Scatter(x=hdf.index, y=hdf["Close"].rolling(50).mean(), name="SMA 50", line=dict(color=BLUE, width=1.4)), row=1, col=1)
            if show_vol and "Volume" in hdf:
                vcols = [GREEN if c >= o else RED for c, o in zip(hdf["Close"], hdf["Open"])]
                fig_px.add_trace(go.Bar(x=hdf.index, y=hdf["Volume"], marker_color=vcols, opacity=0.55, name="Volume"), row=2, col=1)
            fig_px.update_layout(xaxis_rangeslider_visible=False, title=dict(text=f"{lp['symbol']} · {period_label} · {last_c / first_c * 100 - 100:+.2f}%", font=dict(size=14)))
            style_fig(fig_px, 500)
            st.plotly_chart(fig_px, **_STRETCH)
        else:
            st.info("Price history is unavailable right now.")

        st.markdown(f"**Market:** {active_country} ({lp['exchange']})  ·  **Sector:** {lp['sector']}  ·  **Industry:** {lp['industry']}")
        with st.expander("Business description"):
            st.write(lp["summary"])
    else:
        st.info("No live quote for this ticker. Using baseline financials — switch to a curated company or check the ticker symbol.")

# === EXPORT ===
with tab_exp:
    st.subheader("Export model & IC memo")
    memo_text = f"""# INVESTMENT COMMITTEE DEAL SUMMARY: {target_name.upper()} ({active_ticker})
- **Market:** {active_country} ({country_cfg['exchange']}) | **Currency:** {curr_code} | **Scenario:** {scenario_choice} | **Hold:** {hold_years} years
- **Entry valuation:** {curr_sym}{res['purchase_ev']:,.1f}M ({entry_mult:.1f}x LTM EBITDA of {curr_sym}{ltm_ebitda:,.1f}M)
- **Exit valuation:** {curr_sym}{res['exit_ev']:,.1f}M ({eff_exit_mult:.1f}x year-{hold_years} EBITDA of {curr_sym}{res['exit_ebitda']:,.1f}M)

## CAPITALISATION & RETURNS
- **Sponsor equity cheque:** {curr_sym}{res['sponsor_equity']:,.1f}M ({(res['sponsor_equity']/res['total_sources'])*100:.1f}% of sources)
- **Acquisition debt:** {curr_sym}{res['total_new_debt']:,.1f}M ({senior_x + sub_x:.2f}x EBITDA @ {senior_rate:.2f}% senior / {sub_rate:.2f}% sub)
- **Exit equity proceeds:** {curr_sym}{res['exit_equity']:,.1f}M
- **Projected returns:** **{res['irr']:.1f}% IRR** | **{res['moic']:.2f}x MOIC** (hurdle {target_hurdle_irr:.0f}%)

## VALUE CREATION BRIDGE
- EBITDA growth: {curr_sym}{res['attr_ebitda']:+,.1f}M
- Multiple expansion: {curr_sym}{res['attr_multiple']:+,.1f}M
- Debt paydown & cash generation: {curr_sym}{res['attr_debt_cash']:+,.1f}M
- Transaction & financing fees: {curr_sym}{res['attr_fees']:+,.1f}M
"""
    st.text_area("Generated IC deal memo", value=memo_text, height=300)
    e1, e2, e3, e4 = st.columns(4)
    with e1:
        xlsx_bytes = build_xlsx()
        if xlsx_bytes:
            st.download_button("⬇ Excel model (.xlsx)", data=xlsx_bytes, file_name=f"{active_ticker}_lbo_model.xlsx",
                               mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", **_STRETCH)
        else:
            st.caption("Add `openpyxl` to requirements.txt to enable Excel export.")
    with e2:
        st.download_button("⬇ Schedule (.csv)", data=df_model.to_csv(index=False).encode("utf-8"),
                           file_name=f"{active_ticker}_lbo_schedule.csv", mime="text/csv", **_STRETCH)
    with e3:
        st.download_button("⬇ Sensitivity (.csv)", data=df_mat1.to_csv().encode("utf-8"),
                           file_name=f"{active_ticker}_irr_sensitivity.csv", mime="text/csv", **_STRETCH)
    with e4:
        st.download_button("⬇ IC memo (.md)", data=memo_text.encode("utf-8"),
                           file_name=f"{active_ticker}_ic_memo.md", mime="text/markdown", **_STRETCH)

st.caption("LeverageLabs is an educational modelling tool. Market data via Yahoo Finance may be delayed; not investment advice.")
