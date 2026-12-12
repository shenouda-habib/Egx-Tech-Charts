import json
import threading
import time
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
import yfinance as yf

st.set_page_config(
    page_title="البورصة",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ================================================================ SETTINGS (you can edit)
USE_INTRADAY_PATCH = True      # True: update the last candle from 15-min data. False: use Yahoo daily data only
DAILY_PERIOD = "7y"            # daily history (weekly candles are built from it)
WEEKLY_POC_LOOKBACK = 104      # POC-W: last 104 weekly candles
DAILY_POC_LOOKBACK = 250       # POC-D (fixed yellow line): last 250 daily candles
DAILY_POC126_LOOKBACK = 126    # POC-D indicator (D-126): last 126 daily candles
POC_BINS = 120                 # price levels used to compute POC
EMA_TOUCH_TOL_PCT = 0.0        # tolerance (%) around EMA when testing touch/cross with the weekly candle
HIDE_NON_MATCHING = False      # True: Scanner hides stocks that do not match (instead of moving matches to the top)
BV_MAX_RATIO = 25.0            # book value above 25x price is treated as unreliable and hidden
BV_MIN_RATIO = 0.04            # book value below 4% of price is treated as unreliable and hidden
BV_MANUAL = {}                 # manual book values, example: {"COMI": 85.4}
RECS_WEEKS = 26                # how many past weeks are kept in the recommendations archive
RECS_TOP_N = 5                 # number of recommended stocks per week
MAX_CANDLES = 1500
N_VIEW = 100                   # weekly candles shown when the chart opens
RIGHT_GAP_PX = 52              # gap between the last candle and the price axis (about 1 cm)
FALLBACK_H = 600
LIST_H = 600

UP = "#26a69a"
DOWN = "#ef5350"

st.markdown(
    """
    <style>
      /* dark theme only */
      :root { color-scheme: dark; }
      html, body, .stApp, [data-testid="stAppViewContainer"],
      [data-testid="stMain"], [data-testid="stMainBlockContainer"] {
        background-color: #0e1117 !important; color: #fafafa !important;
      }
      .stApp button p { color: inherit; }

      /* hide the top bar and default loading widgets */
      header[data-testid="stHeader"], .stAppHeader,
      [data-testid="stToolbar"], [data-testid="stAppToolbar"],
      [data-testid="stToolbarActions"], [data-testid="stHeaderActionElements"],
      [data-testid="stMainMenu"], [data-testid="stAppDeployButton"],
      [data-testid="stDecoration"], [data-testid="stStatusWidget"],
      [data-testid="stSpinner"], #MainMenu, footer {
        display: none !important; visibility: hidden !important;
      }

      .stApp { direction: ltr; }
      .block-container { padding: 0.8rem 0.3rem 2rem 0.3rem; }

      /* animated candles (loading / empty chart area) */
      .ld {
        display: flex; gap: 6px; justify-content: center; align-items: flex-end;
        height: 42px; margin-top: 24px;
      }
      .ld span {
        width: 8px; height: 14px; border-radius: 2px; background: #26a69a;
        animation: ldb 1s infinite ease-in-out;
      }
      .ld span:nth-child(2n) { background: #ef5350; animation-delay: .15s; }
      .ld span:nth-child(3n) { animation-delay: .3s; }
      .ld-t { text-align: center; font-size: 0.7rem; opacity: .6; margin-top: 6px; }
      @keyframes ldb { 0%, 100% { height: 12px; } 50% { height: 38px; } }
      .ph {
        display: flex; align-items: center; justify-content: center;
        min-height: calc(100vh - 215px); min-height: calc(100dvh - 215px);
      }
      .ph .ld { height: 120px; gap: 10px; margin: 0; }
      .ph .ld span { width: 14px; height: 30px; animation-name: ldbig; }
      @keyframes ldbig { 0%, 100% { height: 30px; } 50% { height: 110px; } }

      /* stock list on the left, chart on the right (also on phones) */
      .st-key-main { direction: ltr; }
      .st-key-main div[data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important; gap: 0.25rem !important;
      }
      .st-key-main div[data-testid="stColumn"],
      .st-key-main div[data-testid="column"] { min-width: 0 !important; }
      .st-key-main div[data-testid="stColumn"]:first-child,
      .st-key-main div[data-testid="column"]:first-child {
        flex: 0 0 66px !important; width: 66px !important;
      }
      .st-key-main div[data-testid="stColumn"]:last-child,
      .st-key-main div[data-testid="column"]:last-child {
        flex: 1 1 0 !important;
      }
      .st-key-chart { direction: ltr; gap: 0.35rem !important; }
      .st-key-chart [data-testid="stVerticalBlock"] { gap: 0.35rem; }

      /* the page decides the chart height so it fills the screen */
      .st-key-chart iframe {
        height: calc(100vh - 215px) !important;
        height: calc(100dvh - 215px) !important;
        min-height: 300px !important;
      }
      .st-key-chart div:has(> iframe),
      .st-key-chart [data-testid="stElementContainer"]:has(iframe) {
        height: auto !important;
      }

      /* bottom row: Scanner / Indicators / Recommendations */
      .st-key-ctrl { direction: ltr; }
      .st-key-main .st-key-ctrl div[data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important; gap: 0.3rem !important;
      }
      .st-key-main .st-key-ctrl div[data-testid="stColumn"],
      .st-key-main .st-key-ctrl div[data-testid="column"],
      .st-key-main .st-key-ctrl div[data-testid="stColumn"]:first-child,
      .st-key-main .st-key-ctrl div[data-testid="column"]:first-child,
      .st-key-main .st-key-ctrl div[data-testid="stColumn"]:last-child,
      .st-key-main .st-key-ctrl div[data-testid="column"]:last-child {
        flex: 0 0 auto !important; width: auto !important;
      }
      .st-key-ctrl button {
        padding: 2px 10px; min-height: 0; font-size: 0.78rem;
        background: #1c2029; border: 1px solid #3a3f4b; color: #fafafa;
      }
      [data-testid="stPopoverBody"] { direction: ltr; background: #14171f; }
      [data-testid="stPopoverBody"] button {
        width: 100%; min-height: 34px; padding: 2px 8px; font-size: 0.8rem;
        background: #1c2029; border: 1px solid #3a3f4b; color: #fafafa;
      }
      [data-testid="stPopoverBody"] button[kind="primary"],
      [data-testid="stPopoverBody"] [data-testid="stBaseButton-primary"] {
        background: #1f6feb; border-color: #1f6feb; color: #ffffff;
      }
      /* close (X) button at the top-right of every dropdown */
      [data-testid="stPopoverBody"] [class*="st-key-xclose"] {
        display: flex; justify-content: flex-end;
      }
      [data-testid="stPopoverBody"] [class*="st-key-xclose"] button {
        width: 30px; min-height: 28px; padding: 0; font-size: 0.9rem;
      }

      /* hidden container for the helper script (live search, close buttons) */
      .st-key-sj { height: 0; min-height: 0; overflow: hidden; margin: 0; padding: 0; }

      /* small search box above the list */
      .st-key-qbox { margin-bottom: 2px; }
      .st-key-qbox input { font-size: 0.75rem; padding: 4px 6px; }
      .st-key-qbox [data-baseweb="input"], .st-key-qbox [data-baseweb="base-input"],
      .st-key-qbox div[data-testid="stTextInputRootElement"] {
        min-height: 30px; height: 30px;
      }
      .st-key-qbox [data-testid="InputInstructions"] { display: none; }

      /* stock list buttons */
      .st-key-wl { padding-top: 4px; }
      .st-key-wl [data-testid="stVerticalBlock"] { gap: 2px; padding-top: 4px; }
      .st-key-wl .stButton, .st-key-wl [data-testid="stButton"] { width: 100%; }
      .st-key-wl button {
        width: 100%; min-height: 0; padding: 3px 1px; border: none;
        background: transparent; color: #fafafa;
      }
      .st-key-wl button p {
        white-space: pre; text-align: center; font-size: 0.68rem;
        line-height: 1.15; margin: 0; color: inherit; overflow: hidden;
      }
      .st-key-wl button[kind="primary"],
      .st-key-wl [data-testid="stBaseButton-primary"] {
        background: rgba(128, 128, 128, 0.30);
      }

      /* recommendations page */
      .st-key-recs { direction: ltr; }
      .rt { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
      .rt th {
        text-align: left; padding: 8px 8px; border-bottom: 1px solid #3a3f4b;
        font-weight: 600; vertical-align: bottom;
      }
      .rt td { padding: 8px 8px; border-bottom: 1px solid #22262f; vertical-align: top; }
      .rt .dim { opacity: 0.6; font-size: 0.75rem; }
      .rt .up { color: #26a69a; font-weight: 600; }
      .rt .dn { color: #ef5350; font-weight: 600; }
    </style>
    """,
    unsafe_allow_html=True,
)


def loader_html(text=""):
    t = f"<div class='ld-t'>{text}</div>" if text else ""
    return "<div class='ld'><span></span><span></span><span></span></div>" + t


def placeholder_html():
    return (
        "<div class='ph'><div class='ld'><span></span><span></span><span></span>"
        "<span></span><span></span></div></div>"
    )


# ---------------------------------------------------------------- stocks
RAW_STOCKS = """
COMI|Commercial International Bank (CIB)
SWDY|El Sewedy Electric
ETEL|Telecom Egypt
TMGH|Talaat Moustafa Group
EGAL|Egypt Aluminum
QNBE|Qatar National Bank Egypt
HDBK|Housing & Development Bank
MFPC|Misr Fertilizer (MOPCO)
EAST|Eastern Company
ESRS|Ezz Steel
ABUK|Abu Qir Fertilizers
ALCN|Alexandria Container & Cargo
ORAS|Orascom Construction
EFIH|e-finance
BQDC|Banque du Caire
EMFD|Emaar Misr
ADIB|Abu Dhabi Islamic Bank Egypt
FWRY|Fawry
CANA|Suez Canal Bank
EFID|Edita Food
GPPL|Golden Pyramids Plaza
SCTS|Suez Canal Tech Settling
VLMRA|Valmore Holding
ORHD|Orascom Development Egypt
HRHO|EFG Holding
JUFO|Juhayna
HALN|MNT Tech Holding (Halan)
PHDC|Palm Hills
BIOC|GlaxoSmithKline Egypt
FAIT|Faisal Islamic Bank
OCDI|SODIC
CIEB|Credit Agricole Egypt
HELI|Heliopolis Housing
EXPA|Export Development Bank
FERC|Ferchem Misr
RAYA|Raya Holding
SCEM|Sinai Cement
ARCC|Arabian Cement
GBCO|GB Corp
CCAP|QALA Financial
BTFH|Beltone Holding
IRON|Egyptian Iron & Steel
CIRA|CIRA Education
CLHO|Cleopatra Hospitals
EGCH|Egyptian Chemical Industries (Kima)
VALU|valU
TAQA|TAQA Arabia
MBSC|Misr Beni Suef Cement
EGSA|Nilesat
PHAR|EIPICO
MOIL|Maridive & Oil Services
MCQE|Misr Cement Qena
SAUD|Al Baraka Bank Egypt
AMOC|Alexandria Mineral Oils
ORWE|Oriental Weavers
SKPC|Sidi Kerir Petrochemicals
UBEE|The United Bank
EFIC|Egyptian Financial & Industrial
NIPH|Nile Pharmaceuticals
MTIE|MM Group
TALM|Taaleem
MASR|Madinet Masr
EGBE|Egyptian Gulf Bank
POUL|Cairo Poultry
EGTS|Egyptian Resorts
ATQA|Misr National Steel (Ataqa)
MHOT|Misr Hotels
BINV|B Investments
CSAG|Canal Shipping Agencies
RMDA|Rameda
ISPH|Ibnsina Pharma
CICH|CI Capital
NAPR|National Printing
AMES|Alexandria New Medical Center
MIPH|Minapharm
AMIA|Arab Moltaqa Investments
MPRC|Egyptian Media Production City
CPCI|Kahira Pharmaceuticals
MOIN|Mohandes Insurance
OIH|Orascom Investment Holding
OLFI|Obour Land
IFAP|International Agricultural Crops
MPCI|Memphis Pharmaceuticals
BONY|Bonyan
PHTV|Pyramisa Hotels
SUGR|Delta Sugar
AXPH|Alexandria Pharmaceuticals
EGAS|Egypt Gas
DOMT|Arabian Food (Domty)
PRDC|Pioneers Properties
ISMQ|Iron & Steel for Mines
ZMID|Zahraa El Maadi
SPHT|El Shams Pyramids Hotels
ARAB|Arab Developers
GOUR|Gourmet Egypt
ENGC|ICON Engineering
AJWA|AJWA Food
ELEC|Electro Cable
SPIN|Alexandria Spinning
ACAP|A Capital
MICH|Misr Chemical
OCPH|October Pharma
GSSC|General Silos & Storage
CNFN|Contact Financial
MCRO|Macro Group Pharma
AFMC|Alexandria Flour Mills
NINH|Nozha Hospital
SAIB|SAIB Bank
KORA|Korra Energy
SDTI|Sharm Dreams
SVCE|South Valley Cement
KABO|El-Nasr Clothing (Kabo)
DSCW|Dice Garments
WCDF|Middle & West Delta Flour
ACGC|Arabia Cotton Ginning
AMER|Amer Group
UEFM|Upper Egypt Mills
UNIT|United Housing
OFH|OB Financial Holding
MFSC|Egypt Free Shops
KZPC|Kafr El Zayat Pesticides
INFI|Ismailia National Food
LCSW|Lecico Egypt
ADCI|Arab Drug Company
ALRA|Atlas Investment & Food
ICFC|Intl Fertilizers & Chemicals
GDWA|Gadwa Industrial
ELKA|Cairo Housing
CFGH|Concrete Fashion
NAHO|Naeem Holding
GPIM|GPI Urban Growth
ZEOT|Extracted Oil
ETRS|Egytrans
ELSH|Al-Shams Housing
ACTF|Act Financial
ACAMD|Arab Asset Management
CRST|Creast Mark
EDFM|East Delta Flour
ATLC|Al Tawfeek Leasing
ASCM|ASCOM Mining
SMFR|Samad Misr (Egyfert)
DAPH|Development & Engineering Consultants
MPCO|Mansoura Poultry
GTWL|Golden Textiles
SNFC|Sharkia Food Security
ISMA|Ismailia Misr Poultry
PHGC|Premium Healthcare
CEFM|Middle Egypt Flour
MOSC|Misr Oils & Soap
MENA|Mena Touristic & Real Estate
ICID|Intl Investment & Development
NARE|Naeem Real Estate
EALR|Arab Land Reclamation
IDRE|Ismailia Development
RACC|Raya Customer Experience
AALR|General Land Reclamation
ECAP|Al Ezz Ceramics
MILS|North Cairo Flour
WKOL|Wadi Kom Ombo
DEIN|Delta Insurance
ADPC|Arab Dairy
NCCW|Nasr Civil Works
EHDR|Egyptians for Housing
GGRN|Go Green
SCFM|South Cairo Flour
KRDI|AlKhair River
MAAL|Marseille Almasreia
DTPP|Delta Printing & Packaging
SIPC|Sabaa Pharma
AIHC|Arabia Investments
NDRL|National Drilling
ASPI|Aspire Capital
ODIN|ODIN Investments
GGCC|Giza General Contracting
CAED|Cairo Educational Services
SEIG|Saudi Egyptian Investment
CERA|Arab Ceramic
UEGC|El-Saeed Contracting
MBEG|MB Engineering
GTEX|GTEX
POCO|Port Said Containers
IEEC|Industrial & Engineering Projects
NHPS|National Housing Syndicates
PRCL|General Ceramic & Porcelain
OBRI|El-Ebour Real Estate
LUTS|Lotus Agricultural
COSG|Cairo Oil & Soap
MEPA|Medical Packaging
ALUM|Arab Aluminum
RUBX|Rubex
TANM|Tanmiya Real Estate
PRMH|Prime Holding
EBSC|Osool ESB Securities
ICLE|Intl Leasing
MEGM|Middle East Glass
AIDC|Arabia Investment & Development
AFDI|Al Ahly Development
RTVC|Remco Tourism
TWSA|Tawasoa Factoring
UNIP|Universal Paper
APSW|Unirab Polvara
TYCN|Tycoon Holding
RAKT|Rakta Paper
AMII|Arabian Metal Industries
RREI|Arab Real Estate
EASB|Egyptian Arabian Brokerage
KWIN|El Kahera Investment
ROTO|Rowad Tourism
SPMD|Speed Medical
EEII|Arab Engineering Industries
FCMD|Intl Medical Industries
MOED|Egyptian Modern Education
CCRS|Gulf Canadian Real Estate
AREH|Real Estate Egyptian Consortium
EPCO|Egypt for Poultry
GRCA|Grand Capital
ELNA|El Nasr Agricultural Crops
TRTO|Trans Oceans Tours
GIHD|Gharbia Islamic Housing
MMAT|Marsa Marsa Alam
ELWA|El Wadi Investment
DGTZ|Digitize
DCCC|Damietta Container
NEDA|Northern Upper Egypt Dev
EPPK|El Ahram Printing
GMCI|GMC Group
EOSB|El Orouba Brokerage
CPME|Catalyst Partners
COPR|Copper Commercial
EKHO|Egypt Kuwait Holding
"""

# Arabic names are only used to make the search box understand Arabic
AR_NAMES = {
    "COMI": "البنك التجاري الدولي",
    "SWDY": "السويدي إليكتريك",
    "ETEL": "المصرية للاتصالات",
    "TMGH": "طلعت مصطفى",
    "EGAL": "مصر للألومنيوم",
    "QNBE": "بنك قطر الوطني",
    "HDBK": "بنك التعمير والإسكان",
    "MFPC": "موبكو",
    "EAST": "الشرقية إيسترن",
    "ESRS": "حديد عز",
    "ABUK": "أبو قير للأسمدة",
    "ALCN": "الإسكندرية لتداول الحاويات",
    "ORAS": "أوراسكوم كونستراكشون",
    "EFIH": "إي فاينانس",
    "BQDC": "بنك القاهرة",
    "EMFD": "إعمار مصر",
    "ADIB": "مصرف أبوظبي الإسلامي",
    "FWRY": "فوري",
    "CANA": "بنك قناة السويس",
    "EFID": "إيديتا",
    "ORHD": "أوراسكوم للتنمية",
    "HRHO": "هيرميس",
    "JUFO": "جهينة",
    "PHDC": "بالم هيلز",
    "OCDI": "سوديك",
    "CIEB": "كريدي أجريكول",
    "HELI": "مصر الجديدة للإسكان",
    "CLHO": "كليوباترا للمستشفيات",
    "TAQA": "طاقة عربية",
    "ORWE": "النساجون الشرقيون",
    "SKPC": "سيدي كرير للبتروكيماويات",
    "MASR": "مدينة مصر للإسكان",
    "CCAP": "القلعة",
    "EKHO": "القابضة المصرية الكويتية",
    "AMOC": "الإسكندرية للزيوت المعدنية",
    "PHAR": "إيبيكو",
    "EGSA": "نايل سات",
    "VALU": "فاليو",
    "ISPH": "ابن سينا فارما",
    "RMDA": "رميدا",
}

SYMBOLS = []
NAMES = {}
SEARCH_MAP = {}
for line in RAW_STOCKS.strip().splitlines():
    sym, en = line.split("|", 1)
    sym = sym.strip()
    SYMBOLS.append(sym)
    NAMES[sym] = en
    SEARCH_MAP[sym] = f"{sym} {en} {AR_NAMES.get(sym, '')}".lower()


# ---------------------------------------------------------------- data loading
def _clean(f):
    f = f[["Open", "High", "Low", "Close", "Volume"]].dropna(
        subset=["High", "Low", "Close"]
    )
    f = f.copy()
    f["Volume"] = f["Volume"].fillna(0)
    f = f[~f.index.duplicated(keep="last")]
    idx = f.index
    if getattr(idx, "tz", None) is not None:
        f.index = idx.tz_convert("Africa/Cairo").tz_localize(None)
    return f


@st.cache_data(ttl=300, show_spinner=False)
def load_prices(ticker: str, interval: str, period: str) -> pd.DataFrame:
    try:
        df = yf.Ticker(ticker).history(
            period=period, interval=interval, auto_adjust=False
        )
    except Exception:  # noqa: BLE001
        return pd.DataFrame()
    if df is None or df.empty:
        return pd.DataFrame()
    return _clean(df)


@st.cache_data(ttl=300, show_spinner=False)
def load_intraday(ticker: str) -> pd.DataFrame:
    """Last 5 days in 15-min candles: used to refresh the last daily candle."""
    try:
        df = yf.Ticker(ticker).history(period="5d", interval="15m", auto_adjust=False)
    except Exception:  # noqa: BLE001
        return pd.DataFrame()
    if df is None or df.empty:
        return pd.DataFrame()
    return _clean(df)


def patch_daily(d, intr):
    """Update the last daily candle (or append a new day) from 15-min data."""
    if d is None or len(d) == 0 or intr is None or len(intr) == 0:
        return d
    days = intr.index.normalize()
    g = intr.groupby(days)
    agg = pd.DataFrame(
        {
            "Open": g["Open"].first(),
            "High": g["High"].max(),
            "Low": g["Low"].min(),
            "Close": g["Close"].last(),
            "Volume": g["Volume"].sum(),
        }
    )
    d = d.copy()
    last_day = d.index[-1].normalize()
    cols = {c: d.columns.get_loc(c) for c in d.columns}
    for day, row in agg.iterrows():
        if day < last_day:
            continue
        if day == last_day:
            d.iat[-1, cols["Close"]] = row["Close"]
            d.iat[-1, cols["High"]] = max(d.iat[-1, cols["High"]], row["High"])
            d.iat[-1, cols["Low"]] = min(d.iat[-1, cols["Low"]], row["Low"])
            d.iat[-1, cols["Volume"]] = max(d.iat[-1, cols["Volume"]], row["Volume"])
        else:
            d.loc[day] = [
                row["Open"], row["High"], row["Low"], row["Close"], row["Volume"],
            ]
    return d.sort_index()


def egx_week_key(idx):
    """EGX trades Sunday-Thursday: shift one day so Sunday starts the week."""
    return (idx + pd.Timedelta(days=1)).to_period("W")


def weekly_from_daily(d):
    """Weekly candles built from daily candles (EGX week: Sun-Thu)."""
    if d is None or len(d) == 0:
        return None
    key = egx_week_key(d.index)
    g = d.groupby(key)
    w = pd.DataFrame(
        {
            "Open": g["Open"].first(),
            "High": g["High"].max(),
            "Low": g["Low"].min(),
            "Close": g["Close"].last(),
            "Volume": g["Volume"].sum(),
        }
    )
    ser = d.index.to_series()
    w["start"] = ser.groupby(key).min()
    w["end"] = ser.groupby(key).max()
    return w


def weekly_ohlc(d):
    w = weekly_from_daily(d)
    if w is None:
        return None
    out = w[["Open", "High", "Low", "Close", "Volume"]].copy()
    out.index = pd.DatetimeIndex(w["start"].values)
    return out


def calc_poc(high, low, vol, bins=POC_BINS):
    """POC: the price level that traded the largest volume."""
    ok = np.isfinite(high) & np.isfinite(low) & np.isfinite(vol) & (vol > 0)
    high, low, vol = high[ok], low[ok], vol[ok]
    if len(vol) == 0:
        return None
    pmin, pmax = float(low.min()), float(high.max())
    if not pmax > pmin:
        return round(pmin, 3)
    bh = (pmax - pmin) / bins
    prof = np.zeros(bins)
    for lo_, hi_, v in zip(low, high, vol):
        b0 = min(bins - 1, int((lo_ - pmin) / bh))
        b1 = min(bins - 1, int((hi_ - pmin) / bh))
        if b0 == b1 or hi_ <= lo_:
            prof[b0] += v
            continue
        for j in range(b0, b1 + 1):
            ov = min(hi_, pmin + (j + 1) * bh) - max(lo_, pmin + j * bh)
            if ov > 0:
                prof[j] += v * ov / (hi_ - lo_)
    j = int(np.argmax(prof))
    return round(pmin + (j + 0.5) * bh, 3)


def touches(level, lo, hi):
    """True when the level is inside the candle range (body or wicks)."""
    if level is None or pd.isna(level):
        return False
    tol = level * EMA_TOUCH_TOL_PCT / 100.0
    return (lo - tol) <= level <= (hi + tol)


def levels_from_frames(d):
    """Levels and last-candle info for one stock (from daily candles)."""
    if d is None or len(d) < 5:
        return None
    w = weekly_ohlc(d)
    if w is None or len(w) < 2:
        return None
    close = w["Close"]

    def last_ema(span):
        if len(close) < span:
            return None
        v = close.ewm(span=span, adjust=False, min_periods=span).mean().iloc[-1]
        return None if pd.isna(v) else float(v)

    e100, e50 = last_ema(100), last_ema(50)
    wl, wh = float(w["Low"].iloc[-1]), float(w["High"].iloc[-1])
    wk = w.tail(WEEKLY_POC_LOOKBACK)
    dk = d.tail(DAILY_POC_LOOKBACK)
    dk2 = d.tail(DAILY_POC126_LOOKBACK)
    lv = {
        "c": float(close.iloc[-1]),
        "dc": float(d["Close"].iloc[-1]),
        "e100": e100,
        "e50": e50,
        "t100": touches(e100, wl, wh),
        "t50": touches(e50, wl, wh),
        "pw": calc_poc(
            wk["High"].to_numpy(float),
            wk["Low"].to_numpy(float),
            wk["Volume"].to_numpy(float),
        ),
        "pd": calc_poc(
            dk["High"].to_numpy(float),
            dk["Low"].to_numpy(float),
            dk["Volume"].to_numpy(float),
        ),
        "pd126": calc_poc(
            dk2["High"].to_numpy(float),
            dk2["Low"].to_numpy(float),
            dk2["Volume"].to_numpy(float),
        ),
        "chg": None,
    }
    if len(d) >= 2:
        lv["chg"] = float((d["Close"].iloc[-1] / d["Close"].iloc[-2] - 1) * 100)
    return lv


def build_hist(d):
    """Compact history used by the weekly recommendations."""
    wt = weekly_from_daily(d)
    close = wt["Close"]
    wt["e100"] = close.ewm(span=100, adjust=False, min_periods=100).mean()
    wt["e50"] = close.ewm(span=50, adjust=False, min_periods=50).mean()
    wt["nthu"] = wt.index.start_time.normalize() + pd.Timedelta(days=3)
    wk = wt[["end", "Low", "High", "Close", "e100", "e50", "nthu"]].tail(70)
    return {"wk": wk, "dc": d["Close"].tail(300)}


def _frame(raw, t):
    try:
        f = raw[t]
    except (KeyError, TypeError):
        return None
    try:
        f = _clean(f)
    except KeyError:
        return None
    return f if len(f) else None


@st.cache_data(ttl=600, show_spinner=False)
def load_scan(symbols: tuple) -> dict:
    tickers = [s + ".CA" for s in symbols]

    def grab(period, interval):
        try:
            return yf.download(
                tickers,
                period=period,
                interval=interval,
                group_by="ticker",
                auto_adjust=False,
                progress=False,
                threads=True,
            )
        except Exception:  # noqa: BLE001
            return None

    dy = grab(DAILY_PERIOD, "1d")
    it = grab("5d", "15m") if USE_INTRADAY_PATCH else None
    out = {}
    if dy is None or dy.empty:
        return out
    for s in symbols:
        t = s + ".CA"
        d = _frame(dy, t)
        if d is None or len(d) < 30:
            continue
        if it is not None and not it.empty:
            i = _frame(it, t)
            if i is not None:
                d = patch_daily(d, i)
        lv = levels_from_frames(d)
        if lv:
            lv["hist"] = build_hist(d)
            out[s] = lv
    return out


@st.cache_data(ttl=300, show_spinner=False)
def chart_bundle(ticker: str):
    """Chart data for one stock: weekly candles (built from daily) + levels."""
    d = load_prices(ticker, "1d", DAILY_PERIOD)
    if d is None or len(d) < 10:
        return None
    it = load_intraday(ticker) if USE_INTRADAY_PATCH else pd.DataFrame()
    live = bool(len(it))
    d = patch_daily(d, it) if live else d
    w = weekly_ohlc(d)
    lv = levels_from_frames(d)
    stamp = it.index[-1] if live else d.index[-1]
    return {"w": w, "lv": lv, "stamp": stamp, "live": live}


def vwap_year(w):
    """VWAP (not anchored): resets every year, source hlc3, no bands."""
    tp = (w["High"] + w["Low"] + w["Close"]) / 3.0
    pv = tp * w["Volume"]
    yrs = w.index.year
    cpv = pv.groupby(yrs).cumsum()
    cv = w["Volume"].groupby(yrs).cumsum()
    return cpv / cv.where(cv > 0)


# ---------------------------------------------------------------- book value (BV)
@st.cache_resource
def bv_store():
    return {"data": {}, "tried": {}, "running": False}


def _fetch_bv(sym):
    try:
        info = yf.Ticker(sym + ".CA").info
        v = info.get("bookValue") if info else None
        if v is None:
            return None
        v = float(v)
        return v if (np.isfinite(v) and v > 0) else None
    except Exception:  # noqa: BLE001
        return None


def _bv_worker(store, symbols):
    from concurrent.futures import ThreadPoolExecutor

    try:
        with ThreadPoolExecutor(max_workers=6) as ex:
            for sym, v in zip(symbols, ex.map(_fetch_bv, symbols)):
                store["tried"][sym] = time.time()
                if v is not None:
                    store["data"][sym] = v
    finally:
        store["running"] = False


def ensure_bv(symbols):
    """Starts loading book values in the background (once)."""
    store = bv_store()
    now = time.time()
    todo = [
        s
        for s in symbols
        if s not in store["data"] and now - store["tried"].get(s, 0) > 6 * 3600
    ]
    if todo and not store["running"]:
        store["running"] = True
        threading.Thread(target=_bv_worker, args=(store, todo), daemon=True).start()
    return store


def load_bv_file():
    """Optional bv.csv next to app.py: two columns (symbol, book value)."""
    try:
        p = Path(__file__).parent / "bv.csv"
        if not p.exists():
            return {}
        df = pd.read_csv(p)
        out = {}
        for _, r in df.iterrows():
            s = str(r.iloc[0]).strip().upper()
            v = float(r.iloc[1])
            if s and v > 0:
                out[s] = v
        return out
    except Exception:  # noqa: BLE001
        return {}


BV_FILE = load_bv_file()


def bv_for(sym, price=None):
    if sym in BV_MANUAL:
        return float(BV_MANUAL[sym])
    if sym in BV_FILE:
        return float(BV_FILE[sym])
    v = bv_store()["data"].get(sym)
    if v is None or v <= 0:
        return None
    if price and price > 0:
        r = v / price
        if r > BV_MAX_RATIO or r < BV_MIN_RATIO:
            return None  # suspicious value
    return float(v)


# ---------------------------------------------------------------- Scanner (BV, EMA100, EMA50)
SCAN = {}  # filled after the UI is shown


def ensure_scan():
    global SCAN
    SCAN = load_scan(tuple(SYMBOLS))
    if not SCAN:
        load_scan.clear()  # do not cache an empty result
    return ensure_bv(SYMBOLS)


KEYS3 = ["bv", "e100", "e50"]
SCAN_ITEMS = [("bv", "BV"), ("e100", "EMA100"), ("e50", "EMA50")]
DOT_COLOR = {"bv": "blue", "e100": "red", "e50": "green"}


def price_of(lv):
    return lv.get("dc") or lv["c"]


def element_ok(sym, k):
    """Is this scanner element clearly met for this stock?"""
    lv = SCAN.get(sym)
    if not lv:
        return False
    if k == "bv":
        price = price_of(lv)
        b = bv_for(sym, price)
        return bool(b and price < b)
    return bool(lv.get("t100" if k == "e100" else "t50"))


def rank_symbols(selected):
    sel = [k for k in KEYS3 if k in selected]
    if not sel:
        return list(SYMBOLS)  # no ordering until a scanner button is used
    rows = []
    for i, s in enumerate(SYMBOLS):
        matches = sum(1 for k in sel if element_ok(s, k))
        bvk = 0.0
        if "bv" in sel:
            lv = SCAN.get(s)
            if lv:
                price = price_of(lv)
                b = bv_for(s, price)
                if b and price < b:
                    bvk = -(b - price)  # bigger gap in favour of BV first
        rows.append((-matches, bvk, i, s))
    rows.sort()
    if HIDE_NON_MATCHING:
        return [r[3] for r in rows if r[0] < 0]
    return [r[3] for r in rows]


def dots_for(sym):
    """Three circles under every stock: BV, EMA100, EMA50.
    Colored only for the scanner buttons that are pressed and met."""
    sel = st.session_state.get("scan_sel", [])
    out = []
    for k in KEYS3:
        if k in sel and element_ok(sym, k):
            out.append(f":{DOT_COLOR[k]}[●]")
        else:
            out.append(":gray[○]")
    return " ".join(out)


def toggle_scan(key):
    sel = list(st.session_state.get("scan_sel", []))
    if key in sel:
        sel.remove(key)
    else:
        sel.append(key)
    st.session_state["scan_sel"] = sel


def clear_scan():
    st.session_state["scan_sel"] = []


def fmt_price(p):
    return f"{p:.3f}" if p < 1 else f"{p:.2f}"


def fmt(sym: str) -> str:
    lv = SCAN.get(sym)
    if not lv:
        return f"{sym}\n:gray[—]\n:gray[—]\n:blue[BV]\n:gray[—]\n{dots_for(sym)}"
    price = price_of(lv)
    pct = lv.get("chg")
    if pct is None:
        line_pct = ":gray[—]"
    else:
        color = "green" if pct > 0 else "red" if pct < 0 else "gray"
        line_pct = f":{color}[{pct:+.2f}%]"
    bv = bv_for(sym, price)
    line_bv = f":blue[{fmt_price(bv)}]" if bv else ":gray[—]"
    return (
        f"{sym}\n{fmt_price(price)}\n{line_pct}\n:blue[BV]\n{line_bv}\n{dots_for(sym)}"
    )


# ---------------------------------------------------------------- state
for _k, _v in (
    ("sym", None),
    ("full", False),
    ("scan_sel", []),
    ("page", "chart"),
):
    if _k not in st.session_state:
        st.session_state[_k] = _v


def toggle_full():
    st.session_state["full"] = not st.session_state["full"]


def open_recs():
    st.session_state["page"] = "recs"


def close_recs():
    st.session_state["page"] = "chart"


# ---------------------------------------------------------------- weekly recommendations
def d8(ts):
    return pd.Timestamp(ts).strftime("%d/%m/%y")


def compute_recs():
    """Top picks for every completed EGX week, recomputed from history.
    Selection = BV + EMA100 + EMA50 (same rules as the Scanner)."""
    now = pd.Timestamp.now(tz="Africa/Cairo")
    today = now.tz_localize(None).normalize()
    after_close = now.hour >= 15

    keys = set()
    for lv in SCAN.values():
        h = lv.get("hist")
        if h is not None:
            keys.update(h["wk"].index)
    keys = sorted(keys)

    def complete(k):
        nthu = k.start_time.normalize() + pd.Timedelta(days=3)
        return nthu < today or (nthu == today and after_close)

    done = [k for k in keys if complete(k)][-RECS_WEEKS:]
    recs = []
    for k in done:
        cands, ends = [], []
        for i, s in enumerate(SYMBOLS):
            lv = SCAN.get(s)
            h = lv.get("hist") if lv else None
            if h is None or k not in h["wk"].index:
                continue
            row = h["wk"].loc[k]
            ends.append(row["end"])
            price = float(row["Close"])
            flags = []
            disc = 0.0
            b = bv_for(s, price)
            if b and price < b:
                flags.append("BV")
                disc = (b - price) / price * 100
            if touches(row["e100"], float(row["Low"]), float(row["High"])):
                flags.append("EMA100")
            if touches(row["e50"], float(row["Low"]), float(row["High"])):
                flags.append("EMA50")
            if flags:
                cands.append((-len(flags), -disc, i, s, price, flags))
        if not ends:
            continue
        cands.sort()
        D = max(ends)
        k_next = k + 1
        nthu_next = k_next.start_time.normalize() + pd.Timedelta(days=3)
        picks = []
        for _, _, _, s, price, flags in cands[:RECS_TOP_N]:
            h = SCAN[s]["hist"]
            dc = h["dc"]
            sub = dc[(dc.index > D) & (dc.index <= nthu_next)]
            wclose = None
            if complete(k_next) and k_next in h["wk"].index:
                wclose = float(h["wk"].loc[k_next, "Close"])
            picks.append(
                {
                    "sym": s,
                    "price": price,
                    "flags": flags,
                    "days": [(d, float(v)) for d, v in sub.items()],
                    "wclose": wclose,
                }
            )
        recs.append({"D": D, "next": nthu_next, "picks": picks})
    recs.reverse()  # latest first
    return recs


def pct_html(close, base):
    pct = (close / base - 1) * 100
    cls = "up" if pct >= 0 else "dn"
    return f"{fmt_price(close)} <span class='{cls}'>{pct:+.2f}%</span>"


def recs_html(rec):
    last_day = None
    for p in rec["picks"]:
        if p["days"]:
            dd = p["days"][-1][0]
            last_day = dd if last_day is None else max(last_day, dd)
    mid_title = f"Daily close<br>{d8(last_day)}" if last_day is not None else "Daily close<br>—"
    html = [
        "<table class='rt'><tr>",
        f"<th>Weekly close<br>{d8(rec['D'])}</th>",
        f"<th>{mid_title}</th>",
        f"<th>Weekly close<br>{d8(rec['next'])}</th>",
        "</tr>",
    ]
    for p in rec["picks"]:
        s = p["sym"]
        left = (
            f"<b>{s}</b> <span class='dim'>{NAMES.get(s, '')}</span><br>"
            f"<span class='dim'>{fmt_price(p['price'])} · {' · '.join(p['flags'])}</span>"
        )
        mid = pct_html(p["days"][-1][1], p["price"]) if p["days"] else "—"
        right = pct_html(p["wclose"], p["price"]) if p["wclose"] is not None else "—"
        html.append(f"<tr><td>{left}</td><td>{mid}</td><td>{right}</td></tr>")
    html.append("</table>")
    return "".join(html)


def render_recs_page():
    with st.container(key="recs"):
        st.button("← Back", key="recs_back", on_click=close_recs)
        st.markdown(
            "<h3 style='margin:6px 0 10px 0;'>Weekly Recommendations &amp; Results</h3>",
            unsafe_allow_html=True,
        )
        recs = compute_recs()
        if not recs:
            st.info("No recommendations yet.")
            return
        labels = [d8(r["D"]) + (" (latest)" if i == 0 else "") for i, r in enumerate(recs)]
        choice = st.selectbox("Archive", labels, index=0, key="recs_sel")
        rec = recs[labels.index(choice)]
        if not rec["picks"]:
            st.info("No stock met the conditions that week.")
        else:
            st.markdown(recs_html(rec), unsafe_allow_html=True)
            days = sorted({d for p in rec["picks"] for d, _ in p["days"]})
            if days:
                with st.expander("Daily history"):
                    data = {}
                    for d in days:
                        col = []
                        for p in rec["picks"]:
                            v = dict(p["days"]).get(d)
                            col.append("—" if v is None else f"{(v / p['price'] - 1) * 100:+.2f}%")
                        data[d8(d)] = col
                    st.dataframe(
                        pd.DataFrame(data, index=[p["sym"] for p in rec["picks"]]),
                        use_container_width=True,
                    )
        st.caption(
            "Picked once a week at the final close of the last trading day, using BV, EMA100 and EMA50 "
            "(same rules as the Scanner). Changes are measured from the recommendation close. "
            "Past weeks are recomputed from price history using the latest available BV."
        )


# ---------------------------------------------------------------- chart (custom touch JS)
CHART_TEMPLATE = r"""
<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
<style>
  html, body { margin: 0; padding: 0; background: transparent; overflow: hidden; }
  #c { width: 100%; height: __H__px; touch-action: none; }
  #c * { touch-action: none; }
  .btns { position: absolute; top: 8px; left: 4px; display: flex; gap: 4px; z-index: 10; }
  .btns button {
    min-width: 34px; height: 26px; border-radius: 6px;
    border: 1px solid rgba(160,160,160,0.5);
    background: rgba(128,128,128,0.22); color: #e6e6e6;
    font: 13px sans-serif; line-height: 1; padding: 0 4px;
    touch-action: manipulation;
  }
  .cl { position: absolute; background: #ffffff; display: none; pointer-events: none; z-index: 8; }
  .cl.v { width: 1px; }
  .cl.h { height: 1px; }
  .cb {
    position: absolute; display: none; background: #ffffff; color: #111111;
    font: 600 11px sans-serif; padding: 2px 4px; border-radius: 2px;
    pointer-events: none; z-index: 9; white-space: nowrap;
  }
</style>
<script src="https://cdn.jsdelivr.net/npm/plotly.js-dist-min@2.35.2/plotly.min.js"></script>
</head>
<body>
<div id="c"></div>
<div class="btns">
  <button id="hplus">&#8596;+</button>
  <button id="hminus">&#8596;&minus;</button>
  <button id="vplus">&#8597;+</button>
  <button id="vminus">&#8597;&minus;</button>
</div>
<div class="cl v" id="clv"></div>
<div class="cl h" id="clh"></div>
<div class="cb" id="cbp"></div>
<div class="cb" id="cbt"></div>
<script>
(function () {
  var D = __DATA__;
  var gd = document.getElementById('c');
  if (typeof Plotly === 'undefined') {
    gd.innerHTML = '<p style="color:#999;font:14px sans-serif;padding:12px">Could not load the chart library. Check your connection.</p>';
    return;
  }

  // the chart takes the height the page gave to the frame
  function fit() { gd.style.height = window.innerHeight + 'px'; }
  fit();

  function byId(i) { return document.getElementById(i); }
  function ls(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function lset(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function pad2(v) { return (v < 10 ? '0' : '') + v; }

  var n = D.o.length, DEC = D.dec, SYM = D.sym;
  var RIGHT_PX = __GAP__;
  var MR = 44;
  var nview = Math.min(D.nview, n);
  var idx = D.o.map(function (_, i) { return i; });
  var vcol = idx.map(function (i) { return D.c[i] >= D.o[i] ? D.up : D.down; });
  var fg = '#d0d0d0';
  var grid = 'rgba(255,255,255,0.09)';
  var C_E100 = '#ff3b3b', C_E50 = '#00e676', C_PW = '#ffffff', C_PD = '#ffd600';
  var C_PD126 = '#ff9100', C_VWAP = '#2196f3';
  var MN = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun',
            'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec'];

  // POC lines: short name (W / D / D-126) with the price under it, smaller font
  var POC = [
    { name: 'W', col: C_PW, val: D.pw, side: 'left' },
    { name: 'D', col: C_PD, val: D.pd, side: 'right' }
  ];
  if (D.ind.poc126 && D.pd126 !== null && D.pd126 !== undefined) {
    POC.push({ name: 'D-126', col: C_PD126, val: D.pd126, side: 'mid' });
  }

  // ---------- view state (saved so it survives page refreshes)
  var VKEY = 'egxv_' + SYM;
  function loadView() {
    try {
      var s = JSON.parse(ls(VKEY) || 'null');
      if (s && Date.now() - s.t < 43200000) return s;
    } catch (e) {}
    return null;
  }
  var saveT = null;
  function saveViewSoon() {
    clearTimeout(saveT);
    saveT = setTimeout(function () {
      lset(VKEY, JSON.stringify({ r0: xr[0] - n, r1: xr[1] - n, vs: vscale, yf: yfrac, t: Date.now() }));
    }, 400);
  }

  var pw0 = Math.max(100, gd.clientWidth - 4 - MR);
  var padc0 = RIGHT_PX * nview / Math.max(50, pw0 - RIGHT_PX);
  var xr = [n - 0.5 - nview, n - 0.5 + padc0];
  var vscale = 1;
  var yfrac = 0;
  var sv = loadView();
  if (sv) { xr = [n + sv.r0, n + sv.r1]; vscale = sv.vs; yfrac = sv.yf; }

  function niceStep(raw) {
    var p = Math.pow(10, Math.floor(Math.log10(raw)));
    var f = raw / p;
    var c = [1, 2, 2.5, 5, 10];
    var s = 1;
    for (var i = 0; i < c.length; i++) { if (c[i] <= f * 1.3) s = c[i]; }
    return s * p;
  }

  function plotW() {
    var l = gd._fullLayout;
    return (l && l.xaxis && l.xaxis._length) || Math.max(100, gd.clientWidth - 4 - MR);
  }
  function plotH() {
    var l = gd._fullLayout;
    return (l && l.yaxis && l.yaxis._length) || Math.max(100, (gd.clientHeight - 90) * 0.74);
  }
  function plotLeft() {
    var l = gd._fullLayout;
    return (l && l.xaxis && l.xaxis._offset) || 4;
  }
  function rightPad() { return RIGHT_PX * (xr[1] - xr[0]) / plotW(); }

  function clampX() {
    var d, maxR = n - 0.5 + rightPad();
    if (xr[1] > maxR) { d = xr[1] - maxR; xr[0] -= d; xr[1] -= d; }
    if (xr[0] < -3) { d = -3 - xr[0]; xr[0] += d; xr[1] += d; }
  }
  clampX();

  // time labels: weeks when candles are wide, months/years when narrow
  function timeTicks(lo, hi) {
    var ppc = plotW() / Math.max(1, hi - lo + 1);
    var tv = [], tt = [], i;
    if (ppc >= 14) {
      var stride = Math.max(1, Math.ceil(46 / ppc));
      var lastY = null;
      for (i = lo; i <= hi; i++) {
        if (i % stride !== 0) continue;
        var t = pad2(D.dy[i]) + '/' + pad2(D.mo[i] + 1);
        if (D.yr[i] !== lastY) { t += '<br><b>' + D.yr[i] + '</b>'; lastY = D.yr[i]; }
        else { t += '<br> '; }
        tv.push(i); tt.push(t);
      }
    } else {
      var opts = [1, 2, 3, 6, 12, 24, 60];
      var m = 60;
      for (var q = 0; q < opts.length; q++) {
        if (ppc * 4.345 * opts[q] >= 52) { m = opts[q]; break; }
      }
      for (i = lo; i <= hi; i++) {
        if (i > 0 && D.yr[i] === D.yr[i - 1] && D.mo[i] === D.mo[i - 1]) continue;
        var ok;
        if (m <= 12) ok = (D.mo[i] % m === 0);
        else if (m === 24) ok = (D.mo[i] === 0 && D.yr[i] % 2 === 0);
        else ok = (D.mo[i] === 0 && D.yr[i] % 5 === 0);
        if (!ok) continue;
        var lab = D.mo[i] === 0 ? '<b>' + D.yr[i] + '</b>' : MN[D.mo[i]];
        tv.push(i); tt.push(lab + '<br> ');
      }
    }
    return { tv: tv, tt: tt };
  }

  // computes everything from the current view state
  function compute() {
    var lo = Math.max(0, Math.ceil(xr[0]));
    var hi = Math.min(n - 1, Math.floor(xr[1]));
    if (hi < lo) return null;
    var mn = Infinity, mx = -Infinity, vm = 0, i;
    for (i = lo; i <= hi; i++) {
      if (D.l[i] < mn) mn = D.l[i];
      if (D.h[i] > mx) mx = D.h[i];
      if (D.v[i] > vm) vm = D.v[i];
    }
    var R = mx - mn;
    if (!(R > 0)) R = Math.abs(mx) * 0.02 || 1;
    var a = mn - 0.06 * R, b = mx + 0.14 * R;
    var c = (a + b) / 2, hh = (b - a) / 2 / vscale;

    // never let the candles leave the screen completely
    var lim1 = (mn + 0.4 * hh - c - hh) / (2 * hh);
    var lim2 = (mx - 0.4 * hh - c + hh) / (2 * hh);
    yfrac = clamp(yfrac, Math.min(lim1, lim2), Math.max(lim1, lim2));
    var ya = c - hh + yfrac * 2 * hh, yb = ya + 2 * hh;

    // price labels: about one every 26 px
    var N = Math.max(5, Math.floor(plotH() / 26));
    var step = niceStep((yb - ya) / N);
    var ytv = [];
    for (var q = Math.ceil(ya / step); q * step <= yb; q++) {
      ytv.push(Math.round(q * step * 1e6) / 1e6);
      if (ytv.length > 80) break;
    }

    var tk = timeTicks(lo, hi);
    return {
      yr: [ya, yb], ytv: ytv,
      y2r: [0, vm > 0 ? vm * 1.15 : 1], tv: tk.tv, tt: tk.tt
    };
  }

  function baseShapes() {
    var s = [];
    POC.forEach(function (p) {
      if (p.val === null || p.val === undefined) return;
      s.push({
        type: 'line', xref: 'paper', x0: 0, x1: 1, yref: 'y', y0: p.val, y1: p.val,
        line: { color: p.col, width: 1.6, dash: 'solid' }, layer: 'above'
      });
    });
    return s;
  }

  // names and prices of the POC lines (no background, they follow the line)
  function buildAnns(ya, yb) {
    var out = [];
    var w = xr[1] - xr[0];
    var padv = (yb - ya) * 0.012;
    POC.forEach(function (p) {
      if (p.val === null || p.val === undefined) return;
      var x, xa;
      if (p.side === 'left') { x = xr[0] + 0.015 * w; xa = 'left'; }
      else if (p.side === 'right') { x = xr[1] - 0.015 * w; xa = 'right'; }
      else { x = xr[0] + 0.55 * w; xa = 'center'; }
      var y = p.val, price = y.toFixed(DEC);
      if (y > yb - padv || y < ya + padv) {
        var up = y > yb - padv;
        out.push({
          xref: 'x', yref: 'y', x: x, y: up ? yb - padv : ya + padv,
          xanchor: xa, yanchor: up ? 'top' : 'bottom', showarrow: false, borderpad: 0,
          text: (up ? '▲ ' : '▼ ') + '<b>' + p.name + ' ' + price + '</b>',
          font: { color: p.col, size: 9 }
        });
      } else {
        out.push({
          xref: 'x', yref: 'y', x: x, y: y, xanchor: xa, yanchor: 'bottom',
          showarrow: false, borderpad: 0, text: '<b>' + p.name + '</b>',
          font: { color: p.col, size: 10 }
        });
        out.push({
          xref: 'x', yref: 'y', x: x, y: y, xanchor: xa, yanchor: 'top',
          showarrow: false, borderpad: 0, text: '<b>' + price + '</b>',
          font: { color: p.col, size: 9 }
        });
      }
    });
    return out;
  }

  var init = compute();

  var traces = [
    {
      type: 'candlestick', x: idx, open: D.o, high: D.h, low: D.l, close: D.c,
      increasing: { line: { color: D.up }, fillcolor: D.up },
      decreasing: { line: { color: D.down }, fillcolor: D.down },
      hoverinfo: 'skip', xaxis: 'x', yaxis: 'y', name: ''
    },
    {
      type: 'bar', x: idx, y: D.v, marker: { color: vcol },
      hoverinfo: 'skip', xaxis: 'x', yaxis: 'y2', name: ''
    },
    {
      type: 'scatter', mode: 'lines', x: idx, y: D.e100,
      line: { color: C_E100, width: 2 }, connectgaps: false,
      hoverinfo: 'skip', xaxis: 'x', yaxis: 'y', name: ''
    },
    {
      type: 'scatter', mode: 'lines', x: idx, y: D.e50,
      line: { color: C_E50, width: 2 }, connectgaps: false,
      hoverinfo: 'skip', xaxis: 'x', yaxis: 'y', name: ''
    }
  ];
  if (D.vwap) {
    traces.push({
      type: 'scatter', mode: 'lines', x: idx, y: D.vwap,
      line: { color: C_VWAP, width: 2 }, connectgaps: false,
      hoverinfo: 'skip', xaxis: 'x', yaxis: 'y', name: ''
    });
  }

  var layout = {
    paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
    font: { color: fg, size: 11 },
    margin: { l: 4, r: MR, t: 46, b: 44 },
    showlegend: false, dragmode: false, hovermode: false,
    shapes: baseShapes(), annotations: [],
    xaxis: {
      domain: [0, 1], anchor: 'y2', range: xr, rangeslider: { visible: false },
      showgrid: false, zeroline: false, tickmode: 'array',
      tickvals: init ? init.tv : [], ticktext: init ? init.tt : [], tickangle: 0
    },
    yaxis: {
      domain: [0.26, 1], anchor: 'x', side: 'right', fixedrange: true,
      gridcolor: grid, zeroline: false, range: init ? init.yr : undefined,
      tickmode: 'array', tickvals: init ? init.ytv : [],
      tickformat: '.' + DEC + 'f', tickfont: { size: 10 }
    },
    yaxis2: {
      domain: [0, 0.22], anchor: 'x', side: 'right', fixedrange: true,
      gridcolor: grid, zeroline: false, tickformat: '.2s', nticks: 3,
      range: init ? init.y2r : undefined, tickfont: { size: 10 }
    }
  };

  var config = {
    responsive: true, displayModeBar: false, displaylogo: false,
    scrollZoom: false, doubleClick: false
  };

  var pend = false;
  function draw() {
    var c = compute();
    if (!c) return;
    Plotly.relayout(gd, {
      'xaxis.range': [xr[0], xr[1]],
      'yaxis.range': c.yr, 'yaxis.tickvals': c.ytv,
      'yaxis2.range': c.y2r,
      'xaxis.tickvals': c.tv, 'xaxis.ticktext': c.tt,
      annotations: buildAnns(c.yr[0], c.yr[1])
    });
    saveViewSoon();
  }
  function schedule() {
    if (pend) return;
    pend = true;
    requestAnimationFrame(function () { pend = false; draw(); });
  }

  Plotly.newPlot(gd, traces, layout, config).then(function () { draw(); });

  // ---------- crosshair (two thin solid white lines, only while pressing)
  var elV = byId('clv'), elH = byId('clh'), elP = byId('cbp'), elT = byId('cbt');
  function dateOf(i) {
    if (i < 0) i = 0;
    if (i <= n - 1) return pad2(D.dy[i]) + '/' + pad2(D.mo[i] + 1) + '/' + D.yr[i];
    var d = new Date(D.yr[n - 1], D.mo[n - 1], D.dy[n - 1] + 7 * (i - (n - 1)));
    return pad2(d.getDate()) + '/' + pad2(d.getMonth() + 1) + '/' + d.getFullYear();
  }
  function showCross(px, py) {
    var a = gd._fullLayout;
    if (!a || !a.xaxis || !a.yaxis2) return;
    var left = a.xaxis._offset, width = a.xaxis._length;
    var top = a.yaxis._offset, pbot = a.yaxis._offset + a.yaxis._length;
    var vbot = a.yaxis2._offset + a.yaxis2._length;
    var xrng = a.xaxis.range, yrng = a.yaxis.range;
    px = clamp(px, left, left + width);
    py = clamp(py, top, pbot);
    var w = xrng[1] - xrng[0];
    var i = clamp(Math.round(xrng[0] + (px - left) / width * w), 0, n - 1);
    var vx = clamp(left + (i - xrng[0]) / w * width, left, left + width);
    var price = yrng[1] - (py - top) / (pbot - top) * (yrng[1] - yrng[0]);
    elV.style.cssText = 'display:block;left:' + vx + 'px;top:' + top + 'px;height:' + (vbot - top) + 'px';
    elH.style.cssText = 'display:block;left:' + left + 'px;top:' + py + 'px;width:' + width + 'px';
    elP.textContent = price.toFixed(DEC);
    elP.style.cssText = 'display:block;left:' + (left + width + 2) + 'px;top:' + (py - 9) + 'px';
    elT.textContent = dateOf(i);
    elT.style.cssText = 'display:block;left:' + (vx - 36) + 'px;top:' + (vbot + 4) + 'px';
  }
  function hideCross() {
    elV.style.display = 'none'; elH.style.display = 'none';
    elP.style.display = 'none'; elT.style.display = 'none';
  }

  // ---------- touch gestures
  function panX(dx) {
    var w = xr[1] - xr[0];
    var d = dx * w / plotW();
    xr = [xr[0] - d, xr[1] - d];
    clampX();
    schedule();
  }
  function panY(dy) {
    yfrac = yfrac + dy / plotH();
    schedule();
  }
  // ratio > 1 = zoom out (candles get narrower), ratio < 1 = zoom in
  function zoomAt(ratio, clientX) {
    var w = xr[1] - xr[0];
    var wasEnd = xr[1] >= n - 0.5 + 0.9 * rightPad();
    var nw = clamp(w * ratio, 8, n + 6);
    if (wasEnd) {
      xr[1] = n - 0.5 + RIGHT_PX * nw / plotW();
      xr[0] = xr[1] - nw;
    } else {
      var rect = gd.getBoundingClientRect();
      var a = clamp((clientX - rect.left - plotLeft()) / plotW(), 0, 1);
      var xa = xr[0] + a * w;
      xr = [xa - a * nw, xa + (1 - a) * nw];
    }
    clampX();
    schedule();
  }

  var ptrs = {};
  var mode = null, lock = null, curId = null;
  var sx = 0, sy = 0, lx = 0, ly = 0, pd = 0, lastTap = 0, downT = 0, lpTimer = null;

  function ids() { return Object.keys(ptrs); }
  function rel(cx, cy) { var r = gd.getBoundingClientRect(); return { x: cx - r.left, y: cy - r.top }; }
  function pdist() {
    var k = ids();
    if (k.length < 2) return 0;
    var a = ptrs[k[0]], b = ptrs[k[1]];
    return Math.hypot(a.x - b.x, a.y - b.y);
  }
  function pmidX() {
    var k = ids();
    return (ptrs[k[0]].x + ptrs[k[1]].x) / 2;
  }

  gd.addEventListener('pointerdown', function (e) {
    ptrs[e.pointerId] = { x: e.clientX, y: e.clientY };
    try { gd.setPointerCapture(e.pointerId); } catch (err) {}
    var c = ids().length;
    clearTimeout(lpTimer);
    if (c === 1) {
      mode = 'drag'; lock = null; curId = e.pointerId;
      sx = lx = e.clientX; sy = ly = e.clientY; downT = Date.now();
      // press and hold without moving = crosshair
      lpTimer = setTimeout(function () {
        if (mode === 'drag' && !lock && ids().length === 1 && ptrs[curId]) {
          mode = 'cross';
          var p = rel(ptrs[curId].x, ptrs[curId].y);
          showCross(p.x, p.y);
        }
      }, 240);
    } else if (c === 2) {
      hideCross(); mode = 'pinch'; pd = pdist();
    }
  }, true);

  gd.addEventListener('pointermove', function (e) {
    if (!ptrs[e.pointerId]) return;
    ptrs[e.pointerId].x = e.clientX;
    ptrs[e.pointerId].y = e.clientY;
    var c = ids().length;
    if (mode === 'cross') {
      var p = rel(e.clientX, e.clientY);
      showCross(p.x, p.y);
      return;
    }
    if (mode === 'drag' && c === 1) {
      if (!lock) {
        var tx = e.clientX - sx, ty = e.clientY - sy;
        if (Math.abs(tx) < 8 && Math.abs(ty) < 8) return;
        clearTimeout(lpTimer);
        lock = Math.abs(tx) >= Math.abs(ty) ? 'x' : 'y';
        lx = e.clientX; ly = e.clientY;
        return;
      }
      var dx = e.clientX - lx, dy = e.clientY - ly;
      lx = e.clientX; ly = e.clientY;
      if (lock === 'x') panX(dx); else panY(dy);
    } else if (mode === 'pinch' && c === 2) {
      var d = pdist();
      if (pd > 0 && d > 0) zoomAt(pd / d, pmidX());
      pd = d;
    }
  }, true);

  function endPtr(e) {
    clearTimeout(lpTimer);
    var isUp = e.type === 'pointerup';
    if (mode === 'cross') {
      hideCross();
    } else if (isUp && mode === 'drag' && !lock && ids().length === 1) {
      var moved = Math.hypot(e.clientX - sx, e.clientY - sy);
      if (moved < 8 && Date.now() - downT < 400) {
        // double tap = reset the vertical position and zoom
        var now = Date.now();
        if (now - lastTap < 320) { yfrac = 0; vscale = 1; schedule(); lastTap = 0; }
        else { lastTap = now; }
      }
    }
    delete ptrs[e.pointerId];
    var k = ids();
    if (k.length === 0) { mode = null; lock = null; }
    else if (k.length === 1) {
      mode = 'drag'; lock = null; curId = +k[0];
      sx = lx = ptrs[k[0]].x; sy = ly = ptrs[k[0]].y; downT = 0;
    }
  }
  gd.addEventListener('pointerup', endPtr, true);
  gd.addEventListener('pointercancel', endPtr, true);

  // mouse wheel (desktop)
  gd.addEventListener('wheel', function (e) {
    e.preventDefault();
    zoomAt(e.deltaY > 0 ? 1.12 : 1 / 1.12, e.clientX);
  }, { passive: false });

  // ---------- the four zoom buttons
  function zoomBtn(f) {
    var w = xr[1] - xr[0];
    var nw = clamp(w * f, 8, n + 6);
    var wasEnd = xr[1] >= n - 0.5 + 0.9 * rightPad();
    if (wasEnd) {
      xr[1] = n - 0.5 + RIGHT_PX * nw / plotW();
      xr[0] = xr[1] - nw;
    } else {
      xr = [xr[1] - nw, xr[1]];
    }
    clampX();
    schedule();
  }
  byId('hplus').addEventListener('click', function () { zoomBtn(1 / 1.3); });
  byId('hminus').addEventListener('click', function () { zoomBtn(1.3); });
  byId('vplus').addEventListener('click', function () {
    vscale = Math.min(8, vscale * 1.25); schedule();
  });
  byId('vminus').addEventListener('click', function () {
    vscale = Math.max(0.4, vscale / 1.25); schedule();
  });

  window.addEventListener('resize', function () {
    fit();
    try { Plotly.Plots.resize(gd); } catch (e) {}
    schedule();
  });
})();
</script>
</body>
</html>
"""


def build_chart_html(symbol: str, w: pd.DataFrame, lv) -> str:
    close = w["Close"]
    e100 = close.ewm(span=100, adjust=False, min_periods=100).mean()
    e50 = close.ewm(span=50, adjust=False, min_periods=50).mean()

    def series(s):
        return [None if pd.isna(v) else round(float(v), 3) for v in s]

    ind_vwap = bool(st.session_state.get("ind_vwap", False))
    ind_poc = bool(st.session_state.get("ind_poc126", False))
    last = float(close.iloc[-1])
    lv = lv or {}
    payload = {
        "sym": symbol,
        "yr": [int(v) for v in w.index.year],
        "mo": [int(v) - 1 for v in w.index.month],
        "dy": [int(v) for v in w.index.day],
        "o": w["Open"].round(3).tolist(),
        "h": w["High"].round(3).tolist(),
        "l": w["Low"].round(3).tolist(),
        "c": w["Close"].round(3).tolist(),
        "v": w["Volume"].fillna(0).round(0).tolist(),
        "e100": series(e100),
        "e50": series(e50),
        "vwap": series(vwap_year(w)) if ind_vwap else None,
        "pw": lv.get("pw"),
        "pd": lv.get("pd"),
        "pd126": lv.get("pd126"),
        "ind": {"vwap": ind_vwap, "poc126": ind_poc},
        "dec": 3 if last < 1 else 2,
        "nview": N_VIEW,
        "up": UP,
        "down": DOWN,
    }
    html = CHART_TEMPLATE.replace("__DATA__", json.dumps(payload))
    html = html.replace("__H__", str(FALLBACK_H))
    html = html.replace("__GAP__", str(RIGHT_GAP_PX))
    return html


# ---------------------------------------------------------------- chart panel
def draw_panel():
    symbol = st.session_state.get("sym")

    if not symbol:
        st.markdown(placeholder_html(), unsafe_allow_html=True)
    else:
        ticker = symbol + ".CA"
        hdr = st.empty()
        name_line = (
            f"<div style='font-size:0.85rem; opacity:0.85; margin-bottom:6px;'>"
            f"{symbol} — {NAMES.get(symbol, symbol)}"
        )
        hdr.markdown(name_line + "</div>", unsafe_allow_html=True)
        ph = st.empty()
        ph.markdown(loader_html(), unsafe_allow_html=True)
        bundle = None
        try:
            bundle = chart_bundle(ticker)
        except Exception as e:  # noqa: BLE001
            st.error(f"Error while loading data: {e}")
        ph.empty()

        if not bundle:
            st.warning(f"No price data for {ticker}.")
        else:
            st_ts = pd.Timestamp(bundle["stamp"])
            if bundle["live"]:
                stamp = f"Updated {st_ts.strftime('%d/%m %H:%M')}"
            else:
                stamp = f"Daily data {st_ts.strftime('%d/%m')}"
            hdr.markdown(
                name_line + f" <span style='opacity:.6'>· {stamp}</span></div>",
                unsafe_allow_html=True,
            )
            w = bundle["w"].tail(MAX_CANDLES)
            components.html(
                build_chart_html(symbol, w, bundle["lv"]), height=FALLBACK_H
            )

    # bottom row: Scanner | Indicators | Recommendations | fullscreen
    sel = st.session_state.get("scan_sel", [])
    with st.container(key="ctrl"):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            with st.popover("Scanner"):
                st.button("✕", key="xclose_scan")
                for k, label in SCAN_ITEMS:
                    st.button(
                        label,
                        key=f"scan_{k}",
                        type="primary" if k in sel else "secondary",
                        on_click=toggle_scan,
                        args=(k,),
                    )
                st.button("Clear", key="scan_clear", on_click=clear_scan)
        with c2:
            with st.popover("Indicators"):
                st.button("✕", key="xclose_ind")
                st.toggle("VWAP", key="ind_vwap")
                st.toggle("POC-D", key="ind_poc126")
        with c3:
            st.button("Recommendations", key="open_recs", on_click=open_recs)
        with c4:
            st.button(
                "☰" if st.session_state["full"] else "⛶",
                key="fs",
                on_click=toggle_full,
                help="Full screen / list",
            )


# ---------------------------------------------------------------- helper script:
# live search (no Enter needed) + the X buttons that close the dropdowns
UI_JS = r"""
<script>
(function () {
  var doc;
  try { doc = window.parent.document; } catch (e) { return; }
  var NAMES = __NAMES__;
  var timer = null;

  function apply() {
    var inp = doc.querySelector('.st-key-qbox input');
    var q = inp ? inp.value.trim().toLowerCase() : '';
    var btns = doc.querySelectorAll('.st-key-wl button');
    for (var i = 0; i < btns.length; i++) {
      var b = btns[i];
      var t = (b.innerText || '').trim().split(/\s+/)[0];
      if (!t) continue;
      var box = b.closest('[data-testid="stElementContainer"]') || b.parentElement;
      var hay = NAMES[t] || t.toLowerCase();
      box.style.display = (!q || hay.indexOf(q) !== -1) ? '' : 'none';
    }
  }
  function soon() { clearTimeout(timer); timer = setTimeout(apply, 60); }
  function bind() {
    var inp = doc.querySelector('.st-key-qbox input');
    if (inp && !inp.dataset.egxLive) {
      inp.dataset.egxLive = '1';
      inp.addEventListener('input', soon);
    }
    soon();
  }
  var mo = new MutationObserver(bind);
  mo.observe(doc.body, { childList: true, subtree: true });
  bind();

  // X button inside a dropdown: close the open dropdown
  function closePops() {
    try {
      var ev = new KeyboardEvent('keydown', {
        key: 'Escape', code: 'Escape', keyCode: 27, which: 27,
        bubbles: true, cancelable: true
      });
      (doc.activeElement || doc.body).dispatchEvent(ev);
      doc.dispatchEvent(ev);
    } catch (e) {}
    setTimeout(function () {
      var app = doc.querySelector('.stApp') || doc.body;
      app.dispatchEvent(new MouseEvent('mousedown', { bubbles: true }));
      app.dispatchEvent(new MouseEvent('mouseup', { bubbles: true }));
      app.dispatchEvent(new MouseEvent('click', { bubbles: true }));
    }, 30);
  }
  if (!doc.__egxClose) {
    doc.__egxClose = true;
    doc.addEventListener('click', function (e) {
      var t = e.target;
      if (t && t.closest && t.closest('[class*="st-key-xclose"]')) closePops();
    }, true);
  }
})();
</script>
"""

# ---------------------------------------------------------------- page flow
if st.session_state["page"] == "recs":
    ph_r = st.empty()
    ph_r.markdown(loader_html("Loading"), unsafe_allow_html=True)
    ensure_scan()
    ph_r.empty()
    render_recs_page()
    st.stop()

wl_box = None

with st.container(key="main"):
    if st.session_state["full"]:
        with st.container(key="chart"):
            draw_panel()
    else:
        left, right = st.columns([1, 6])

        with left:
            with st.container(key="qbox"):
                st.text_input(
                    "Search", key="q", placeholder="Search", label_visibility="collapsed"
                )
            wl_box = st.container(key="wl", height=LIST_H)

        with right:
            with st.container(key="chart"):
                draw_panel()

# the list is filled last, after the chart is shown (the bulk load can take a while)
if wl_box is not None:
    with wl_box:
        ph_list = st.empty()
        ph_list.markdown(loader_html("Loading"), unsafe_allow_html=True)
        store = ensure_scan()
        ph_list.empty()
        bv_running = bool(store["running"])

        def render_list():
            # the search box only hides/shows buttons in the browser, so clearing
            # the text always brings the full list back
            for s in rank_symbols(st.session_state.get("scan_sel", [])):
                if st.button(
                    fmt(s),
                    key=f"b_{s}",
                    type="primary" if s == st.session_state.get("sym") else "secondary",
                ):
                    st.session_state["sym"] = s
                    st.rerun()
            # when book values finish loading, refresh once
            if bv_running and not bv_store()["running"]:
                st.rerun()

        frag = getattr(st, "fragment", None)
        if frag is not None:
            frag(run_every=(6 if bv_running else None))(render_list)()
        else:
            render_list()

# helper script (live search + close buttons)
with st.container(key="sj"):
    components.html(UI_JS.replace("__NAMES__", json.dumps(SEARCH_MAP)), height=1)

# edit-code link at the very bottom
st.markdown(
    "<div style='text-align:center; font-size:0.7rem; opacity:0.55; padding:8px 0 2px 0;'>"
    "<a href='https://github.com/shenouda-habib/Egx-Tech-Charts/edit/main/app.py' "
    "target='_blank' style='color:inherit;'>Edit code ✏️</a></div>",
    unsafe_allow_html=True,
)
