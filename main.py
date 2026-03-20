"""
╔══════════════════════════════════════════════════════════════════╗
║         BHARAT INVEST PRO — Stock & Mutual Fund Analyser         ║
║   Run:  streamlit run main.py                                    ║
╚══════════════════════════════════════════════════════════════════╝
Dependencies:
    pip install streamlit yfinance mftool requests beautifulsoup4
               plotly scipy pandas numpy fake_useragent
"""

import streamlit as st
import datetime
import pandas as pd
import numpy as np
import scipy.stats as stats
import plotly.graph_objects as go
import plotly.express as px
import requests
from bs4 import BeautifulSoup
import json
import warnings
import time
from pathlib import Path

warnings.filterwarnings("ignore")

# ─────────────────────────────────────────────────────────────────────────────
# PAGE CONFIG
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Bharat Invest Pro",
    page_icon="🇮🇳",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────────────────────────────────────
# GLOBAL STYLES
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;500;600;700&family=JetBrains+Mono:wght@400;600&display=swap');

html, body, [class*="css"] { font-family: 'Space Grotesk', sans-serif; }
.stApp { background: #050a0f; color: #d4e4f7; }
[data-testid="stSidebar"] {
    background: linear-gradient(180deg,#060d16 0%,#0a1628 100%);
    border-right: 1px solid #1a3150;
}

.hero {
    background: linear-gradient(135deg,#0a2040 0%,#0f3460 40%,#1a5276 100%);
    border: 1px solid #1a4a80;
    border-radius: 20px;
    padding: 2.2rem 2.8rem;
    margin-bottom: 2rem;
    position: relative;
    overflow: hidden;
}
.hero h1 { color:#29b6f6; font-size:2.4rem; font-weight:700; margin:0; letter-spacing:-0.5px; }
.hero p  { color:#90caf9; font-size:1rem; margin:.4rem 0 0; }

.metric-row { display:flex; gap:1rem; flex-wrap:wrap; margin-bottom:1.5rem; }
.metric-card {
    flex:1; min-width:140px;
    background:#080f1a;
    border:1px solid #1a3a5c;
    border-radius:14px;
    padding:1.2rem 1.5rem;
    text-align:center;
    position:relative;
    overflow:hidden;
}
.metric-card::after {
    content:"";position:absolute;bottom:0;left:0;right:0;height:3px;
    background:linear-gradient(90deg,#1565c0,#29b6f6);
}
.metric-card .val { font-size:1.9rem; font-weight:700; color:#29b6f6; font-family:'JetBrains Mono',monospace; }
.metric-card .lbl { font-size:.72rem; color:#546e7a; margin-top:.25rem; text-transform:uppercase; letter-spacing:.8px; }

.section-head {
    display:flex; align-items:center; gap:.7rem;
    margin:1.8rem 0 1rem;
    border-bottom:1px solid #1a3a5c;
    padding-bottom:.7rem;
}
.section-head .icon { font-size:1.4rem; }
.section-head h3 { margin:0; color:#29b6f6; font-size:1.2rem; font-weight:600; }

.info-box {
    background:#080f1a;
    border:1px solid #1a3a5c;
    border-left:4px solid #29b6f6;
    border-radius:0 12px 12px 0;
    padding:1rem 1.3rem;
    font-size:.88rem;
    color:#90caf9;
    margin:.8rem 0;
}
.info-box b { color:#29b6f6; }

.stButton>button {
    background:linear-gradient(135deg,#0d47a1,#1565c0,#1976d2) !important;
    color:#fff !important; border:none !important;
    border-radius:12px !important;
    padding:.7rem 1.8rem !important;
    font-weight:700 !important; font-size:1rem !important;
    width:100% !important;
    box-shadow:0 4px 20px rgba(21,101,192,.5) !important;
    transition:all .2s !important; letter-spacing:.3px !important;
}
.stButton>button:hover { opacity:.88 !important; transform:translateY(-1px) !important; }

[data-testid="stDataFrame"] { border-radius:12px; overflow:hidden; }

.empty-state { text-align:center; padding:4rem 2rem; color:#37474f; }
.empty-state .emoji { font-size:4rem; }
.empty-state p { font-size:1.1rem; margin-top:.8rem; color:#546e7a; }

.sidebar-section {
    background:#080f1a; border:1px solid #1a3a5c;
    border-radius:12px; padding:1rem 1.2rem; margin-bottom:1rem;
}
.sidebar-section h4 { color:#29b6f6; margin:0 0 .8rem; font-size:.95rem; }

.date-header {
    background:#0d1f35; border-left:3px solid #29b6f6;
    padding:.4rem .8rem; border-radius:0 6px 6px 0;
    font-family:'JetBrains Mono',monospace;
    font-size:.82rem; color:#64b5f6;
    margin:1rem 0 .4rem; display:inline-block;
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────────────────────────────────────
BASE = Path(__file__).resolve().parent

@st.cache_data
def load_mf_codes():
    with open(BASE / "codes.json") as f:
        raw = json.load(f)
    result = {}
    for d in raw:
        for k, v in d.items():
            result[k] = v
    return result

MF_CODES = load_mf_codes()
MF_WATCHLIST_PATH = BASE / "app_package" / "mf_list.txt"

def read_watchlist():
    if not MF_WATCHLIST_PATH.exists():
        return []
    with open(MF_WATCHLIST_PATH) as f:
        return [l.strip() for l in f if l.strip()]

def add_to_watchlist(code):
    existing = read_watchlist()
    if code not in existing:
        with open(MF_WATCHLIST_PATH, "a") as f:
            f.write(code + "\n")
        return True
    return False

# ── NSE live ticker fetch ─────────────────────────────────────────────────────
# NSE requires browser-like headers + a session cookie from the homepage.
# We first hit the homepage to get cookies, then call the API — with retry+delay.

NSE_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept":          "application/json, text/plain, */*",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer":         "https://www.nseindia.com/",
    "Origin":          "https://www.nseindia.com",
}

# Fallback hardcoded list — used if NSE API is unreachable
_FALLBACK_TICKERS = [
    "RELIANCE.NS","TCS.NS","HDFCBANK.NS","INFY.NS","ICICIBANK.NS",
    "HINDUNILVR.NS","ITC.NS","SBIN.NS","BHARTIARTL.NS","KOTAKBANK.NS",
    "LT.NS","AXISBANK.NS","ASIANPAINT.NS","MARUTI.NS","SUNPHARMA.NS",
    "TITAN.NS","BAJFINANCE.NS","ULTRACEMCO.NS","NESTLEIND.NS","WIPRO.NS",
    "TECHM.NS","HCLTECH.NS","POWERGRID.NS","NTPC.NS","ONGC.NS",
    "TATAMOTORS.NS","TATASTEEL.NS","ADANIPORTS.NS","JSWSTEEL.NS","INDUSINDBK.NS",
    "M&M.NS","BAJAJFINSV.NS","DIVISLAB.NS","DRREDDY.NS","CIPLA.NS",
    "GRASIM.NS","COALINDIA.NS","EICHERMOT.NS","HINDALCO.NS","SHREECEM.NS",
    "APOLLOHOSP.NS","BRITANNIA.NS","HEROMOTOCO.NS","UPL.NS","BAJAJ-AUTO.NS",
    "ADANIENT.NS","SBILIFE.NS","HDFCLIFE.NS","PIDILITIND.NS","DABUR.NS",
    "GODREJCP.NS","MARICO.NS","HAVELLS.NS","DLF.NS","GAIL.NS",
    "BPCL.NS","IOC.NS","TATACONSUM.NS","SIEMENS.NS","ABB.NS",
    "BANKBARODA.NS","PNB.NS","SAIL.NS","RECLTD.NS","PFC.NS",
    "IRCTC.NS","HAL.NS","BEL.NS","BHEL.NS","INDIGO.NS",
    "LUPIN.NS","AUROPHARMA.NS","MRF.NS","TRENT.NS","DMART.NS",
    "ZOMATO.NS","ADANIPOWER.NS","CHOLAFIN.NS","SBICARD.NS","JSWENERGY.NS",
    "PERSISTENT.NS","COFORGE.NS","LTIM.NS","MPHASIS.NS","OFSS.NS",
    "ICICIGI.NS","ICICIPRULI.NS","SHRIRAMFIN.NS","SRF.NS","POLYCAB.NS",
    "TATAPOWER.NS","IDFCFIRSTB.NS","FEDERALBNK.NS","HDFCAMC.NS","NAUKRI.NS",
    "DIXON.NS","CDSL.NS","MCX.NS","ADANIGREEN.NS","TATAELXSI.NS",
]

@st.cache_data(ttl=3600)   # cache for 1 hour — NSE list rarely changes intraday
def fetch_nse500_tickers() -> list:
    """
    Fetch live Nifty 500 symbols from NSE India API.
    Returns list of yfinance tickers with .NS suffix.
    Falls back to hardcoded list on failure.
    """
    session = requests.Session()
    session.headers.update(NSE_HEADERS)

    # Step 1 — hit homepage to get cookies (NSE blocks cookie-less API calls)
    for attempt in range(3):
        try:
            session.get("https://www.nseindia.com/", timeout=10)
            time.sleep(1.5)   # polite pause after homepage hit
            break
        except Exception:
            time.sleep(3 * (attempt + 1))

    # Step 2 — call the Nifty 500 API
    api_url = "https://www.nseindia.com/api/equity-stockIndices?index=NIFTY%20500"
    for attempt in range(3):
        try:
            resp = session.get(api_url, timeout=10)
            time.sleep(1.0)
            if resp.status_code != 200:
                time.sleep(4 * (attempt + 1))
                continue
            data = resp.json()
            symbols = []
            for item in data.get("data", []):
                sym = item.get("symbol", "")
                # Skip index rows (e.g. "NIFTY 500" itself)
                if not sym or " " in sym or item.get("priority", 0) == 1:
                    continue
                symbols.append(sym + ".NS")
            if len(symbols) >= 100:   # sanity check — should be ~500
                return symbols
        except Exception:
            time.sleep(4 * (attempt + 1))

    # Fallback
    return _FALLBACK_TICKERS

INDEX_MAP = {
    "NIFTY 50":            ("NIFTY",      1272594),
    "BANK NIFTY":          ("BANKNIFTY",  1272670),
    "Nifty100 Quality 30": ("NIFTYQLY30", 1274022),
    "Nifty Next 50":       ("NIFTYJR",    1272613),
    "Nifty IT":            ("CNXIT",      1272649),
    "Nifty FMCG":          ("CNXFMCG",   1272711),
    "Nifty Smallcap 250":  ("SMALLCA250", 1275142),
}

# ─────────────────────────────────────────────────────────────────────────────
# HELPERS
# ─────────────────────────────────────────────────────────────────────────────
PALETTE = ["#29b6f6","#ff7043","#66bb6a","#ffa726","#ab47bc","#26c6da"]

def plot_lines(df, y_cols, labels=None, title="", colors=None):
    fig = go.Figure()
    for i, col in enumerate(y_cols):
        if col not in df.columns:
            continue
        fig.add_trace(go.Scatter(
            x=df.index, y=df[col], mode="lines",
            name=labels[i] if labels else col,
            line=dict(
                color=(colors[i] if colors and i < len(colors) else PALETTE[i % len(PALETTE)]),
                width=1.8
            )
        ))
    fig.update_layout(
        title=title, xaxis_title="Date", yaxis_title="Value",
        xaxis_rangeslider_visible=False,
        template="plotly_dark",
        paper_bgcolor="#050a0f", plot_bgcolor="#080f1a",
        font=dict(family="Space Grotesk", color="#d4e4f7"),
        legend=dict(bgcolor="#080f1a", bordercolor="#1a3a5c"),
        margin=dict(l=10, r=10, t=40, b=10),
    )
    return fig


@st.cache_data(ttl=300)
def fetch_yf(ticker, start, end, interval="1d", ma_len=44):
    import yfinance as yf
    for attempt in range(3):
        try:
            df = yf.download(ticker, start=str(start), end=str(end),
                             interval=interval, progress=False)
            break
        except Exception:
            time.sleep(3 * (attempt + 1))
            df = pd.DataFrame()
    if df.empty:
        return pd.DataFrame()
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] for c in df.columns]
    df[f"{ma_len}_DMA"] = df["Close"].rolling(ma_len).mean()
    df["200_DMA"]       = df["Close"].rolling(200).mean()
    df["50_DMA"]        = df["Close"].rolling(50).mean()
    return df


@st.cache_data(ttl=600)
def fetch_screener_ratios(ticker):
    url = f"https://www.screener.in/company/{ticker}/consolidated/"
    headers = {"User-Agent": "Mozilla/5.0 Chrome/124.0"}
    for attempt in range(3):
        try:
            r = requests.get(url, headers=headers, timeout=10)
            break
        except Exception:
            time.sleep(3 * (attempt + 1))
            r = None
    if r is None:
        return pd.DataFrame()
    try:
        soup = BeautifulSoup(r.text, "html.parser")
        params = {"Ratio": [], "Value": []}
        ratios = soup.find_all("ul", id="top-ratios")
        if not ratios:
            return pd.DataFrame()
        for i in ratios[0].find_all("span", class_="name"):
            txt = i.text.strip()
            if txt == "High / Low":
                params["Ratio"] += ["High", "Low"]
            else:
                params["Ratio"].append(txt)
        for j in ratios[0].find_all("span", class_="number"):
            params["Value"].append(j.text.strip())
        return pd.DataFrame(params)
    except Exception as e:
        return pd.DataFrame({"Error": [str(e)]})


@st.cache_data(ttl=600)
def fetch_screener_chart(ticker_id, param, days=365):
    url = f"https://www.screener.in/api/company/{ticker_id}/chart/"
    headers = {
        "User-Agent": "Mozilla/5.0 Chrome/124.0",
        "Accept": "application/json",
        "X-Requested-With": "XMLHttpRequest",
        "Referer": "https://www.screener.in/",
    }
    for attempt in range(3):
        try:
            r = requests.get(url, headers=headers,
                             params={"q": param, "days": days}, timeout=10)
            break
        except Exception:
            time.sleep(3 * (attempt + 1))
            r = None
    if r is None:
        return pd.DataFrame()
    try:
        y = r.json()
        df = pd.DataFrame(y["datasets"][0]["values"], columns=["Date","Price"])
        df.set_index("Date", inplace=True)
        df["Price"] = df["Price"].astype(float)
        df["Mean"]  = df["Price"].mean()
        for ds in y["datasets"][1:]:
            try:
                lbl = ds.get("label", "Extra")
                tmp = pd.DataFrame(ds["values"], columns=["Date", lbl])
                tmp.set_index("Date", inplace=True)
                tmp[lbl] = tmp[lbl].astype(float)
                df = df.join(tmp, how="left")
            except:
                pass
        return df
    except:
        return pd.DataFrame()


@st.cache_data(ttl=600)
def fetch_mf_nav_yf(scheme_code: str, ma_len=44) -> pd.DataFrame:
    """Fetch MF NAV via yfinance using {code}.BO ticker"""
    import yfinance as yf
    end   = datetime.date.today()
    start = end - datetime.timedelta(days=500)
    df = pd.DataFrame()
    for attempt in range(3):
        try:
            df = yf.download(f"{scheme_code}.BO", start=str(start), end=str(end), progress=False)
            break
        except Exception:
            time.sleep(3 * (attempt + 1))
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = [c[0] for c in df.columns]
    if df.empty or "Close" not in df.columns:
        return pd.DataFrame()
    df = df[["Close"]].rename(columns={"Close":"nav"})
    df.index = pd.to_datetime(df.index)
    df.sort_index(inplace=True)
    df["nav"]     = df["nav"].astype(float)
    df[f"{ma_len}_DMA"] = df["nav"].rolling(ma_len).mean()
    df["200_DMA"] = df["nav"].rolling(200).mean()
    return df.iloc[-252:] if len(df) >= 252 else df


@st.cache_data(ttl=3600)
def fetch_mf_nav_mftool(scheme_code_int: int, ma_len=44) -> pd.DataFrame:
    """Fetch MF NAV via mftool (AMFI scheme codes)"""
    try:
        from mftool import Mftool
        mft = Mftool()
        df  = mft.get_scheme_historical_nav(scheme_code_int, as_Dataframe=True)
        df["nav"] = df["nav"].astype(float)
        df.index  = pd.to_datetime(df.index, dayfirst=True)
        df.sort_index(inplace=True)
        df[f"{ma_len}_DMA"] = df["nav"].rolling(ma_len).mean()
        df["200_DMA"]       = df["nav"].rolling(200).mean()
        return df.iloc[-252:] if len(df) >= 252 else df
    except:
        return pd.DataFrame()


def compute_pvalue_signal(series: pd.Series, window: int = 20):
    if len(series) < window + 1:
        return None
    rets   = series.pct_change().dropna() * 100
    recent = rets.iloc[-window:]
    mean_r = recent.mean()
    std_r  = recent.std(ddof=1)
    n      = len(recent)
    if std_r == 0 or np.isnan(std_r) or n < 5:
        return None
    t_stat = mean_r / (std_r / np.sqrt(n))
    p_val  = stats.t.sf(abs(t_stat), df=n-1) * 2
    return t_stat, p_val, mean_r, (mean_r > 0 and p_val < 0.05)


def rolling_pvalue_scan(close_series: pd.Series, window=20, max_dist_pct=20.0):
    """
    Compute rolling p-value for each date. Uses all 3 conditions from mean_pValue.py:
      (1) mean_ret > 0 AND p_val < 0.05
      (2) Close > 200 DMA
      (3) Distance from 200 DMA <= max_dist_pct%
    Returns DataFrame with: mean_ret, t_stat, p_value, signal, strength, dist_200, above_200
    """
    results = []
    rets  = close_series.pct_change() * 100
    ma200 = close_series.rolling(200).mean()
    idx   = rets.index

    for i in range(window, len(rets)):
        win    = rets.iloc[i-window:i]
        close  = float(close_series.iloc[i])
        ma_val = float(ma200.iloc[i]) if not np.isnan(float(ma200.iloc[i])) else np.nan
        mean_r = win.mean()
        std_r  = win.std(ddof=1)
        n      = len(win.dropna())

        above_200     = (not np.isnan(ma_val)) and (close > ma_val)
        dist_200      = ((close - ma_val) / ma_val * 100) if (not np.isnan(ma_val) and ma_val != 0) else np.nan
        not_stretched = (not np.isnan(dist_200)) and (dist_200 <= max_dist_pct)

        if std_r == 0 or np.isnan(std_r) or n < 5:
            results.append({"mean_ret": np.nan, "t_stat": np.nan, "p_value": np.nan,
                             "signal": False, "strength": "",
                             "dist_200": round(dist_200,2) if not np.isnan(dist_200) else np.nan,
                             "above_200": above_200})
            continue

        t_stat = mean_r / (std_r / np.sqrt(n))
        p_val  = stats.t.sf(abs(t_stat), df=n-1) * 2
        signal = (mean_r > 0) and (p_val < 0.05) and above_200 and not_stretched
        strength = "Strong" if p_val < 0.01 else ("Moderate" if p_val < 0.05 else "Weak")
        results.append({
            "mean_ret":  round(mean_r, 4),
            "t_stat":    round(t_stat, 4),
            "p_value":   round(p_val, 5),
            "signal":    signal,
            "strength":  strength,
            "dist_200":  round(dist_200, 2) if not np.isnan(dist_200) else np.nan,
            "above_200": above_200,
        })

    return pd.DataFrame(results, index=idx[window:])


# ─────────────────────────────────────────────────────────────────────────────
# SIDEBAR
# ─────────────────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("""
    <div style="text-align:center;margin-bottom:1.5rem;">
      <div style="font-size:2.5rem;">🇮🇳</div>
      <div style="font-weight:700;font-size:1.3rem;color:#29b6f6;">Bharat Invest Pro</div>
      <div style="font-size:.75rem;color:#546e7a;margin-top:.2rem;">Stock & MF Analyser</div>
    </div>
    """, unsafe_allow_html=True)

    tab = st.radio("Navigation", [
        "🏠 Home — Nifty vs DXY/Gold",
        "📈 Index Valuation",
        "🧾 Stock Fundamental",
        "🔍 Stock P-Value Screener",
        "💰 Mutual Fund Analyser",
        "📊 MF P-Value Scanner",
    ], label_visibility="collapsed")

    st.markdown("---")
    end_date_g   = st.date_input("📅 End Date", value=datetime.date.today())
    start_date_g = st.date_input("📅 Start Date",
                                  value=end_date_g - datetime.timedelta(days=365))

# ─────────────────────────────────────────────────────────────────────────────
# HERO
# ─────────────────────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero">
  <div style="font-size:2.5rem;margin-bottom:.3rem;">🇮🇳</div>
  <h1>Bharat Invest Pro</h1>
  <p>Stock Screener &nbsp;·&nbsp; Index Valuation &nbsp;·&nbsp; Mutual Fund Analyser &nbsp;·&nbsp; P-Value Momentum Detector</p>
</div>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — HOME
# ══════════════════════════════════════════════════════════════════════════════
if tab == "🏠 Home — Nifty vs DXY/Gold":
    st.markdown('<div class="section-head"><span class="icon">🏠</span><h3>Nifty 50 vs Dollar Index & Gold</h3></div>',
                unsafe_allow_html=True)

    with st.sidebar:
        ma_len  = st.number_input("Moving Average Period", 1, 500, 44)
        compare = st.selectbox("Compare With", ["Dollar Index (DXY)", "Gold", "Both"])

    nifty_df = fetch_yf("^NSEI", start_date_g, end_date_g, "1d", ma_len)

    if nifty_df.empty:
        st.warning("⚠️ Could not fetch Nifty 50 data.")
    else:
        st.subheader("📊 Nifty 50")
        cols_n = ["Close", f"{ma_len}_DMA"]
        available_n = [c for c in cols_n if c in nifty_df.columns]
        fig_n = plot_lines(nifty_df, available_n,
                           labels=["Nifty 50", f"{ma_len} DMA"][:len(available_n)],
                           title="Nifty 50 Index")
        st.plotly_chart(fig_n, use_container_width=True)

    if compare in ["Dollar Index (DXY)", "Both"]:
        dxy_df = fetch_yf("DX-Y.NYB", start_date_g, end_date_g, "1d", ma_len)
        st.subheader("💵 Dollar Index (DXY)")
        if dxy_df.empty:
            st.warning("DXY data unavailable.")
        else:
            cols_d = [c for c in ["Close", f"{ma_len}_DMA"] if c in dxy_df.columns]
            st.plotly_chart(plot_lines(dxy_df, cols_d,
                labels=["DXY", f"{ma_len} DMA"][:len(cols_d)], title="Dollar Index"),
                use_container_width=True)

    if compare in ["Gold", "Both"]:
        gold_df = fetch_yf("GC=F", start_date_g, end_date_g, "1d", ma_len)
        st.subheader("🥇 Gold (COMEX Futures)")
        if gold_df.empty:
            st.warning("Gold data unavailable.")
        else:
            cols_g = [c for c in ["Close", f"{ma_len}_DMA"] if c in gold_df.columns]
            st.plotly_chart(plot_lines(gold_df, cols_g,
                labels=["Gold", f"{ma_len} DMA"][:len(cols_g)], title="Gold"),
                use_container_width=True)

    # Correlation
    if not nifty_df.empty:
        st.markdown('<div class="section-head"><span class="icon">📐</span><h3>Correlation with Nifty 50</h3></div>',
                    unsafe_allow_html=True)
        corr_rows = []
        for label, sym in [("Dollar Index (DXY)","DX-Y.NYB"), ("Gold","GC=F")]:
            try:
                df2 = fetch_yf(sym, start_date_g, end_date_g, "1d", 1)
                if df2.empty:
                    continue
                merged = nifty_df[["Close"]].join(df2[["Close"]], lsuffix="_n", rsuffix="_a").dropna()
                r = merged["Close_n"].corr(merged["Close_a"])
                corr_rows.append({"Asset": label, "Correlation": round(r,4), "R²": round(r**2,4)})
            except:
                pass
        if corr_rows:
            st.dataframe(pd.DataFrame(corr_rows), use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — INDEX VALUATION
# ══════════════════════════════════════════════════════════════════════════════
elif tab == "📈 Index Valuation":
    st.markdown('<div class="section-head"><span class="icon">📈</span><h3>Index Valuation — PE / PBV / Div Yield</h3></div>',
                unsafe_allow_html=True)

    with st.sidebar:
        index_sel  = st.selectbox("Select Index", list(INDEX_MAP.keys()))
        param_sel  = st.selectbox("Parameter", [
            "Index Price-Index DMA50-Index DMA200",
            "Index PE-Median Index PE",
            "Index PBV-Median Index PBV",
            "Index Dividend Yield-Median Index Dividend Yield",
        ])
        chart_days = st.slider("Chart History (days)", 90, 1825, 365)

    ticker_str, ticker_id = INDEX_MAP[index_sel]

    col1, col2 = st.columns([1, 2])
    with col1:
        st.subheader(f"📋 Key Ratios — {index_sel}")
        with st.spinner("Fetching from Screener.in…"):
            ratio_df = fetch_screener_ratios(ticker_str)
        if ratio_df.empty:
            st.warning("Could not load ratios. Check connectivity.")
        else:
            st.dataframe(ratio_df, use_container_width=True, height=400)

    with col2:
        st.subheader(f"📉 {param_sel.split('-')[0]}")
        with st.spinner("Fetching chart data…"):
            chart_df = fetch_screener_chart(ticker_id, param_sel, days=chart_days)
        if chart_df.empty:
            st.warning("Chart data unavailable.")
        else:
            available_cols = [c for c in chart_df.columns]
            fig = plot_lines(chart_df, available_cols,
                             title=f"{index_sel} — {param_sel.split('-')[0]}")
            st.plotly_chart(fig, use_container_width=True)

            # Stats cards
            price_col = "Price"
            if price_col in chart_df.columns:
                curr = chart_df[price_col].iloc[-1]
                mean = chart_df[price_col].mean()
                mn   = chart_df[price_col].min()
                mx   = chart_df[price_col].max()
                pct  = (curr - mean) / mean * 100
                st.markdown(f"""
                <div class="metric-row">
                  <div class="metric-card"><div class="val">{curr:.2f}</div><div class="lbl">Current</div></div>
                  <div class="metric-card"><div class="val">{mean:.2f}</div><div class="lbl">Historical Mean</div></div>
                  <div class="metric-card"><div class="val">{mn:.2f}</div><div class="lbl">1Y Low</div></div>
                  <div class="metric-card"><div class="val">{mx:.2f}</div><div class="lbl">1Y High</div></div>
                  <div class="metric-card">
                    <div class="val" style="color:{'#ef5350' if pct>0 else '#66bb6a'}">{pct:+.1f}%</div>
                    <div class="lbl">vs Mean</div>
                  </div>
                </div>
                """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — STOCK FUNDAMENTAL
# ══════════════════════════════════════════════════════════════════════════════
elif tab == "🧾 Stock Fundamental":
    st.markdown('<div class="section-head"><span class="icon">🧾</span><h3>Stock Fundamental Analysis</h3></div>',
                unsafe_allow_html=True)

    with st.sidebar:
        symbol       = st.text_input("NSE Symbol (e.g. TCS, RELIANCE)", "TCS").upper()
        show_chart   = st.checkbox("Show Price Chart", True)
        chart_period = st.selectbox("Chart Period", ["1Y","3Y","5Y"])

    period_days = {"1Y":365,"3Y":1095,"5Y":1825}
    chart_start = end_date_g - datetime.timedelta(days=period_days[chart_period])

    if symbol:
        col1, col2 = st.columns([1, 2])
        with col1:
            st.subheader(f"📋 Key Ratios — {symbol}")
            with st.spinner(f"Fetching {symbol}…"):
                ratio_df = fetch_screener_ratios(symbol)
            if ratio_df.empty:
                st.warning("No data. Verify symbol on screener.in")
            else:
                st.dataframe(ratio_df, use_container_width=True)

        with col2:
            if show_chart:
                st.subheader(f"📈 {symbol}.NS — {chart_period}")
                with st.spinner("Fetching price data…"):
                    price_df = fetch_yf(f"{symbol}.NS", chart_start, end_date_g, "1d", 44)
                if price_df.empty:
                    st.warning("Price data unavailable.")
                else:
                    plot_c = [c for c in ["Close","44_DMA","200_DMA"] if c in price_df.columns]
                    fig = plot_lines(price_df, plot_c,
                                     labels=["Price","44 DMA","200 DMA"][:len(plot_c)],
                                     title=f"{symbol}")
                    st.plotly_chart(fig, use_container_width=True)

                    # Momentum stat box
                    result = compute_pvalue_signal(price_df["Close"].dropna())
                    if result:
                        t_stat, p_val, mean_r, sig = result
                        strength = ("🟢 Strong" if p_val<0.01
                                    else "🟡 Moderate" if p_val<0.05 else "🔴 Weak")
                        st.markdown(f"""
                        <div class="info-box">
                          <b>📊 Statistical Momentum (Last 20 Days)</b><br>
                          Mean Daily Return: <b>{mean_r:+.3f}%</b> &nbsp;·&nbsp;
                          T-Stat: <b>{t_stat:.3f}</b> &nbsp;·&nbsp;
                          P-Value: <b>{p_val:.4f}</b> &nbsp;·&nbsp;
                          Signal: <b>{strength}</b>
                        </div>
                        """, unsafe_allow_html=True)

                    # Full rolling p-value chart
                    if "Close" in price_df.columns and len(price_df) > 25:
                        pv_df = rolling_pvalue_scan(price_df["Close"].dropna())
                        if not pv_df.empty:
                            fig_pv = go.Figure()
                            fig_pv.add_trace(go.Scatter(
                                x=pv_df.index, y=pv_df["p_value"],
                                mode="lines", name="Rolling P-Value",
                                line=dict(color="#ffa726", width=1.5)
                            ))
                            fig_pv.add_hline(y=0.05, line_color="#ef5350",
                                             line_dash="dash", annotation_text="p=0.05")
                            fig_pv.add_hline(y=0.01, line_color="#66bb6a",
                                             line_dash="dash", annotation_text="p=0.01")
                            fig_pv.update_layout(
                                title="Rolling 20-Day P-Value",
                                template="plotly_dark",
                                paper_bgcolor="#050a0f", plot_bgcolor="#080f1a",
                                height=250, margin=dict(l=10,r=10,t=40,b=10),
                                font=dict(color="#d4e4f7"), yaxis=dict(range=[0,1])
                            )
                            st.plotly_chart(fig_pv, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — STOCK P-VALUE SCREENER
# ══════════════════════════════════════════════════════════════════════════════
elif tab == "🔍 Stock P-Value Screener":
    st.markdown('<div class="section-head"><span class="icon">🔍</span><h3>Stock P-Value Screener — Date-wise Last 1 Year</h3></div>',
                unsafe_allow_html=True)

    st.markdown("""
    <div class="info-box">
      <b>Methodology:</b> For each stock, a rolling 20-day t-test is applied to daily returns.
      Signal conditions (all 3 must be true):
      <b>(1)</b> Mean 20D return &gt; 0 &amp; p-value &lt; threshold &nbsp;
      <b>(2)</b> Close &gt; 200 DMA &nbsp;
      <b>(3)</b> Distance from 200 DMA ≤ max_dist% (not overstretched)
    </div>
    """, unsafe_allow_html=True)

    with st.sidebar:
        p_thresh  = st.select_slider("P-Value Threshold", [0.01,0.02,0.05,0.10], 0.05)
        max_dist  = st.slider("📏 Max Dist from 200 DMA (%)", 1, 40, 20, step=1)
        strength_f = st.multiselect("Strength", ["Strong","Moderate"], ["Strong","Moderate"])
        st.markdown(f"""
        <div class="info-box" style="font-size:.78rem;">
          <b>Signal Conditions:</b><br>
          ✅ Mean 20D return &gt; 0 &amp; p &lt; {p_thresh}<br>
          ✅ Close &gt; 200 DMA<br>
          ✅ Dist from 200 DMA ≤ {max_dist}%
        </div>
        """, unsafe_allow_html=True)
        run_scan  = st.button("🚀 Start Stock Scan")

    # ── Fetch live Nifty 500 list from NSE API ──
    with st.spinner("📡 Fetching live Nifty 500 list from NSE India…"):
        tickers_scan = fetch_nse500_tickers()

    st.markdown(f"""
    <div class="info-box">
      📡 <b>Live NSE Nifty 500</b> — {len(tickers_scan)} stocks fetched from
      <code>nseindia.com/api</code> (cached 1 hr). Symbols auto-suffixed with <code>.NS</code> for yfinance.
    </div>
    """, unsafe_allow_html=True)

    if not run_scan:
        st.markdown("""
        <div class="empty-state">
          <div class="emoji">🔍</div>
          <p>Configure settings → <b>Start Stock Scan</b></p>
          <p style="font-size:.85rem;color:#37474f;">Scans live Nifty 500 from NSE India API</p>
        </div>""", unsafe_allow_html=True)
    else:
        import yfinance as yf
        prog  = st.progress(0, "Starting scan…")
        total = len(tickers_scan)

        # Batch download — split into chunks of 20 with delay between chunks
        # to avoid hammering yfinance / Yahoo Finance API
        st.info(f"Downloading {total} tickers in batches of 20 (with polite delays)…")
        scan_start = end_date_g - datetime.timedelta(days=550)
        CHUNK = 20
        chunks = [tickers_scan[i:i+CHUNK] for i in range(0, total, CHUNK)]
        all_frames = []
        for ci, chunk in enumerate(chunks):
            prog.progress((ci+1)/len(chunks),
                          f"Downloading batch {ci+1}/{len(chunks)} ({len(chunk)} tickers)…")
            for attempt in range(3):
                try:
                    chunk_data = yf.download(
                        chunk, start=str(scan_start), end=str(end_date_g),
                        progress=False, group_by="ticker"
                    )
                    all_frames.append((chunk, chunk_data))
                    break
                except Exception:
                    wait = 5 * (attempt + 1)   # 5s, 10s, 15s
                    time.sleep(wait)
            # Polite delay between batches — 2 seconds
            time.sleep(2)

        # Merge all chunks into one structure
        # We keep a dict: ticker -> close series
        ticker_close = {}
        for chunk, cdata in all_frames:
            if cdata.empty:
                continue
            for t in chunk:
                try:
                    if len(chunk) == 1:
                        s = cdata["Close"].dropna()
                    else:
                        s = cdata[t]["Close"].dropna()
                    if len(s) >= 30:
                        ticker_close[t] = s
                except Exception:
                    pass

        # Date-wise results — pure computation, no more API calls
        results_by_date = {}
        year_ago = end_date_g - datetime.timedelta(days=365)

        for i, ticker in enumerate(tickers_scan):
            prog.progress((i+1)/total, f"Computing signals: {ticker} ({i+1}/{total})")
            try:
                close = ticker_close.get(ticker)
                if close is None or len(close) < 30:
                    continue

                pv_df = rolling_pvalue_scan(close, window=20, max_dist_pct=float(max_dist))
                # Filter to last 1 year
                pv_yr = pv_df[pv_df.index.date >= year_ago]
                sig_days = pv_yr[
                    (pv_yr["signal"]) &
                    (pv_yr["p_value"] <= p_thresh) &
                    (pv_yr["strength"].isin(strength_f))
                ]
                for dt_idx, row in sig_days.iterrows():
                    dt_str = str(dt_idx.date())
                    price  = round(float(close.loc[dt_idx]), 2) if dt_idx in close.index else np.nan
                    results_by_date.setdefault(dt_str, []).append({
                        "Ticker":        ticker.replace(".NS",""),
                        "Close ₹":       price,
                        "Dist 200DMA%":  row["dist_200"],
                        "20D Mean Ret%": row["mean_ret"],
                        "P-Value":       row["p_value"],
                        "T-Stat":        row["t_stat"],
                        "Strength":      row["strength"],
                    })
            except Exception:
                continue

        prog.progress(1.0, "✅ Done!")
        time.sleep(0.5)
        prog.empty()

        total_signals = sum(len(v) for v in results_by_date.values())
        st.markdown(f"""
        <div class="metric-row">
          <div class="metric-card"><div class="val">{total}</div><div class="lbl">Stocks Scanned</div></div>
          <div class="metric-card"><div class="val" style="color:#66bb6a">{total_signals}</div><div class="lbl">Total Signals</div></div>
          <div class="metric-card"><div class="val">{len(results_by_date)}</div><div class="lbl">Signal Dates</div></div>
        </div>""", unsafe_allow_html=True)

        if not results_by_date:
            st.warning("No signals found. Relax filters.")
        else:
            for dt_str in sorted(results_by_date.keys(), reverse=True):
                entries = results_by_date[dt_str]
                st.markdown(f'<div class="date-header">📅 {dt_str} &nbsp; — &nbsp; {len(entries)} signals</div>',
                            unsafe_allow_html=True)
                df_d = pd.DataFrame(entries).sort_values("P-Value").reset_index(drop=True)
                df_d.index += 1

                def cs(val):
                    return ("background-color:#1b5e20;color:#a5d6a7" if val=="Strong"
                            else "background-color:#e65100;color:#ffcc80")
                def cp(val):
                    return ("color:#66bb6a;font-weight:700" if val<0.01
                            else "color:#ffa726;font-weight:700" if val<0.05 else "")

                styled = (df_d.style
                          .applymap(cs, subset=["Strength"])
                          .applymap(cp, subset=["P-Value"])
                          .format({"Close ₹":"₹{:.2f}","Dist 200DMA%":"{:.2f}%",
                                   "20D Mean Ret%":"{:.3f}%",
                                   "P-Value":"{:.4f}","T-Stat":"{:.3f}"}))
                st.dataframe(styled, use_container_width=True,
                             height=min(60+len(entries)*38, 480))

            # Download
            all_rows = [{"Date":d,**e} for d,v in sorted(results_by_date.items()) for e in v]
            csv = pd.DataFrame(all_rows).to_csv(index=False).encode("utf-8")
            st.download_button("⬇️ Download Full CSV", csv,
                               f"stock_pvalue_{end_date_g}.csv","text/csv")


# ══════════════════════════════════════════════════════════════════════════════
# TAB 5 — MUTUAL FUND ANALYSER
# ══════════════════════════════════════════════════════════════════════════════
elif tab == "💰 Mutual Fund Analyser":
    st.markdown('<div class="section-head"><span class="icon">💰</span><h3>Mutual Fund Analyser</h3></div>',
                unsafe_allow_html=True)

    with st.sidebar:
        source = st.radio("Data Source", [
            "codes.json (yfinance .BO)",
            "Watchlist (AMFI / mftool)"
        ])

        if source == "codes.json (yfinance .BO)":
            search_q = st.text_input("🔍 Search fund name", "")
            filtered = ({k:v for k,v in MF_CODES.items() if search_q.lower() in v.lower()}
                        if search_q else dict(list(MF_CODES.items())[:300]))
            if not filtered:
                st.warning("No match found.")
                st.stop()
            mf_opts = {k: f"{k} — {v[:48]}" for k,v in filtered.items()}
        else:
            watchlist = read_watchlist()
            if not watchlist:
                st.warning("Watchlist empty. Add AMFI codes below.")
                mf_opts = {}
            else:
                mf_opts = {c: f"{c} (AMFI)" for c in watchlist}

        if not mf_opts:
            st.stop()

        sel_code = st.selectbox("Select Fund", list(mf_opts.keys()),
                                format_func=lambda k: mf_opts[k])
        mf_ma = st.number_input("DMA Period", 5, 200, 44)

        st.markdown("---")
        st.markdown("**Watchlist Manager**")
        new_code = st.text_input("Add AMFI code")
        if st.button("➕ Add"):
            if new_code.strip():
                ok = add_to_watchlist(new_code.strip())
                st.success("Added!" if ok else "Already exists.")
        wl = read_watchlist()
        if wl:
            st.caption("Current: " + ", ".join(wl))

    # Fetch
    with st.spinner("Fetching NAV…"):
        if source == "codes.json (yfinance .BO)":
            nav_df    = fetch_mf_nav_yf(sel_code, mf_ma)
            fund_name = MF_CODES.get(sel_code, sel_code)
        else:
            nav_df    = fetch_mf_nav_mftool(int(sel_code), mf_ma)
            fund_name = f"AMFI Scheme {sel_code}"

    if nav_df.empty:
        st.error("❌ Could not fetch NAV. Try another fund or check connectivity.")
    else:
        col1, col2 = st.columns([1, 2])
        with col1:
            st.subheader("📋 Fund Summary")
            curr_nav = nav_df["nav"].iloc[-1]
            prev_nav = nav_df["nav"].iloc[-2] if len(nav_df) > 1 else curr_nav
            chg      = (curr_nav - prev_nav) / prev_nav * 100
            ret_1m   = (curr_nav / nav_df["nav"].iloc[-22] - 1)*100 if len(nav_df)>=22 else 0
            ret_3m   = (curr_nav / nav_df["nav"].iloc[-66] - 1)*100 if len(nav_df)>=66 else 0
            ret_1y   = (curr_nav / nav_df["nav"].iloc[0]  - 1)*100

            def color_pct(v):
                return f"color:{'#66bb6a' if v>=0 else '#ef5350'}"

            st.markdown(f"""
            <div class="metric-row">
              <div class="metric-card"><div class="val">₹{curr_nav:.4f}</div><div class="lbl">Current NAV</div></div>
              <div class="metric-card"><div class="val" style="{color_pct(chg)}">{chg:+.3f}%</div><div class="lbl">1D Change</div></div>
            </div>
            <div class="metric-row">
              <div class="metric-card"><div class="val" style="{color_pct(ret_1m)}">{ret_1m:+.1f}%</div><div class="lbl">1M Return</div></div>
              <div class="metric-card"><div class="val" style="{color_pct(ret_3m)}">{ret_3m:+.1f}%</div><div class="lbl">3M Return</div></div>
              <div class="metric-card"><div class="val" style="{color_pct(ret_1y)}">{ret_1y:+.1f}%</div><div class="lbl">1Y Return</div></div>
            </div>
            """, unsafe_allow_html=True)

            # Momentum
            result = compute_pvalue_signal(nav_df["nav"].dropna())
            if result:
                t_stat, p_val, mean_r, is_sig = result
                strength = ("🟢 Strong" if p_val<0.01 else "🟡 Moderate" if p_val<0.05 else "🔴 Weak")
                st.markdown(f"""
                <div class="info-box">
                  <b>📊 Momentum Signal (Last 20 Days)</b><br>
                  Mean Ret: <b>{mean_r:+.4f}%</b><br>
                  P-Value: <b>{p_val:.4f}</b><br>
                  Signal: <b>{strength}</b>
                </div>""", unsafe_allow_html=True)

            st.subheader("📅 Last 10 Days NAV")
            st.dataframe(nav_df[["nav"]].tail(10).sort_index(ascending=False)
                         .style.format({"nav":"₹{:.4f}"}), use_container_width=True)

        with col2:
            st.subheader(f"📈 {fund_name[:55]}")
            dma_col = f"{mf_ma}_DMA"
            plot_c  = ["nav"]
            plot_l  = ["NAV"]
            if dma_col in nav_df.columns:
                plot_c.append(dma_col); plot_l.append(f"{mf_ma} DMA")
            if "200_DMA" in nav_df.columns:
                plot_c.append("200_DMA"); plot_l.append("200 DMA")
            st.plotly_chart(plot_lines(nav_df, plot_c, labels=plot_l, title=fund_name[:55]),
                            use_container_width=True)

            # Rolling P-value chart for MF
            if len(nav_df) > 25:
                pv_nav = rolling_pvalue_scan(nav_df["nav"].dropna(), window=20)
                if not pv_nav.empty:
                    fig_pv = go.Figure()
                    fig_pv.add_trace(go.Scatter(
                        x=pv_nav.index, y=pv_nav["p_value"],
                        mode="lines", name="Rolling P-Value",
                        line=dict(color="#ffa726", width=1.5)
                    ))
                    fig_pv.add_hline(y=0.05, line_color="#ef5350", line_dash="dash",
                                     annotation_text="p=0.05")
                    fig_pv.add_hline(y=0.01, line_color="#66bb6a", line_dash="dash",
                                     annotation_text="p=0.01")
                    fig_pv.update_layout(
                        title="Rolling 20-Day P-Value", template="plotly_dark",
                        paper_bgcolor="#050a0f", plot_bgcolor="#080f1a",
                        height=230, margin=dict(l=10,r=10,t=40,b=10),
                        font=dict(color="#d4e4f7"), yaxis=dict(range=[0,1])
                    )
                    st.plotly_chart(fig_pv, use_container_width=True)

            # Return distribution
            rets = nav_df["nav"].pct_change().dropna() * 100
            if len(rets) > 20:
                fig_h = px.histogram(rets, nbins=50, title="Daily Return Distribution (%)",
                                     color_discrete_sequence=["#1565c0"])
                fig_h.update_layout(template="plotly_dark", paper_bgcolor="#050a0f",
                                     plot_bgcolor="#080f1a", height=230,
                                     margin=dict(l=10,r=10,t=40,b=10),
                                     showlegend=False, font=dict(color="#d4e4f7"))
                st.plotly_chart(fig_h, use_container_width=True)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 6 — MF P-VALUE SCANNER
# ══════════════════════════════════════════════════════════════════════════════
elif tab == "📊 MF P-Value Scanner":
    st.markdown('<div class="section-head"><span class="icon">📊</span><h3>MF P-Value Scanner — Date-wise Last 1 Year</h3></div>',
                unsafe_allow_html=True)

    st.markdown("""
    <div class="info-box">
      <b>MF Momentum Detection:</b> Scans MF codes from <code>codes.json</code> using <code>yfinance .BO</code> tickers.
      Signal conditions (all 3 must be true):
      <b>(1)</b> Mean 20D return &gt; 0 &amp; p-value &lt; threshold &nbsp;
      <b>(2)</b> NAV &gt; 200 DMA &nbsp;
      <b>(3)</b> Distance from 200 DMA ≤ max_dist% (not overstretched)
      Results shown <b>date-wise</b> for the last 1 year.
    </div>
    """, unsafe_allow_html=True)

    with st.sidebar:
        mf_p_thresh  = st.select_slider("P-Value Threshold", [0.01,0.02,0.05,0.10], 0.05, key="mf_pt")
        mf_max_dist  = st.slider("📏 Max Dist from 200 DMA (%)", 1, 40, 20, step=1, key="mf_md")
        mf_strength  = st.multiselect("Strength", ["Strong","Moderate"], ["Strong","Moderate"], key="mf_sf")
        mf_scan_size = st.number_input("Max MFs to scan", 10, len(MF_CODES), 50, 10)
        st.markdown(f"""
        <div class="info-box" style="font-size:.78rem;">
          <b>Signal Conditions:</b><br>
          ✅ Mean 20D return &gt; 0 &amp; p &lt; {mf_p_thresh}<br>
          ✅ NAV &gt; 200 DMA<br>
          ✅ Distance from 200 DMA ≤ {mf_max_dist}%
        </div>
        """, unsafe_allow_html=True)
        run_mf_scan  = st.button("🚀 Start MF Scan")

    if not run_mf_scan:
        st.markdown("""
        <div class="empty-state">
          <div class="emoji">📊</div>
          <p>Configure &amp; click <b>Start MF Scan</b></p>
          <p style="font-size:.85rem;color:#37474f;">Scans codes.json MFs via yfinance .BO</p>
        </div>""", unsafe_allow_html=True)
    else:
        import yfinance as yf
        subset = dict(list(MF_CODES.items())[:int(mf_scan_size)])
        prog_mf  = st.progress(0, "Starting MF scan…")
        year_ago = end_date_g - datetime.timedelta(days=365)
        scan_start = end_date_g - datetime.timedelta(days=550)

        mf_results = {}
        items       = list(subset.items())

        for i, (code, name) in enumerate(items):
            prog_mf.progress((i+1)/len(items), f"Scanning {name[:40]} ({i+1}/{len(items)})")
            try:
                ticker = f"{code}.BO"
                df = pd.DataFrame()
                # Retry up to 3 times with exponential backoff
                for attempt in range(3):
                    try:
                        df = yf.download(ticker, start=str(scan_start), end=str(end_date_g),
                                         progress=False)
                        break
                    except Exception:
                        wait = 3 * (attempt + 1)   # 3s, 6s, 9s
                        time.sleep(wait)

                if df.empty or len(df) < 30:
                    # Polite delay even on miss
                    time.sleep(0.5)
                    continue
                if isinstance(df.columns, pd.MultiIndex):
                    df.columns = [c[0] for c in df.columns]
                if "Close" not in df.columns:
                    time.sleep(0.5)
                    continue
                close = df["Close"].dropna()
                if len(close) < 30:
                    time.sleep(0.5)
                    continue

                pv_df = rolling_pvalue_scan(close, window=20, max_dist_pct=float(mf_max_dist))
                pv_yr = pv_df[pv_df.index.date >= year_ago]
                sig_days = pv_yr[
                    (pv_yr["signal"]) &
                    (pv_yr["p_value"] <= mf_p_thresh) &
                    (pv_yr["strength"].isin(mf_strength))
                ]
                for dt_idx, row in sig_days.iterrows():
                    dt_str  = str(dt_idx.date())
                    nav_val = round(float(close.loc[dt_idx]), 4) if dt_idx in close.index else np.nan
                    mf_results.setdefault(dt_str, []).append({
                        "MF Code":       code,
                        "Fund Name":     name[:55],
                        "NAV ₹":         nav_val,
                        "Dist 200DMA%":  row["dist_200"],
                        "20D Mean Ret%": row["mean_ret"],
                        "P-Value":       row["p_value"],
                        "T-Stat":        row["t_stat"],
                        "Strength":      row["strength"],
                    })
                # Polite delay after every successful fetch — ~1 req/sec
                time.sleep(1.0)
            except Exception:
                time.sleep(1.0)   # still wait on error before next ticker
                continue

        prog_mf.progress(1.0, "✅ MF Scan complete!")
        time.sleep(0.3)
        prog_mf.empty()

        total_mf = sum(len(v) for v in mf_results.values())
        st.markdown(f"""
        <div class="metric-row">
          <div class="metric-card"><div class="val">{int(mf_scan_size)}</div><div class="lbl">MFs Scanned</div></div>
          <div class="metric-card"><div class="val" style="color:#66bb6a">{total_mf}</div><div class="lbl">Total Signals</div></div>
          <div class="metric-card"><div class="val">{len(mf_results)}</div><div class="lbl">Signal Dates</div></div>
        </div>""", unsafe_allow_html=True)

        if not mf_results:
            st.warning("No MF signals found. Try increasing scan size or relaxing filters.")
        else:
            for dt_str in sorted(mf_results.keys(), reverse=True):
                entries = mf_results[dt_str]
                st.markdown(f'<div class="date-header">📅 {dt_str} &nbsp;—&nbsp; {len(entries)} MF signals</div>',
                            unsafe_allow_html=True)
                df_d = pd.DataFrame(entries).sort_values("P-Value").reset_index(drop=True)
                df_d.index += 1

                def csm(val):
                    return ("background-color:#1b5e20;color:#a5d6a7" if val=="Strong"
                            else "background-color:#e65100;color:#ffcc80")
                def cpm(val):
                    return ("color:#66bb6a;font-weight:700" if val<0.01
                            else "color:#ffa726;font-weight:700" if val<0.05 else "")
                def cdm(val):
                    try:
                        return ("color:#66bb6a;font-weight:600" if val <= 10
                                else "color:#ffa726;font-weight:600")
                    except:
                        return ""

                styled = (df_d.style
                          .applymap(csm, subset=["Strength"])
                          .applymap(cpm, subset=["P-Value"])
                          .applymap(cdm, subset=["Dist 200DMA%"])
                          .format({"NAV ₹":"{:.4f}","Dist 200DMA%":"{:.2f}%",
                                   "20D Mean Ret%":"{:.3f}%",
                                   "P-Value":"{:.4f}","T-Stat":"{:.3f}"}))
                st.dataframe(styled, use_container_width=True,
                             height=min(60+len(entries)*38, 500))

            # Download
            all_mf = [{"Date":d,**e} for d,v in sorted(mf_results.items()) for e in v]
            csv = pd.DataFrame(all_mf).to_csv(index=False).encode("utf-8")
            st.download_button("⬇️ Download Full MF CSV", csv,
                               f"mf_pvalue_{end_date_g}.csv","text/csv")
