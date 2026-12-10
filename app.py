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

# ================================================================ الإعدادات (تقدر تعدّلها)
WEEKLY_PERIOD = "7y"           # تاريخ الأسبوعي (EMA بتتحسب منه)
DAILY_PERIOD = "2y"            # تاريخ اليومي
WEEKLY_POC_LOOKBACK = 104      # POC-W: آخر 104 شمعة أسبوعية
DAILY_POC_LOOKBACK = 250       # POC-D (الثابت، الأصفر): آخر 250 شمعة يومية
DAILY_POC126_LOOKBACK = 126    # POC-D (المؤشر البنفسجي D-126): آخر 126 شمعة يومية
POC_BINS = 120                 # عدد المستويات السعرية في حساب الـ POC
MATCH_PCT = 3.0                # السهم "منطبق" لو أقرب من كده (٪) للمستوى
NOT_FALLING_PENALTY = 3.0      # عقوبة ترتيب (٪) للسهم اللي مش في هبوط
BV_MAX_RATIO = 25.0            # قيمة دفترية أكبر من 25 ضعف السعر = مشكوك فيها وبتتخفى
BV_MIN_RATIO = 0.04            # وأقل من 4٪ من السعر = مشكوك فيها وبتتخفى
BV_MANUAL = {}                 # تصحيح يدوي للقيمة الدفترية، مثال: {"COMI": 85.4}
MAX_CANDLES = 1500
N_VIEW = 100                   # عدد الشموع الأسبوعية الظاهرة عند الفتح
RIGHT_GAP_PX = 52              # المسافة بين آخر شمعة وعمود الأسعار (حوالي 1 سم)
FALLBACK_H = 600
LIST_H = 600

UP = "#26a69a"
DOWN = "#ef5350"

st.markdown(
    """
    <style>
      /* وضع داكن إجباري */
      :root { color-scheme: dark; }
      html, body, .stApp, [data-testid="stAppViewContainer"],
      [data-testid="stMain"], [data-testid="stMainBlockContainer"] {
        background-color: #0e1117 !important; color: #fafafa !important;
      }
      .stApp button p { color: inherit; }

      /* إخفاء الشريط العلوي وعلامات التحميل الافتراضية */
      header[data-testid="stHeader"], .stAppHeader,
      [data-testid="stToolbar"], [data-testid="stAppToolbar"],
      [data-testid="stToolbarActions"], [data-testid="stHeaderActionElements"],
      [data-testid="stMainMenu"], [data-testid="stAppDeployButton"],
      [data-testid="stDecoration"], [data-testid="stStatusWidget"],
      [data-testid="stSpinner"], #MainMenu, footer {
        display: none !important; visibility: hidden !important;
      }

      .stApp { direction: rtl; }
      .block-container { padding: 0.8rem 0.3rem 2rem 0.3rem; }

      /* شموع بتتحرك (تحميل / مكان الشارت الفاضي) */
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

      /* قائمة على الشمال والشارت على اليمين، حتى على الموبايل */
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
      .st-key-chart { direction: rtl; gap: 0.35rem !important; }
      .st-key-chart [data-testid="stVerticalBlock"] { gap: 0.35rem; }

      /* الشارت يملا الشاشة: الصفحة نفسها بتحدد ارتفاعه */
      .st-key-chart iframe {
        height: calc(100vh - 215px) !important;
        height: calc(100dvh - 215px) !important;
        min-height: 300px !important;
      }
      .st-key-chart div:has(> iframe),
      .st-key-chart [data-testid="stElementContainer"]:has(iframe) {
        height: auto !important;
      }

      /* صف الأقسام الثلاثة تحت الشارت */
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

      /* حاوية الجافاسكربت الخفية (البحث المباشر) */
      .st-key-sj { height: 0; min-height: 0; overflow: hidden; margin: 0; padding: 0; }

      /* خانة البحث الصغيرة فوق القائمة */
      .st-key-qbox { margin-bottom: 2px; }
      .st-key-qbox input { font-size: 0.75rem; padding: 4px 6px; }
      .st-key-qbox [data-baseweb="input"], .st-key-qbox [data-baseweb="base-input"],
      .st-key-qbox div[data-testid="stTextInputRootElement"] {
        min-height: 30px; height: 30px;
      }
      .st-key-qbox [data-testid="InputInstructions"] { display: none; }

      /* أزرار قائمة الأسهم */
      .st-key-wl { padding-top: 4px; }
      .st-key-wl [data-testid="stVerticalBlock"] { gap: 2px; padding-top: 4px; }
      .st-key-wl .stButton, .st-key-wl [data-testid="stButton"] { width: 100%; }
      .st-key-wl button {
        width: 100%; min-height: 0; padding: 3px 1px; border: none;
        background: transparent; color: #fafafa;
      }
      .st-key-wl button p {
        white-space: pre-line; text-align: center; font-size: 0.7rem;
        line-height: 1.15; margin: 0; color: inherit;
      }
      .st-key-wl button[kind="primary"],
      .st-key-wl [data-testid="stBaseButton-primary"] {
        background: rgba(128, 128, 128, 0.30);
      }
    </style>
    """,
    unsafe_allow_html=True,
)


def loader_html(text=""):
    t = f"<div class='ld-t'>{text}</div>" if text else ""
    return (
        "<div class='ld'><span></span><span></span><span></span></div>" + t
    )


def placeholder_html():
    return (
        "<div class='ph'><div class='ld'><span></span><span></span><span></span>"
        "<span></span><span></span></div></div>"
    )


# ---------------------------------------------------------------- الأسهم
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
    ar = AR_NAMES.get(sym, "")
    NAMES[sym] = ar or en
    SEARCH_MAP[sym] = f"{sym} {en} {ar}".lower()


# ---------------------------------------------------------------- تنظيف وتحميل البيانات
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
    """آخر 5 أيام بشموع 15 دقيقة: بنستخدمها نحدّث آخر شمعة يومية وأسبوعية."""
    try:
        df = yf.Ticker(ticker).history(period="5d", interval="15m", auto_adjust=False)
    except Exception:  # noqa: BLE001
        return pd.DataFrame()
    if df is None or df.empty:
        return pd.DataFrame()
    return _clean(df)


def patch_daily(d, intr):
    """يحدّث آخر شمعة يومية (أو يضيف يوم جديد) من بيانات الـ 15 دقيقة."""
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


def patch_weekly(w, intr):
    """يحدّث الشمعة الأسبوعية الحالية (أو يضيف أسبوع جديد) من بيانات الـ 15 دقيقة."""
    if w is None or len(w) == 0 or intr is None or len(intr) == 0:
        return w
    start = w.index[-1].normalize()
    days = intr.index.normalize()
    sub = intr[days >= start]
    if len(sub) == 0:
        return w
    w = w.copy()
    cols = {c: w.columns.get_loc(c) for c in w.columns}
    weeks = (sub.index.normalize() - start).days // 7
    for k, grp in sub.groupby(weeks):
        o = grp["Open"].iloc[0]
        h = grp["High"].max()
        lo_ = grp["Low"].min()
        c = grp["Close"].iloc[-1]
        v = grp["Volume"].sum()
        if int(k) == 0:
            w.iat[-1, cols["Close"]] = c
            w.iat[-1, cols["High"]] = max(w.iat[-1, cols["High"]], h)
            w.iat[-1, cols["Low"]] = min(w.iat[-1, cols["Low"]], lo_)
            w.iat[-1, cols["Volume"]] = max(w.iat[-1, cols["Volume"]], v)
        else:
            w.loc[start + pd.Timedelta(days=7 * int(k))] = [o, h, lo_, c, v]
    return w.sort_index()


def calc_poc(high, low, vol, bins=POC_BINS):
    """نقطة التحكم (POC): مستوى السعر اللي حصل عليه أكبر حجم تداول."""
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


def levels_from_frames(w, d):
    """المستويات + بيانات آخر شمعة لسهم واحد."""
    if w is None or len(w) < 2:
        return None
    close = w["Close"]

    def last_ema(span):
        if len(close) < span:
            return None
        v = close.ewm(span=span, adjust=False, min_periods=span).mean().iloc[-1]
        return None if pd.isna(v) else float(v)

    wk = w.tail(WEEKLY_POC_LOOKBACK)
    lv = {
        "c": float(close.iloc[-1]),
        "h": float(w["High"].iloc[-1]),
        "l": float(w["Low"].iloc[-1]),
        "pc": float(close.iloc[-2]),
        "dc": float(close.iloc[-1]),
        "e100": last_ema(100),
        "e50": last_ema(50),
        "pw": calc_poc(
            wk["High"].to_numpy(float),
            wk["Low"].to_numpy(float),
            wk["Volume"].to_numpy(float),
        ),
        "pd": None,
        "pd126": None,
        "chg": None,
    }
    if d is not None and len(d) >= 2:
        dk = d.tail(DAILY_POC_LOOKBACK)
        lv["pd"] = calc_poc(
            dk["High"].to_numpy(float),
            dk["Low"].to_numpy(float),
            dk["Volume"].to_numpy(float),
        )
        dk2 = d.tail(DAILY_POC126_LOOKBACK)
        lv["pd126"] = calc_poc(
            dk2["High"].to_numpy(float),
            dk2["Low"].to_numpy(float),
            dk2["Volume"].to_numpy(float),
        )
        lv["dc"] = float(d["Close"].iloc[-1])
        lv["chg"] = float((d["Close"].iloc[-1] / d["Close"].iloc[-2] - 1) * 100)
    return lv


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

    wk = grab(WEEKLY_PERIOD, "1wk")
    dy = grab(DAILY_PERIOD, "1d")
    it = grab("5d", "15m")
    out = {}
    if wk is None or wk.empty:
        return out
    for s in symbols:
        t = s + ".CA"
        w = _frame(wk, t)
        d = _frame(dy, t) if (dy is not None and not dy.empty) else None
        i = _frame(it, t) if (it is not None and not it.empty) else None
        if w is None:
            continue
        w = patch_weekly(w, i)
        if d is not None:
            d = patch_daily(d, i)
        lv = levels_from_frames(w, d)
        if lv:
            out[s] = lv
    return out


@st.cache_data(ttl=300, show_spinner=False)
def chart_bundle(ticker: str):
    """بيانات الشارت لسهم واحد: الأسبوعي (محدّث) + المستويات."""
    w = load_prices(ticker, "1wk", WEEKLY_PERIOD)
    if w is None or len(w) < 2:
        return None
    d = load_prices(ticker, "1d", DAILY_PERIOD)
    it = load_intraday(ticker)
    w = patch_weekly(w, it)
    d = patch_daily(d, it) if (d is not None and len(d)) else None
    lv = levels_from_frames(w, d)
    return {"w": w, "lv": lv}


def vwap_year(w):
    """VWAP (مش Anchored): بيبدأ من جديد كل سنة، المصدر hlc3."""
    tp = (w["High"] + w["Low"] + w["Close"]) / 3.0
    pv = tp * w["Volume"]
    yrs = w.index.year
    cpv = pv.groupby(yrs).cumsum()
    cv = w["Volume"].groupby(yrs).cumsum()
    return cpv / cv.where(cv > 0)


# ---------------------------------------------------------------- القيمة الدفترية (BV)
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
    """بيبدأ تحميل القيمة الدفترية في الخلفية (مرة واحدة)."""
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
    """ملف اختياري bv.csv في الـ repository: عمودين (الرمز، القيمة الدفترية)."""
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
            return None  # قيمة مشكوك فيها
    return float(v)


# ---------------------------------------------------------------- السكانر (ترتيب الأسهم)
SCAN = {}  # بيتملّى بعد ظهور الواجهة

LEVEL_KEYS = ["e100", "e50", "pw", "pd"]
KEYS = ["bv"] + LEVEL_KEYS
SCAN_ITEMS = [
    ("bv", "BV"),
    ("e100", "EMA100"),
    ("e50", "EMA50"),
    ("pw", "POC-W"),
    ("pd", "POC-D"),
]


def scan_metrics(lv):
    """يرجع (هل السهم في هبوط، المسافة ٪ لكل مستوى).
    المسافة = صفر لو الشمعة الأسبوعية لمست المستوى، وإلا بعدها عنه."""
    c, h, lo, pc = lv["c"], lv["h"], lv["l"], lv["pc"]
    falling = c < pc
    ds = {}
    for k in LEVEL_KEYS:
        x = lv.get(k)
        if x is None or x <= 0:
            ds[k] = None
        elif lo <= x <= h:
            ds[k] = 0.0
        elif lo > x:
            ds[k] = (lo - x) / x * 100
        else:
            ds[k] = (x - h) / x * 100
    return falling, ds


def price_of(lv):
    return lv.get("dc") or lv["c"]


def dots_for(sym, sel):
    lv = SCAN.get(sym)
    if not lv:
        return ""
    falling, ds = scan_metrics(lv)
    price = price_of(lv)
    out = ""
    for k in sel:
        if k == "bv":
            b = bv_for(sym, price)
            ok = bool(b and price < b)
        else:
            ok = bool(falling and ds[k] is not None and ds[k] <= MATCH_PCT)
        out += ":orange[●]" if ok else ":gray[○]"
    return out


def rank_symbols(selected):
    sel = [k for k in KEYS if k in selected]
    if not sel:
        return list(SYMBOLS)  # بدون أي ترتيب
    others = [k for k in sel if k != "bv"]
    rows = []
    for i, s in enumerate(SYMBOLS):
        lv = SCAN.get(s)
        if not lv:
            rows.append((1e12, 0, 1e9, i, s))
            continue
        price = price_of(lv)
        bvk = 0.0
        if "bv" in sel:
            b = bv_for(s, price)
            bvk = -(b - price) if b else 1e9  # أكبر فرق لصالح القيمة الدفترية أولاً
        falling, ds = scan_metrics(lv)
        eff, matches = [], 0
        for k in others:
            d = ds.get(k)
            if d is None:
                eff.append(100.0)
                continue
            eff.append(d + (0.0 if falling else NOT_FALLING_PENALTY))
            if falling and d <= MATCH_PCT:
                matches += 1
        avg = (sum(eff) / len(eff)) if eff else 0.0
        rows.append((bvk, -matches, avg, i, s))
    rows.sort()
    return [r[4] for r in rows]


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
        return f"{sym}\n:gray[—]"
    price = price_of(lv)
    pct = lv.get("chg")
    if pct is None:
        line_pct = ":gray[—]"
    else:
        color = "green" if pct > 0 else "red" if pct < 0 else "gray"
        line_pct = f":{color}[{pct:+.2f}%]"
    bv = bv_for(sym, price)
    line_bv = f":blue[{fmt_price(bv)} BV]" if bv else ":gray[BV —]"
    out = f"{sym}\n{fmt_price(price)}\n{line_pct}\n{line_bv}"
    sel = [k for k in KEYS if k in st.session_state.get("scan_sel", [])]
    if sel:
        out += "\n" + dots_for(sym, sel)
    return out


def filter_symbols(order, q):
    q = (q or "").strip().lower()
    if not q:
        return order
    return [s for s in order if q in SEARCH_MAP.get(s, s.lower())]


# ---------------------------------------------------------------- الحالة
if "sym" not in st.session_state:
    st.session_state["sym"] = None
if "full" not in st.session_state:
    st.session_state["full"] = False
if "scan_sel" not in st.session_state:
    st.session_state["scan_sel"] = []
if "tool" not in st.session_state:
    st.session_state["tool"] = None
    st.session_state["tool_seq"] = 0
if "cmd" not in st.session_state:
    st.session_state["cmd"] = None
    st.session_state["cmd_seq"] = 0


def toggle_full():
    st.session_state["full"] = not st.session_state["full"]


def set_tool(name):
    st.session_state["tool"] = name
    st.session_state["tool_seq"] = int(time.time() * 1000)


def draw_cmd(name):
    st.session_state["cmd"] = name
    st.session_state["cmd_seq"] = int(time.time() * 1000)


# ---------------------------------------------------------------- الشارت (JS مخصص باللمس)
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
  .hint {
    position: absolute; top: 40px; left: 50%; transform: translateX(-50%);
    background: rgba(30,34,43,0.92); color: #ffffff; font: 12px sans-serif;
    padding: 3px 10px; border-radius: 10px; display: none; z-index: 11;
    pointer-events: none; white-space: nowrap;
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
<div class="hint" id="hint"></div>
<div class="cl v" id="clv"></div>
<div class="cl h" id="clh"></div>
<div class="cb" id="cbp"></div>
<div class="cb" id="cbt"></div>
<script>
(function () {
  var D = __DATA__;
  var gd = document.getElementById('c');
  if (typeof Plotly === 'undefined') {
    gd.innerHTML = '<p style="color:#999;font:14px sans-serif;padding:12px">تعذّر تحميل مكتبة الرسم. تأكد من الاتصال بالإنترنت.</p>';
    return;
  }

  // الشارت ياخد ارتفاع الإطار اللي الصفحة حددتهوله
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
  var C_PD126 = '#b57bff', C_VWAP = '#2196f3';
  var MN = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
            'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];

  // خطوط البي او سي: الاسم حرف واحد (W / D) والسعر تحته بخط أصغر
  var POC = [
    { name: 'W', col: C_PW, val: D.pw, side: 'left' },
    { name: 'D', col: C_PD, val: D.pd, side: 'right' }
  ];
  if (D.ind.poc126 && D.pd126 !== null && D.pd126 !== undefined) {
    POC.push({ name: 'D-126', col: C_PD126, val: D.pd126, side: 'mid' });
  }

  // ---------- حالة العرض (وبتتحفظ عشان ما تضيعش لما الصفحة تتحدّث)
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

  // أرقام الزمن: أسابيع لو الشموع عريضة، وشهور/سنين لو ضيقة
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

  // يحسب كل حاجة من حالة العرض الحالية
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

    // ما نسيبش الشموع تطلع كلها بره الشاشة
    var lim1 = (mn + 0.4 * hh - c - hh) / (2 * hh);
    var lim2 = (mx - 0.4 * hh - c + hh) / (2 * hh);
    yfrac = clamp(yfrac, Math.min(lim1, lim2), Math.max(lim1, lim2));
    var ya = c - hh + yfrac * 2 * hh, yb = ya + 2 * hh;

    // أرقام السعر: رقم تقريباً كل 26 بكسل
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

  // ---------- الرسومات (Drawings)
  var TOOLS = {
    trend: { n: 2, label: 'Trendline' },
    arrow: { n: 2, label: 'Arrow' },
    hline: { n: 1, label: 'Historical line' },
    chan: { n: 3, label: 'Parallel channel' },
    fibr: { n: 2, label: 'Fibonacci retracement' },
    fibe: { n: 3, label: 'Fibonacci extension' },
    ew_imp: { n: 6, label: 'Elliott impulse 1-5', labels: ['0', '1', '2', '3', '4', '5'] },
    ew_abc: { n: 4, label: 'Elliott correction A-B-C', labels: ['0', 'A', 'B', 'C'] },
    ew_wxy: { n: 4, label: 'Elliott double combo W-X-Y', labels: ['0', 'W', 'X', 'Y'] },
    ew_wxyxz: { n: 6, label: 'Elliott triple combo W-X-Y-X-Z', labels: ['0', 'W', 'X', 'Y', 'X', 'Z'] },
    ew_tri: { n: 6, label: 'Elliott triangle A-B-C-D-E', labels: ['0', 'A', 'B', 'C', 'D', 'E'] }
  };
  var FIBR = [0, 0.236, 0.382, 0.5, 0.618, 0.786, 1];
  var FIBE = [0, 0.618, 1, 1.272, 1.618, 2, 2.618];
  var DKEY = 'egxd_' + SYM;
  var drawings = [];
  try { drawings = JSON.parse(ls(DKEY) || '[]') || []; } catch (e) { drawings = []; }
  var pending = null;
  var drawS = [], drawA = [];
  var shapesDirty = true;

  function saveDrawings() { lset(DKEY, JSON.stringify(drawings)); }

  function lineShape(x0, y0, x1, y1, col, wd, dash) {
    return {
      type: 'line', xref: 'x', yref: 'y', x0: x0, y0: y0, x1: x1, y1: y1,
      line: { color: col, width: wd || 1.6, dash: dash || 'solid' }, layer: 'above'
    };
  }
  function txtAnn(x, y, text, col, size, xa, ya) {
    return {
      xref: 'x', yref: 'y', x: x, y: y, text: text, showarrow: false,
      font: { color: col, size: size || 9 }, xanchor: xa || 'left',
      yanchor: ya || 'middle', borderpad: 0
    };
  }

  function renderDrawing(dr, inProgress) {
    var P = dr.pts, t = dr.t, S = [], A = [], i;
    var T = TOOLS[t];
    if (t === 'trend') {
      if (P.length >= 2) S.push(lineShape(P[0][0], P[0][1], P[1][0], P[1][1], '#4fc3f7', 1.8));
    } else if (t === 'arrow') {
      if (P.length >= 2) {
        A.push({
          xref: 'x', yref: 'y', axref: 'x', ayref: 'y',
          x: P[1][0], y: P[1][1], ax: P[0][0], ay: P[0][1],
          showarrow: true, arrowhead: 2, arrowsize: 1.2, arrowwidth: 2,
          arrowcolor: '#ffb74d', text: ''
        });
      }
    } else if (t === 'hline') {
      if (P.length >= 1) {
        S.push({
          type: 'line', xref: 'paper', x0: 0, x1: 1, yref: 'y', y0: P[0][1], y1: P[0][1],
          line: { color: '#cfd8dc', width: 1.4 }, layer: 'above'
        });
        A.push({
          xref: 'paper', yref: 'y', x: 0.005, xanchor: 'left', y: P[0][1], yanchor: 'bottom',
          text: P[0][1].toFixed(DEC), showarrow: false, font: { color: '#cfd8dc', size: 9 }
        });
      }
    } else if (t === 'chan') {
      if (P.length >= 2) S.push(lineShape(P[0][0], P[0][1], P[1][0], P[1][1], '#4fc3f7', 1.8));
      if (P.length >= 3) {
        var dx = P[1][0] - P[0][0];
        var base = dx !== 0 ? P[0][1] + (P[1][1] - P[0][1]) * (P[2][0] - P[0][0]) / dx : P[0][1];
        var off = P[2][1] - base;
        S.push(lineShape(P[0][0], P[0][1] + off, P[1][0], P[1][1] + off, '#4fc3f7', 1.8));
        S.push({
          type: 'path', xref: 'x', yref: 'y',
          path: 'M ' + P[0][0] + ',' + P[0][1] + ' L ' + P[1][0] + ',' + P[1][1] +
                ' L ' + P[1][0] + ',' + (P[1][1] + off) + ' L ' + P[0][0] + ',' + (P[0][1] + off) + ' Z',
          fillcolor: 'rgba(79,195,247,0.12)', line: { width: 0 }, layer: 'below'
        });
      }
    } else if (t === 'fibr') {
      if (P.length >= 2) {
        var xa = Math.min(P[0][0], P[1][0]), xb = Math.max(P[0][0], P[1][0]);
        var span = Math.max(xb - xa, 6);
        S.push(lineShape(P[0][0], P[0][1], P[1][0], P[1][1], 'rgba(255,213,79,0.6)', 1, 'dot'));
        FIBR.forEach(function (r) {
          var py = P[1][1] + (P[0][1] - P[1][1]) * r;
          S.push(lineShape(xa, py, xa + span, py, '#ffd54f', 1.2));
          A.push(txtAnn(xa + span, py, r + '  ' + py.toFixed(DEC), '#ffd54f', 9, 'left', 'middle'));
        });
      }
    } else if (t === 'fibe') {
      if (P.length >= 2) S.push(lineShape(P[0][0], P[0][1], P[1][0], P[1][1], 'rgba(128,203,196,0.6)', 1, 'dot'));
      if (P.length >= 3) {
        S.push(lineShape(P[1][0], P[1][1], P[2][0], P[2][1], 'rgba(128,203,196,0.6)', 1, 'dot'));
        var mv = P[1][1] - P[0][1];
        var xs = P[2][0], xe = P[2][0] + Math.max(8, Math.abs(P[1][0] - P[0][0]));
        FIBE.forEach(function (r) {
          var py = P[2][1] + mv * r;
          S.push(lineShape(xs, py, xe, py, '#80cbc4', 1.2));
          A.push(txtAnn(xe, py, r + '  ' + py.toFixed(DEC), '#80cbc4', 9, 'left', 'middle'));
        });
      }
    } else if (T && T.labels) {
      for (i = 1; i < P.length; i++) {
        S.push(lineShape(P[i - 1][0], P[i - 1][1], P[i][0], P[i][1], '#ff80ab', 1.8));
      }
      for (i = 0; i < P.length; i++) {
        var up = i === 0 ? (P.length > 1 ? P[1][1] < P[0][1] : true) : P[i][1] >= P[i - 1][1];
        A.push(txtAnn(P[i][0], P[i][1], '<b>' + T.labels[i] + '</b>', '#ff80ab', 11, 'center', up ? 'bottom' : 'top'));
      }
    }
    if (inProgress) {
      for (i = 0; i < P.length; i++) A.push(txtAnn(P[i][0], P[i][1], '●', '#ffffff', 8, 'center', 'middle'));
    }
    return { s: S, a: A };
  }

  function buildDrawLists() {
    drawS = []; drawA = [];
    drawings.forEach(function (dr) {
      var r = renderDrawing(dr, false);
      drawS = drawS.concat(r.s); drawA = drawA.concat(r.a);
    });
    if (pending) {
      var r2 = renderDrawing(pending, true);
      drawS = drawS.concat(r2.s); drawA = drawA.concat(r2.a);
    }
  }

  var hintEl = byId('hint');
  function updateHint() {
    if (!pending) { hintEl.style.display = 'none'; return; }
    var T = TOOLS[pending.t];
    hintEl.textContent = T.label + ' — ' + (pending.pts.length + 1) + '/' + T.n + ' : اضغط لتحديد النقطة';
    hintEl.style.display = 'block';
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

  // أسماء وأسعار خطوط البي او سي (من غير خلفية، وبتتبع الخط وقت الحركة)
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
    return out.concat(drawA);
  }

  buildDrawLists();

  // ---------- أوامر من الصفحة (أداة رسم / تراجع / مسح)
  function runCmd(c) {
    if (c === 'undo') {
      if (pending && pending.pts.length) pending.pts.pop();
      else drawings.pop();
    } else if (c === 'clear') { drawings = []; pending = null; }
    else if (c === 'cancel') { pending = null; }
    saveDrawings();
    updateHint();
  }
  var lastC = +(ls('egx_cseq') || 0), lastT = +(ls('egx_tseq') || 0);
  if (D.cmd && D.cseq > lastC) { lset('egx_cseq', String(D.cseq)); runCmd(D.cmd); }
  if (D.tool && D.tseq > lastT && TOOLS[D.tool]) {
    lset('egx_tseq', String(D.tseq));
    pending = { t: D.tool, pts: [] };
  }
  buildDrawLists();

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
    shapes: baseShapes().concat(drawS), annotations: [],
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
    var upd = {
      'xaxis.range': [xr[0], xr[1]],
      'yaxis.range': c.yr, 'yaxis.tickvals': c.ytv,
      'yaxis2.range': c.y2r,
      'xaxis.tickvals': c.tv, 'xaxis.ticktext': c.tt,
      annotations: buildAnns(c.yr[0], c.yr[1])
    };
    if (shapesDirty) { upd.shapes = baseShapes().concat(drawS); shapesDirty = false; }
    Plotly.relayout(gd, upd);
    saveViewSoon();
  }
  function schedule() {
    if (pend) return;
    pend = true;
    requestAnimationFrame(function () { pend = false; draw(); });
  }
  function rebuild() { buildDrawLists(); shapesDirty = true; schedule(); }

  Plotly.newPlot(gd, traces, layout, config).then(function () { updateHint(); draw(); });

  // ---------- تحويل مكان اللمس لقيم (زمن / سعر)
  function toData(px, py) {
    var a = gd._fullLayout;
    var xrng = a.xaxis.range, yrng = a.yaxis.range;
    var x = xrng[0] + (px - a.xaxis._offset) / a.xaxis._length * (xrng[1] - xrng[0]);
    var y = yrng[1] - (py - a.yaxis._offset) / a.yaxis._length * (yrng[1] - yrng[0]);
    return { x: Math.round(x), y: y };
  }

  function placePoint(px, py) {
    if (!pending) return;
    var q = toData(px, py);
    pending.pts.push([q.x, q.y]);
    if (pending.pts.length >= TOOLS[pending.t].n) {
      drawings.push({ t: pending.t, pts: pending.pts });
      saveDrawings();
      pending = null;
    }
    updateHint();
    rebuild();
  }

  // ---------- خطوط الصليب (بتظهر بس وانت ضاغط)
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

  // ---------- الحركة باللمس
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
  // ratio أكبر من 1 = تصغير (الشموع تضيق)، أقل من 1 = تكبير
  function zoomAt(ratio, clientX) {
    var w = xr[1] - xr[0];
    var wasEnd = xr[1] >= n - 0.5 + 0.9 * rightPad();
    var nw = clamp(w * ratio, 8, n + 6);
    if (wasEnd) {
      xr = [xr[1] - nw, xr[1]];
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
      // ضغطة طويلة من غير حركة = خطوط الصليب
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
    if (isUp && mode === 'cross') {
      if (pending) { var q = rel(e.clientX, e.clientY); placePoint(q.x, q.y); }
      hideCross();
    } else if (isUp && mode === 'drag' && !lock && ids().length === 1) {
      var moved = Math.hypot(e.clientX - sx, e.clientY - sy);
      if (moved < 8 && Date.now() - downT < 400) {
        if (pending) {
          var q2 = rel(e.clientX, e.clientY);
          placePoint(q2.x, q2.y);
        } else {
          // ضغطتين سريعتين = رجوع التمركز الرأسي للوضع الطبيعي
          var now = Date.now();
          if (now - lastTap < 320) { yfrac = 0; vscale = 1; schedule(); lastTap = 0; }
          else { lastTap = now; }
        }
      }
    }
    if (mode === 'cross') hideCross();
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

  // عجلة الماوس (للكمبيوتر)
  gd.addEventListener('wheel', function (e) {
    e.preventDefault();
    zoomAt(e.deltaY > 0 ? 1.12 : 1 / 1.12, e.clientX);
  }, { passive: false });

  // ---------- الأزرار الأربعة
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
        "tool": st.session_state.get("tool"),
        "tseq": int(st.session_state.get("tool_seq", 0)),
        "cmd": st.session_state.get("cmd"),
        "cseq": int(st.session_state.get("cmd_seq", 0)),
        "dec": 3 if last < 1 else 2,
        "nview": N_VIEW,
        "up": UP,
        "down": DOWN,
    }
    html = CHART_TEMPLATE.replace("__DATA__", json.dumps(payload))
    html = html.replace("__H__", str(FALLBACK_H))
    html = html.replace("__GAP__", str(RIGHT_GAP_PX))
    return html


# ---------------------------------------------------------------- لوحة الشارت
DRAW_ITEMS = [
    ("trend", "Trendline"),
    ("arrow", "Arrow"),
    ("hline", "Historical line"),
    ("chan", "Parallel channel"),
    ("fibr", "Fibonacci retracement"),
    ("fibe", "Fibonacci extension"),
]
ELLIOTT_ITEMS = [
    ("ew_imp", "Impulse (1-2-3-4-5)"),
    ("ew_abc", "Correction (A-B-C)"),
    ("ew_wxy", "Double combo (W-X-Y)"),
    ("ew_wxyxz", "Triple combo (W-X-Y-X-Z)"),
    ("ew_tri", "Triangle (A-B-C-D-E)"),
]


def draw_panel():
    symbol = st.session_state.get("sym")

    if not symbol:
        st.markdown(placeholder_html(), unsafe_allow_html=True)
    else:
        ticker = symbol + ".CA"
        # اسم السهم بخط صغير (وتحته مسافة صغيرة قبل أزرار الشارت)
        st.markdown(
            f"<div style='font-size:0.85rem; opacity:0.85; margin-bottom:6px;'>"
            f"{symbol} — {NAMES.get(symbol, symbol)}</div>",
            unsafe_allow_html=True,
        )
        ph = st.empty()
        ph.markdown(loader_html(), unsafe_allow_html=True)
        bundle = None
        try:
            bundle = chart_bundle(ticker)
        except Exception as e:  # noqa: BLE001
            st.error(f"حصل خطأ أثناء تحميل البيانات: {e}")
        ph.empty()

        if not bundle:
            st.warning(f"مفيش بيانات أسبوعية للرمز {ticker}.")
        else:
            w = bundle["w"].tail(MAX_CANDLES)
            components.html(
                build_chart_html(symbol, w, bundle["lv"]), height=FALLBACK_H
            )

    # الأقسام الثلاثة: Scanner / Drawings / Indicators
    sel = st.session_state.get("scan_sel", [])
    with st.container(key="ctrl"):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            with st.popover("Scanner"):
                for k, label in SCAN_ITEMS:
                    st.button(
                        label,
                        key=f"scan_{k}",
                        type="primary" if k in sel else "secondary",
                        on_click=toggle_scan,
                        args=(k,),
                    )
                st.button("✕ Clear", key="scan_clear", on_click=clear_scan)
        with c2:
            with st.popover("Drawings"):
                for name, label in DRAW_ITEMS:
                    st.button(label, key=f"dr_{name}", on_click=set_tool, args=(name,))
                st.caption("Elliott waves")
                for name, label in ELLIOTT_ITEMS:
                    st.button(label, key=f"dr_{name}", on_click=set_tool, args=(name,))
                st.button("↶ Undo", key="dr_undo", on_click=draw_cmd, args=("undo",))
                st.button("Cancel drawing", key="dr_cancel", on_click=draw_cmd, args=("cancel",))
                st.button("✕ Clear all", key="dr_clear", on_click=draw_cmd, args=("clear",))
        with c3:
            with st.popover("Indicators"):
                st.toggle("VWAP", key="ind_vwap")
                st.toggle("POC-D", key="ind_poc126")
        with c4:
            st.button(
                "☰" if st.session_state["full"] else "⛶",
                key="fs",
                on_click=toggle_full,
                help="ملء الشاشة / القائمة",
            )


# ---------------------------------------------------------------- البحث المباشر (من غير Enter)
SEARCH_JS = r"""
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
})();
</script>
"""

# ---------------------------------------------------------------- الواجهة
wl_box = None
query = ""

with st.container(key="main"):
    if st.session_state["full"]:
        with st.container(key="chart"):
            draw_panel()
    else:
        left, right = st.columns([1, 6])

        with left:
            with st.container(key="qbox"):
                query = st.text_input(
                    "بحث", key="q", placeholder="بحث", label_visibility="collapsed"
                )
            wl_box = st.container(key="wl", height=LIST_H)

        with right:
            with st.container(key="chart"):
                draw_panel()

# القائمة بتتملّى في الآخر، بعد ما الشارت يظهر (التحميل الجماعي ممكن ياخد وقت)
if wl_box is not None:
    with wl_box:
        ph_list = st.empty()
        ph_list.markdown(loader_html("تحميل"), unsafe_allow_html=True)
        SCAN = load_scan(tuple(SYMBOLS))
        if not SCAN:
            load_scan.clear()  # ما نخزّنش نتيجة فاضية
        ph_list.empty()

        store = ensure_bv(SYMBOLS)  # القيمة الدفترية بتتحمّل في الخلفية
        bv_running = bool(store["running"])

        def render_list():
            order = filter_symbols(
                rank_symbols(st.session_state.get("scan_sel", [])), query
            )
            if not order:
                st.markdown(
                    "<div style='text-align:center; font-size:0.7rem; opacity:0.6;'>لا نتائج</div>",
                    unsafe_allow_html=True,
                )
            for s in order:
                if st.button(
                    fmt(s),
                    key=f"b_{s}",
                    type="primary" if s == st.session_state.get("sym") else "secondary",
                ):
                    st.session_state["sym"] = s
                    st.rerun()
            # لما تخلص القيمة الدفترية، نحدّث الصفحة مرة واحدة
            if bv_running and not bv_store()["running"]:
                st.rerun()

        frag = getattr(st, "fragment", None)
        if frag is not None:
            frag(run_every=(6 if bv_running else None))(render_list)()
        else:
            render_list()

# البحث المباشر
with st.container(key="sj"):
    components.html(SEARCH_JS.replace("__NAMES__", json.dumps(SEARCH_MAP)), height=1)

# رابط تعديل الكود في آخر الصفحة
st.markdown(
    "<div style='text-align:center; font-size:0.7rem; opacity:0.55; padding:8px 0 2px 0;'>"
    "<a href='https://github.com/shenouda-habib/Egx-Tech-Charts/edit/main/app.py' "
    "target='_blank' style='color:inherit;'>تعديل الكود ✏️</a></div>",
    unsafe_allow_html=True,
)
