import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# -----------------------------------------------------------------------------
# 1. PAGE CONFIG & CUSTOM OBSIDIAN / ROYAL PURPLE THEME
# -----------------------------------------------------------------------------
st.set_page_config(
    page_title="LeverageLabs · Global PE & LBO Terminal",
    page_icon="🟣",
    layout="wide",
    initial_sidebar_state="expanded",
)

CUSTOM_CSS = """
<style>
    /* Main Pitch-Black & Deep-Violet Canvas */
    .stApp {
        background: radial-gradient(circle at 12% 8%, #190E30 0%, #08070E 48%, #040307 100%);
        color: #F3F0FF;
    }

    /* Sidebar Styling */
    section[data-testid="stSidebar"] {
        background-color: #0A0812 !important;
        border-right: 1px solid rgba(168, 85, 247, 0.25);
    }
    section[data-testid="stSidebar"] .stMarkdown h1,
    section[data-testid="stSidebar"] .stMarkdown h2,
    section[data-testid="stSidebar"] .stMarkdown h3 {
        color: #E9D5FF !important;
    }

    header[data-testid="stHeader"] {
        background: rgba(8, 7, 14, 0.72) !important;
        backdrop-filter: blur(10px);
    }

    /* Glassmorphism Metric Cards */
    div[data-testid="stMetric"] {
        background: linear-gradient(145deg, rgba(25, 16, 46, 0.88), rgba(11, 9, 19, 0.96));
        border: 1px solid rgba(168, 85, 247, 0.32);
        border-radius: 12px;
        padding: 14px 18px;
        box-shadow: 0 4px 24px rgba(139, 92, 246, 0.12);
        transition: transform 0.15s ease, border-color 0.15s ease;
    }
    div[data-testid="stMetric"]:hover {
        border-color: #A855F7;
        transform: translateY(-2px);
    }
    div[data-testid="stMetricLabel"] {
        color: #A78BFA !important;
        font-size: 0.78rem !important;
        font-weight: 600 !important;
        letter-spacing: 0.05em;
        text-transform: uppercase;
    }
    div[data-testid="stMetricValue"] {
        color: #FFFFFF !important;
        font-size: 1.72rem !important;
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
        background: linear-gradient(180deg, rgba(168, 85, 247, 0.0) 0%, rgba(168, 85, 247, 0.15) 100%) !important;
    }

    /* Expanders & Containers */
    details {
        background-color: rgba(17, 13, 31, 0.80) !important;
        border: 1px solid rgba(168, 85, 247, 0.25) !important;
        border-radius: 10px !important;
    }
    summary {
        color: #E9D5FF !important;
        font-weight: 600 !important;
    }

    /* Inputs & Selects */
    div[data-baseweb="input"] > div,
    div[data-baseweb="select"] > div {
        background-color: #130F22 !important;
        border-color: rgba(168, 85, 247, 0.34) !important;
        color: #F3F0FF !important;
        border-radius: 8px !important;
    }

    /* Tables / Dataframes */
    div[data-testid="stDataFrame"] {
        border: 1px solid rgba(168, 85, 247, 0.28);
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
        padding: 0.45rem 1rem !important;
        box-shadow: 0 0 14px rgba(147, 51, 234, 0.32);
    }
    .stButton > button:hover, .stDownloadButton > button:hover {
        background: linear-gradient(90deg, #9333EA 0%, #A855F7 100%) !important;
        box-shadow: 0 0 22px rgba(168, 85, 247, 0.58);
    }

    /* Macro Index Ribbon & Badges */
    .macro-ribbon {
        background: linear-gradient(90deg, rgba(20, 14, 38, 0.94), rgba(11, 9, 20, 0.96));
        border: 1px solid rgba(168, 85, 247, 0.30);
        border-radius: 10px;
        padding: 10px 16px;
        margin-bottom: 14px;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        gap: 12px;
    }
    .macro-cell {
        font-size: 0.82rem;
        color: #CBD5E1;
    }
    .macro-title {
        color: #A78BFA;
        font-weight: 700;
        margin-right: 4px;
    }
    .deal-badge {
        display: inline-block;
        padding: 4px 12px;
        border-radius: 999px;
        background: rgba(168, 85, 247, 0.16);
        border: 1px solid rgba(168, 85, 247, 0.42);
        color: #D8B4FE;
        font-size: 0.76rem;
        font-weight: 600;
        letter-spacing: 0.04em;
        margin-right: 6px;
        margin-bottom: 10px;
    }
    .live-dot {
        display: inline-block;
        width: 8px;
        height: 8px;
        background-color: #10B981;
        border-radius: 50%;
        margin-right: 6px;
        box-shadow: 0 0 8px #10B981;
    }
    .ticker-strip {
        background: linear-gradient(90deg, rgba(26, 17, 48, 0.92), rgba(14, 11, 26, 0.96));
        border: 1px solid rgba(168, 85, 247, 0.38);
        border-radius: 12px;
        padding: 12px 18px;
        margin-bottom: 16px;
        display: flex;
        flex-wrap: wrap;
        justify-content: space-between;
        align-items: center;
        gap: 14px;
    }
    .desk-note {
        background: rgba(24, 16, 44, 0.78);
        border-left: 3px solid #A855F7;
        border-radius: 0 10px 10px 0;
        padding: 12px 16px;
        margin-top: 8px;
        font-size: 0.88rem;
        color: #E2E8F0;
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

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
# 5. TOP GLOBAL MACRO RIBBON & INTERACTIVE CONTINENT / COUNTRY MAP EXPLORER
# -----------------------------------------------------------------------------
macro_data = load_macro_indices()
if macro_data:
    cells_html = "".join([
        f'<div class="macro-cell"><span class="macro-title">{m["name"]}</span> '
        f'<strong>{m["price"]:,.0f}</strong> '
        f'<span style="color:{"#10B981" if m["chg"] >= 0 else "#F43F5E"};font-weight:700;">({m["chg"]:+.2f}%)</span></div>'
        for m in macro_data
    ])
    st.markdown(f'<div class="macro-ribbon">{cells_html}</div>', unsafe_allow_html=True)

with st.expander("🌍 Interactive Global Market Map & Curated Company Selector (Click Country on Map or Select Below)", expanded=True):
    # Continent Filter Row
    cont_cols = st.columns(len(CONTINENTS))
    for i, cont in enumerate(CONTINENTS):
        is_active = st.session_state.selected_continent == cont
        label = f"🟣 {cont}" if is_active else cont
        if cont_cols[i].button(label, key=f"cont_btn_{cont}", use_container_width=True):
            st.session_state.selected_continent = cont
            valid_countries = [
                k for k, v in GLOBAL_MARKETS.items()
                if cont == "All Continents" or v["continent"] == cont
            ]
            if st.session_state.selected_country not in valid_countries and valid_countries:
                new_c = valid_countries[0]
                st.session_state.selected_country = new_c
                st.session_state.selected_ticker = GLOBAL_MARKETS[new_c]["companies"][0]["ticker"]
            st.rerun()

    map_col, list_col = st.columns([1.25, 1.05], gap="large")

    with map_col:
        # Build Interactive Obsidian & Royal Purple World Map
        filtered_countries = {
            k: v for k, v in GLOBAL_MARKETS.items()
            if st.session_state.selected_continent == "All Continents"
            or v["continent"] == st.session_state.selected_continent
        }

        iso_list = []
        z_vals = []
        hover_texts = []
        for c_name, c_info in filtered_countries.items():
            iso_list.append(c_info["iso3"])
            # Highlight selected country brighter than peer active countries
            z_vals.append(100 if c_name == st.session_state.selected_country else 45)
            hover_texts.append(
                f"<b>{c_name}</b> ({c_info['exchange']})<br>"
                f"Currency: {c_info['currency']} ({c_info['curr_sym']}) | Corp Tax: {c_info['tax_rate']:.1f}%<br>"
                f"Benchmark Senior Debt: {c_info['senior_rate']:.2f}% | Typical Lev: {c_info['typical_lev']:.1f}x<br>"
                f"Curated Targets: {len(c_info['companies'])} companies<br>"
                f"<i>Click to select {c_name}</i>"
            )

        fig_map = go.Figure(
            go.Choropleth(
                locations=iso_list,
                z=z_vals,
                locationmode="ISO-3",
                text=hover_texts,
                hoverinfo="text",
                colorscale=[
                    [0.0, "#6D28D9"],
                    [0.5, "#7E22CE"],
                    [1.0, "#D946EF"],
                ],
                zmin=0,
                zmax=100,
                showscale=False,
                marker_line_color="#E9D5FF",
                marker_line_width=1.0,
            )
        )

        # Zoom map subtly if a specific continent is selected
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
            showcoastlines=True,
            coastlinecolor="#4C1D95",
            showland=True,
            landcolor="#140E24",
            showocean=True,
            oceancolor="#07050D",
            showcountries=True,
            countrycolor="#2E1065",
            projection_type="natural earth",
        )
        fig_map.update_layout(
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            margin=dict(l=0, r=0, t=5, b=0),
            height=340,
            clickmode="event+select",
        )

        try:
            map_event = st.plotly_chart(
                fig_map,
                use_container_width=True,
                on_select="rerun",
                selection_mode="points",
                key="global_market_map",
            )
            pts = map_event.get("selection", {}).get("points", []) if isinstance(map_event, dict) else []
            if pts:
                clicked_iso = pts[0].get("location")
                if clicked_iso in ISO_TO_COUNTRY:
                    clicked_country = ISO_TO_COUNTRY[clicked_iso]
                    if clicked_country != st.session_state.selected_country:
                        st.session_state.selected_country = clicked_country
                        st.session_state.selected_ticker = GLOBAL_MARKETS[clicked_country]["companies"][0]["ticker"]
                        st.rerun()
        except TypeError:
            st.plotly_chart(fig_map, use_container_width=True)

    with list_col:
        country_options = list(filtered_countries.keys())
        curr_idx = country_options.index(st.session_state.selected_country) if st.session_state.selected_country in country_options else 0

        chosen_country = st.selectbox(
            "Select Country / Stock Exchange",
            country_options,
            index=curr_idx,
            format_func=lambda c: f"{c} — {GLOBAL_MARKETS[c]['exchange']} ({GLOBAL_MARKETS[c]['currency']})",
        )
        if chosen_country != st.session_state.selected_country:
            st.session_state.selected_country = chosen_country
            st.session_state.selected_ticker = GLOBAL_MARKETS[chosen_country]["companies"][0]["ticker"]
            st.rerun()

        c_meta = GLOBAL_MARKETS[st.session_state.selected_country]

        # Sector Filter + Curated Company Dropdown
        all_country_cos = c_meta["companies"]
        sectors = ["All Sectors"] + sorted(list(set(c["sector"] for c in all_country_cos)))
        chosen_sector = st.selectbox("Filter by Sector", sectors, index=0)

        filtered_cos = [
            c for c in all_country_cos
            if chosen_sector == "All Sectors" or c["sector"] == chosen_sector
        ]
        if not filtered_cos:
            filtered_cos = all_country_cos

        co_tickers = [c["ticker"] for c in filtered_cos]
        tk_idx = co_tickers.index(st.session_state.selected_ticker) if st.session_state.selected_ticker in co_tickers else 0

        chosen_tk = st.selectbox(
            f"Select Target Company ({len(filtered_cos)} available in {st.session_state.selected_country})",
            co_tickers,
            index=tk_idx,
            format_func=lambda t: next(
                (f"{c['name']} ({c['ticker']}) · {c['sector']}" for c in filtered_cos if c["ticker"] == t),
                t,
            ),
        )
        if chosen_tk != st.session_state.selected_ticker:
            st.session_state.selected_ticker = chosen_tk
            st.rerun()

        st.markdown(
            f'<div class="desk-note"><strong>🏛️ {st.session_state.selected_country} Capital Markets Desk:</strong> '
            f'{c_meta["desk_note"]}</div>',
            unsafe_allow_html=True,
        )

# -----------------------------------------------------------------------------
# 6. LOAD LIVE DATA FOR SELECTED TARGET & SIDEBAR LBO CONTROLS
# -----------------------------------------------------------------------------
active_country = st.session_state.selected_country
active_ticker = st.session_state.selected_ticker
country_cfg = GLOBAL_MARKETS[active_country]
curr_sym = country_cfg["curr_sym"]
curr_code = country_cfg["currency"]

with st.sidebar:
    st.markdown("## 🟣 LBO Automator")
    st.caption(f"{active_country} · {country_cfg['exchange']}")

    c_mode, c_ref = st.columns([2.2, 1])
    with c_mode:
        data_mode = st.radio("Data source", ["Live market", "Manual override"], horizontal=True)
    with c_ref:
        if st.button("↻ Sync", help="Refresh live market quotes & filings"):
            st.cache_data.clear()
            st.rerun()

    auto_local_rates = st.toggle(
        "Auto-calibrate local debt & tax rates",
        value=True,
        help="Automatically sets Senior/Sub interest rates, leverage, and corporate tax rate to the selected country's market benchmark.",
    )

    with st.spinner(f"Loading live financials for {active_ticker}..."):
        live_payload = load_live_company(active_ticker, active_country)

    if data_mode == "Live market":
        if live_payload["has_live_price"] and live_payload["has_financials"]:
            st.success(f"LIVE: **{live_payload['name']}** ({live_payload['symbol']})")
        elif live_payload["has_live_price"]:
            st.info(f"Live price connected for **{live_payload['symbol']}**.")
        else:
            st.warning(f"Using baseline figures for {active_ticker}.")

    scenario_choice = st.selectbox("Operating Scenario", ["Base", "Upside", "Downside"], index=0)
    target_hurdle_irr = st.number_input("Sponsor Hurdle IRR (%)", min_value=5.0, max_value=45.0, value=20.0, step=1.0)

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

    with st.expander(f"Company financials ({curr_sym} millions)", expanded=True):
        target_name = st.text_input("Target Name", value=def_name)
        c1, c2 = st.columns(2)
        with c1:
            ltm_rev = st.number_input("LTM Revenue", min_value=0.1, value=float(def_rev), step=50.0)
            da_pct = st.number_input("D&A % rev", min_value=0.0, max_value=40.0, value=float(def_da), step=0.5)
            nwc_pct = st.number_input("NWC % of Δrev", min_value=-20.0, max_value=50.0, value=10.0, step=1.0)
            cash_bs = st.number_input("Cash", min_value=0.0, value=float(def_cash), step=10.0)
        with c2:
            ltm_ebitda = st.number_input("LTM EBITDA", min_value=0.1, value=float(def_ebitda), step=10.0)
            capex_pct = st.number_input("Capex % rev", min_value=0.0, max_value=40.0, value=float(def_capex), step=0.5)
            tax_rate = st.number_input("Corp Tax %", min_value=0.0, max_value=50.0, value=def_tax, step=0.5)
            existing_debt = st.number_input("Existing debt", min_value=0.0, value=float(def_debt), step=10.0)

    with st.expander("Valuation & Hold Period", expanded=True):
        entry_mult = st.slider("Entry EV / EBITDA (x)", 3.0, 28.0, default_entry, 0.5)
        exit_mult = st.slider("Exit EV / EBITDA (x)", 3.0, 28.0, default_entry, 0.5)
        hold_years = st.slider("Hold Period (Years)", 3, 7, 5, 1)
        tx_fee_pct = st.slider("Transaction Fees (% EV)", 0.0, 5.0, 2.0, 0.25)
        fin_fee_pct = st.slider("Financing Fees (% Debt)", 0.0, 5.0, 2.0, 0.25)
        min_cash = st.number_input(f"Minimum Cash ({curr_sym}M)", min_value=0.0, value=round(ltm_rev * 0.02, 1), step=5.0)

    with st.expander("Debt Tranches & Cash Sweep", expanded=False):
        senior_x = st.slider("Senior Term Loan (x EBITDA)", 0.0, 6.5, def_sr_lev, 0.25)
        senior_rate = st.slider("Senior Interest Rate (%)", 1.0, 18.0, def_sr_rate, 0.25)
        senior_amort = st.slider("Senior Mandatory Amort (%/yr)", 0.0, 20.0, 5.0, 1.0)
        sub_x = st.slider("Subordinated Notes (x EBITDA)", 0.0, 4.0, def_sub_lev, 0.25)
        sub_rate = st.slider("Subordinated Interest Rate (%)", 3.0, 22.0, def_sub_rate, 0.25)
        cash_sweep = st.slider("Excess FCF Cash Sweep (%)", 0.0, 100.0, 80.0, 5.0)

    with st.expander("Operating Growth & Margins", expanded=False):
        base_margin_default = round((ltm_ebitda / ltm_rev) * 100, 1) if ltm_rev > 0 else 20.0
        rev_growth = st.slider("Annual Revenue Growth (%)", -5.0, 30.0, 6.5, 0.5)
        ebitda_margin = st.slider("Target EBITDA Margin (%)", 2.0, 70.0, float(min(max(base_margin_default, 2.0), 70.0)), 0.5)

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
# 8. TARGET DEAL HEADER, LIVE TICKER STRIP & KPI RIBBON
# -----------------------------------------------------------------------------
st.markdown(f"# {target_name} · LBO")

if live_payload["has_live_price"]:
    chg_color = "#10B981" if live_payload["day_chg_pct"] >= 0 else "#F43F5E"
    tr_ev_eb = f"{live_payload['trading_ev_ebitda']:.1f}x" if live_payload["trading_ev_ebitda"] else "N/A"
    prem_disc = ""
    if live_payload["trading_ev_ebitda"] and live_payload["trading_ev_ebitda"] > 0:
        diff_pct = ((entry_mult / live_payload["trading_ev_ebitda"]) - 1.0) * 100.0
        prem_disc = f" ({diff_pct:+.0f}% vs LBO Entry)"

    st.markdown(
        f"""
        <div class="ticker-strip">
            <div style="font-size:0.88rem;"><span class="live-dot"></span><strong>{live_payload['symbol']}</strong> · {active_country} ({live_payload['exchange']})</div>
            <div style="font-size:0.88rem;color:#CBD5E1;">Live Price: <strong style="color:#FFF;font-size:1rem;">{curr_sym}{live_payload['price']:,.2f}</strong> <span style="color:{chg_color};font-weight:700;">({live_payload['day_chg_pct']:+.2f}%)</span></div>
            <div style="font-size:0.88rem;color:#CBD5E1;">52W Range: <strong style="color:#FFF;">{curr_sym}{live_payload['low_52']:,.2f} – {curr_sym}{live_payload['high_52']:,.2f}</strong></div>
            <div style="font-size:0.88rem;color:#CBD5E1;">Market Cap: <strong style="color:#FFF;">{curr_sym}{live_payload['mkt_cap_m']:,.0f}M</strong></div>
            <div style="font-size:0.88rem;color:#CBD5E1;">Live EV: <strong style="color:#FFF;">{curr_sym}{live_payload['live_ev_m']:,.0f}M</strong></div>
            <div style="font-size:0.88rem;color:#CBD5E1;">Public EV/EBITDA: <strong style="color:#FFF;">{tr_ev_eb}</strong><span style="color:#C084FC;font-size:0.8rem;">{prem_disc}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

st.markdown(
    f'<span class="deal-badge">{active_country.upper()} · {curr_code} ({curr_sym}M)</span>'
    f'<span class="deal-badge">SECTOR: {live_payload["sector"].upper()}</span>'
    f'<span class="deal-badge">SCENARIO: {scenario_choice.upper()}</span>'
    f'<span class="deal-badge">{hold_years}-YEAR HOLD</span>'
    f'<span class="deal-badge">SENIOR DEBT: {senior_rate:.2f}% | TAX: {tax_rate:.1f}%</span>',
    unsafe_allow_html=True,
)

irr_spread = res["irr"] - target_hurdle_irr
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("IRR", f"{res['irr']:.1f}%", f"{irr_spread:+.1f} pts vs {target_hurdle_irr:.0f}% target")
m2.metric("MOIC", f"{res['moic']:.2f}x", f"{curr_sym}{res['exit_equity'] - res['sponsor_equity']:,.0f}M net gain")
m3.metric("Sponsor equity", f"{curr_sym}{res['sponsor_equity']:,.0f}M", f"{(res['sponsor_equity']/res['total_sources'])*100:.1f}% of cap")
m4.metric("Entry / Exit EV", f"{entry_mult:.1f}x → {eff_exit_mult:.1f}x", f"{curr_sym}{res['purchase_ev']:,.0f}M → {curr_sym}{res['exit_ev']:,.0f}M")
m5.metric("Exit equity", f"{curr_sym}{res['exit_equity']:,.0f}M", f"Net debt: {curr_sym}{res['end_debt'] - res['end_cash']:,.0f}M")

st.markdown("<br>", unsafe_allow_html=True)

# -----------------------------------------------------------------------------
# 9. SEVEN INTERACTIVE TABS
# -----------------------------------------------------------------------------
tab_over, tab_board, tab_op, tab_sens, tab_scen, tab_comp, tab_exp = st.tabs([
    "Overview",
    f"{active_country} Market Board",
    "Operating model & debt",
    "Sensitivities",
    "Scenarios",
    "Company & Chart",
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
        df_su = pd.DataFrame(su_rows, columns=["Side", "Item", f"Amount ({curr_sym}M)", "% of total"])
        st.dataframe(
            df_su.style.format({f"Amount ({curr_sym}M)": "{:,.1f}", "% of total": "{:.1f}%"}),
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
                textfont=dict(color="#F3F0FF", size=12),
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
                title=f"{curr_sym} Millions",
            ),
            xaxis=dict(gridcolor="rgba(0,0,0,0)"),
            showlegend=False,
        )
        st.plotly_chart(fig_wf, use_container_width=True)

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

# === TAB 2: LIVE COUNTRY MARKET BOARD ===
with tab_board:
    st.subheader(f"Live Market Screener · {active_country} ({country_cfg['exchange']})")
    st.caption("Click any row in the table below or use the quick-load selector to immediately run an LBO on that company.")

    df_board = load_country_board(active_country)

    def color_pct(val):
        if pd.isna(val) or val == 0:
            return "color: #9CA3AF;"
        return "color: #10B981; font-weight: 700;" if val > 0 else "color: #F43F5E; font-weight: 700;"

    st.dataframe(
        df_board.style.format({
            "Live Price": f"{curr_sym}{{:,.2f}}",
            "1D %": "{:+.2f}%",
            "5D %": "{:+.2f}%",
        }).map(color_pct, subset=["1D %", "5D %"]),
        use_container_width=True,
        hide_index=True,
    )

    b_col1, b_col2 = st.columns([2, 1])
    with b_col1:
        quick_pick = st.selectbox(
            "Switch active LBO target from board",
            df_board["Ticker"].tolist(),
            index=df_board["Ticker"].tolist().index(active_ticker) if active_ticker in df_board["Ticker"].tolist() else 0,
            format_func=lambda t: f"{df_board.loc[df_board['Ticker']==t, 'Company'].values[0]} ({t})",
        )
    with b_col2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("Load Selected Target into LBO", use_container_width=True):
            st.session_state.selected_ticker = quick_pick
            st.rerun()

# === TAB 3: OPERATING MODEL & DEBT ===
with tab_op:
    st.subheader(f"Projected Income Statement, Cash Flow & Debt Schedule ({curr_sym}M)")
    disp_cols = [
        "Year", "Revenue", "EBITDA", "EBIT", "Interest",
        "Taxes", "Net Income", "CapEx", "Δ NWC", "Levered FCF",
        "Senior Close", "Sub Close", "Cash", "Net Debt", "Net Lev (x)"
    ]
    fmt_dict = {col: "{:,.1f}" for col in disp_cols if col not in ["Year", "Net Lev (x)"]}
    fmt_dict["Net Lev (x)"] = "{:.2f}x"

    st.dataframe(df_model[disp_cols].style.format(fmt_dict), use_container_width=True, hide_index=True)

    st.markdown("<br>", unsafe_allow_html=True)
    ch1, ch2 = st.columns(2, gap="large")

    with ch1:
        st.subheader("De-Leveraging Trajectory")
        fig_debt = go.Figure()
        fig_debt.add_trace(go.Bar(x=df_model["Year"], y=df_model["Senior Close"], name="Senior Term Loan", marker_color="#7E22CE"))
        fig_debt.add_trace(go.Bar(x=df_model["Year"], y=df_model["Sub Close"], name="Subordinated Notes", marker_color="#C084FC"))
        fig_debt.add_trace(go.Scatter(
            x=df_model["Year"], y=df_model["Net Lev (x)"], name="Net Debt / EBITDA (x)",
            yaxis="y2", mode="lines+markers", line=dict(color="#38BDF8", width=3), marker=dict(size=8),
        ))
        fig_debt.update_layout(
            barmode="stack", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(17,13,30,0.65)",
            font=dict(color="#E9D5FF"), height=360, margin=dict(l=15, r=15, t=25, b=15),
            legend=dict(orientation="h", y=1.12),
            yaxis=dict(title=f"Debt ({curr_sym}M)", gridcolor="rgba(168,85,247,0.14)"),
            yaxis2=dict(title="Leverage (x)", overlaying="y", side="right", showgrid=False),
        )
        st.plotly_chart(fig_debt, use_container_width=True)

    with ch2:
        st.subheader("Revenue, EBITDA & Levered FCF")
        fig_op = go.Figure()
        fig_op.add_trace(go.Bar(
            x=df_model["Year"], y=df_model["Revenue"], name="Revenue",
            marker_color="rgba(139, 92, 246, 0.35)", marker_line=dict(color="#8B5CF6", width=1.5),
        ))
        fig_op.add_trace(go.Scatter(x=df_model["Year"], y=df_model["EBITDA"], name="EBITDA", mode="lines+markers", line=dict(color="#C084FC", width=3)))
        fig_op.add_trace(go.Scatter(x=df_model["Year"], y=df_model["Levered FCF"], name="Levered FCF", mode="lines+markers", line=dict(color="#34D399", width=3)))
        fig_op.update_layout(
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(17,13,30,0.65)",
            font=dict(color="#E9D5FF"), height=360, margin=dict(l=15, r=15, t=25, b=15),
            legend=dict(orientation="h", y=1.12),
            yaxis=dict(title=f"{curr_sym} Millions", gridcolor="rgba(168,85,247,0.14)"),
        )
        st.plotly_chart(fig_op, use_container_width=True)

# === TAB 4: SENSITIVITIES ===
with tab_sens:
    st.subheader("Sponsor IRR Sensitivity Matrices")
    st.caption("Emerald & royal-purple cells exceed your hurdle IRR; crimson cells fall below target.")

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
    entry_grid = [round(entry_mult + d, 1) for d in [-2.0, -1.0, 0.0, 1.0, 2.0] if entry_mult + d > 1.5]
    exit_grid = [round(eff_exit_mult + d, 1) for d in [-2.0, -1.0, 0.0, 1.0, 2.0] if eff_exit_mult + d > 1.5]

    with s_col1:
        st.markdown("**1. Entry EV/EBITDA (Rows) vs. Exit EV/EBITDA (Columns)**")
        mat1 = {f"Exit {xm:.1f}x": [compute_lbo(em, xm, hold_years, senior_x, sub_x, eff_growth, eff_margin)["irr"] for em in entry_grid] for xm in exit_grid}
        df_mat1 = pd.DataFrame(mat1, index=[f"Entry {em:.1f}x" for em in entry_grid])
        st.dataframe(df_mat1.style.format("{:.1f}%").map(color_irr_matrix), use_container_width=True)

    with s_col2:
        st.markdown("**2. Senior Leverage (Rows) vs. Exit EV/EBITDA (Columns)**")
        lev_grid = sorted(list(set([round(max(senior_x + d, 0.0), 2) for d in [-1.5, -0.75, 0.0, 0.75, 1.5]])))
        mat2 = {f"Exit {xm:.1f}x": [compute_lbo(entry_mult, xm, hold_years, lv, sub_x, eff_growth, eff_margin)["irr"] for lv in lev_grid] for xm in exit_grid}
        df_mat2 = pd.DataFrame(mat2, index=[f"Senior {lv:.2f}x" for lv in lev_grid])
        st.dataframe(df_mat2.style.format("{:.1f}%").map(color_irr_matrix), use_container_width=True)

    st.markdown("<br>**3. Annual Revenue Growth (Rows) vs. Target EBITDA Margin (Columns)**", unsafe_allow_html=True)
    g_grid = [round((eff_growth * 100) + d, 1) for d in [-4.0, -2.0, 0.0, 2.0, 4.0]]
    m_grid = [round(max((eff_margin * 100) + d, 2.0), 1) for d in [-4.0, -2.0, 0.0, 2.0, 4.0]]
    mat3 = {f"Margin {mg:.1f}%": [compute_lbo(entry_mult, eff_exit_mult, hold_years, senior_x, sub_x, gr / 100.0, mg / 100.0)["irr"] for gr in g_grid] for mg in m_grid}
    df_mat3 = pd.DataFrame(mat3, index=[f"Growth {gr:+.1f}%" for gr in g_grid])
    st.dataframe(df_mat3.style.format("{:.1f}%").map(color_irr_matrix), use_container_width=True)

# === TAB 5: SCENARIOS ===
with tab_scen:
    st.subheader("Downside vs. Base vs. Upside Case Comparison")
    scen_specs = [("Downside Case", -2.5, -1.5, -1.0), ("Base Case", 0.0, 0.0, 0.0), ("Upside Case", 2.5, 1.5, 1.0)]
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
            f"Exit EBITDA ({curr_sym}M)": out["exit_ebitda"],
            f"Exit EV ({curr_sym}M)": out["exit_ev"],
            f"Exit Equity ({curr_sym}M)": out["exit_equity"],
            "MOIC": out["moic"],
            "IRR (%)": out["irr"],
        })
    df_scen = pd.DataFrame(scen_table)
    st.dataframe(
        df_scen.style.format({
            f"Exit EBITDA ({curr_sym}M)": "{:,.1f}",
            f"Exit EV ({curr_sym}M)": "{:,.1f}",
            f"Exit Equity ({curr_sym}M)": "{:,.1f}",
            "MOIC": "{:.2f}x",
            "IRR (%)": "{:.1f}%",
        }),
        use_container_width=True,
        hide_index=True,
    )

    fig_sc = go.Figure(go.Bar(
        x=df_scen["Scenario"], y=df_scen["IRR (%)"],
        marker_color=["#F43F5E", "#9333EA", "#10B981"],
        text=[f"{v:.1f}%" for v in df_scen["IRR (%)"]], textposition="outside",
    ))
    fig_sc.update_layout(
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(17,13,30,0.65)",
        font=dict(color="#E9D5FF"), height=340,
        yaxis=dict(title="IRR (%)", gridcolor="rgba(168,85,247,0.14)", range=[0, max(df_scen["IRR (%)"].max() * 1.25, 25)]),
    )
    st.plotly_chart(fig_sc, use_container_width=True)

# === TAB 6: COMPANY & CHART ===
with tab_comp:
    st.subheader(f"Live Market Intelligence · {target_name}")
    if live_payload["has_live_price"]:
        k1, k2, k3, k4 = st.columns(4)
        k1.metric("Live Share Price", f"{curr_sym}{live_payload['price']:,.2f}", f"{live_payload['day_chg_pct']:+.2f}% today")
        k2.metric("Market Cap", f"{curr_sym}{live_payload['mkt_cap_m']:,.0f}M")
        k3.metric("Live Enterprise Value", f"{curr_sym}{live_payload['live_ev_m']:,.0f}M")
        k4.metric("Public EV / EBITDA", f"{live_payload['trading_ev_ebitda']:.1f}x" if live_payload["trading_ev_ebitda"] else "N/A")

        st.markdown(f"**Market:** {active_country} ({live_payload['exchange']}) &nbsp;|&nbsp; **Sector:** {live_payload['sector']}")
        st.write(live_payload["summary"])

        if not live_payload["hist"].empty:
            hist_df = live_payload["hist"].reset_index()
            fig_px = go.Figure(go.Scatter(
                x=hist_df["Date"], y=hist_df["Close"],
                fill="tozeroy", fillcolor="rgba(147, 51, 234, 0.22)",
                line=dict(color="#A855F7", width=2.5), name="Close Price",
            ))
            fig_px.update_layout(
                title=f"{live_payload['symbol']} · 1-Year Live Price Action ({curr_code})",
                paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(17,13,30,0.65)",
                font=dict(color="#E9D5FF"), height=350,
                yaxis=dict(title=f"Price ({curr_sym})", gridcolor="rgba(168,85,247,0.14)"),
            )
            st.plotly_chart(fig_px, use_container_width=True)

# === TAB 7: EXPORT ===
with tab_exp:
    st.subheader("Export Model & Investment Committee (IC) Memo")
    memo_text = f"""# INVESTMENT COMMITTEE DEAL SUMMARY: {target_name.upper()} ({active_ticker})
- **Market:** {active_country} ({country_cfg['exchange']}) | **Currency:** {curr_code} | **Scenario:** {scenario_choice} | **Hold:** {hold_years} Years
- **Entry Valuation:** {curr_sym}{res['purchase_ev']:,.1f}M ({entry_mult:.1f}x LTM EBITDA of {curr_sym}{ltm_ebitda:,.1f}M)
- **Exit Valuation:** {curr_sym}{res['exit_ev']:,.1f}M ({eff_exit_mult:.1f}x Year {hold_years} EBITDA of {curr_sym}{res['exit_ebitda']:,.1f}M)

## CAPITALIZATION & RETURNS
- **Sponsor Equity Check:** {curr_sym}{res['sponsor_equity']:,.1f}M ({(res['sponsor_equity']/res['total_sources'])*100:.1f}% of Sources)
- **Total Acquisition Debt:** {curr_sym}{res['total_new_debt']:,.1f}M ({senior_x + sub_x:.2f}x EBITDA @ {senior_rate:.2f}% Sr / {sub_rate:.2f}% Sub)
- **Exit Equity Proceeds:** {curr_sym}{res['exit_equity']:,.1f}M
- **Projected Returns:** **{res['irr']:.1f}% IRR** | **{res['moic']:.2f}x MOIC**

## VALUE CREATION BRIDGE
- EBITDA Growth Contribution: {curr_sym}{res['attr_ebitda']:+,.1f}M
- Multiple Expansion Contribution: {curr_sym}{res['attr_multiple']:+,.1f}M
- Debt Paydown & Cash Generation: {curr_sym}{res['attr_debt_cash']:+,.1f}M
- Transaction & Financing Fees Drag: {curr_sym}{res['attr_fees']:+,.1f}M
"""
    st.text_area("Generated IC Deal Memo", value=memo_text, height=290)
    e1, e2, e3 = st.columns(3)
    with e1:
        st.download_button("Download Operating & Debt CSV", data=df_model.to_csv(index=False).encode("utf-8"), file_name=f"{active_ticker}_lbo_schedule.csv", mime="text/csv")
    with e2:
        st.download_button("Download Sensitivity Matrix CSV", data=df_mat1.to_csv().encode("utf-8"), file_name=f"{active_ticker}_irr_sensitivity.csv", mime="text/csv")
    with e3:
        st.download_button("Download IC Deal Memo (.md)", data=memo_text.encode("utf-8"), file_name=f"{active_ticker}_ic_memo.md", mime="text/markdown")
