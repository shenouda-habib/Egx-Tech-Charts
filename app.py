import json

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
WEEKLY_PERIOD = "7y"          # تاريخ الأسبوعي اللي بنحمّله (بيحسب منه EMA)
DAILY_PERIOD = "2y"           # تاريخ اليومي اللي بنحمّله (عشان يكفي 250 شمعة)
WEEKLY_POC_LOOKBACK = 104     # عدد الشموع الأسبوعية لحساب POC-W (سنتين)
DAILY_POC_LOOKBACK = 250      # عدد الشموع اليومية لحساب POC-D
POC_BINS = 120                # عدد المستويات السعرية في حساب الـ POC
MATCH_PCT = 3.0               # السهم يعتبر "منطبق" لو أقرب من كده (٪) للمستوى
NOT_FALLING_PENALTY = 3.0     # عقوبة ترتيب (٪) للسهم اللي مش في حالة هبوط
MAX_CANDLES = 1500
N_VIEW = 100                  # عدد الشموع الأسبوعية الظاهرة عند الفتح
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
      [data-testid="stMainMenu"], [data-testid="stAppDeployButton"],
      [data-testid="stDecoration"], [data-testid="stStatusWidget"],
      [data-testid="stSpinner"], #MainMenu, footer {
        display: none !important; visibility: hidden !important;
      }

      .stApp { direction: rtl; }
      .block-container { padding: 0.8rem 0.5rem 2.5rem 0.5rem; }

      /* علامة التحميل (شموع بتتحرك) */
      .ld {
        display: flex; gap: 6px; justify-content: center; align-items: flex-end;
        height: 42px; margin-top: 24px;
      }
      .ld span {
        width: 8px; height: 14px; border-radius: 2px; background: #26a69a;
        animation: ldb 1s infinite ease-in-out;
      }
      .ld span:nth-child(2) { background: #ef5350; animation-delay: .15s; }
      .ld span:nth-child(3) { animation-delay: .3s; }
      .ld-t { text-align: center; font-size: 0.7rem; opacity: .6; margin-top: 6px; }
      @keyframes ldb { 0%, 100% { height: 12px; } 50% { height: 38px; } }

      /* قائمة على الشمال والشارت على اليمين، حتى على الموبايل */
      .st-key-main { direction: ltr; }
      .st-key-main div[data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important; gap: 0.4rem !important;
      }
      .st-key-main div[data-testid="stColumn"],
      .st-key-main div[data-testid="column"] { min-width: 0 !important; }
      .st-key-main div[data-testid="stColumn"]:first-child,
      .st-key-main div[data-testid="column"]:first-child {
        flex: 0 0 82px !important; width: 82px !important;
      }
      .st-key-main div[data-testid="stColumn"]:last-child,
      .st-key-main div[data-testid="column"]:last-child {
        flex: 1 1 0 !important;
      }
      .st-key-chart { direction: rtl; gap: 0.35rem !important; }
      .st-key-chart [data-testid="stVerticalBlock"] { gap: 0.35rem; }

      /* الشارت يملا الشاشة: الصفحة نفسها بتحدد ارتفاعه */
      .st-key-chart iframe {
        height: calc(100vh - 250px) !important;
        height: calc(100dvh - 250px) !important;
        min-height: 300px !important;
      }
      .st-key-chart div:has(> iframe),
      .st-key-chart [data-testid="stElementContainer"]:has(iframe) {
        height: auto !important;
      }

      /* عناصر السكانر الأربعة تحت الشارت */
      .st-key-scan { direction: rtl; }
      .st-key-main .st-key-scan div[data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important; gap: 0.3rem !important;
      }
      .st-key-main .st-key-scan div[data-testid="stColumn"],
      .st-key-main .st-key-scan div[data-testid="column"],
      .st-key-main .st-key-scan div[data-testid="stColumn"]:first-child,
      .st-key-main .st-key-scan div[data-testid="column"]:first-child,
      .st-key-main .st-key-scan div[data-testid="stColumn"]:last-child,
      .st-key-main .st-key-scan div[data-testid="column"]:last-child {
        flex: 1 1 0 !important; width: auto !important; min-width: 0 !important;
      }
      .st-key-scan .stButton, .st-key-scan [data-testid="stButton"] { width: 100%; }
      .st-key-scan button {
        width: 100%; min-height: 36px; padding: 2px 3px;
        background: #1c2029; border: 1px solid #3a3f4b; color: #fafafa;
      }
      .st-key-scan button p {
        white-space: normal; text-align: center; font-size: 0.74rem;
        font-weight: 600; line-height: 1.15; margin: 0; color: inherit;
        direction: ltr;
      }
      .st-key-scan button[kind="primary"],
      .st-key-scan [data-testid="stBaseButton-primary"] {
        background: #1f6feb; border-color: #1f6feb; color: #ffffff;
      }

      /* زرار ملء الشاشة (على الشمال بعيد عن أيقونة Streamlit) */
      .st-key-ctrl { direction: ltr; }
      .st-key-ctrl button {
        padding: 2px 12px; min-height: 0; font-size: 0.8rem;
        background: #1c2029; border: 1px solid #3a3f4b; color: #fafafa;
      }

      /* خانة البحث الصغيرة فوق القائمة */
      .st-key-q { margin-bottom: 2px; }
      .st-key-q input { font-size: 0.75rem; padding: 4px 6px; }
      .st-key-q [data-baseweb="input"], .st-key-q [data-baseweb="base-input"],
      .st-key-q div[data-testid="stTextInputRootElement"] {
        min-height: 30px; height: 30px;
      }
      .st-key-q [data-testid="InputInstructions"] { display: none; }

      /* أزرار قائمة الأسهم */
      .st-key-wl { padding-top: 4px; }
      .st-key-wl [data-testid="stVerticalBlock"] { gap: 2px; padding-top: 4px; }
      .st-key-wl .stButton, .st-key-wl [data-testid="stButton"] { width: 100%; }
      .st-key-wl button {
        width: 100%; min-height: 0; padding: 3px 2px; border: none;
        background: transparent; color: #fafafa;
      }
      .st-key-wl button p {
        white-space: pre-line; text-align: center; font-size: 0.76rem;
        line-height: 1.2; margin: 0; color: inherit;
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
    return f"<div class='ld'><span></span><span></span><span></span></div>{t}"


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
for line in RAW_STOCKS.strip().splitlines():
    sym, en = line.split("|", 1)
    sym = sym.strip()
    SYMBOLS.append(sym)
    NAMES[sym] = AR_NAMES.get(sym) or en


# ---------------------------------------------------------------- تحميل البيانات
def _clean(f):
    f = f[["Open", "High", "Low", "Close", "Volume"]].dropna(
        subset=["High", "Low", "Close"]
    )
    f = f.copy()
    f["Volume"] = f["Volume"].fillna(0)
    f = f[~f.index.duplicated(keep="last")]
    return f


@st.cache_data(ttl=300, show_spinner=False)
def load_prices(ticker: str, interval: str, period: str) -> pd.DataFrame:
    df = yf.Ticker(ticker).history(period=period, interval=interval, auto_adjust=False)
    if df is None or df.empty:
        return pd.DataFrame()
    df = _clean(df)
    idx = df.index
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_convert("Africa/Cairo").tz_localize(None)
    df.index = idx
    return df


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
    """المستويات الأربعة + بيانات آخر شمعة أسبوعية لسهم واحد."""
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
        "e100": last_ema(100),
        "e50": last_ema(50),
        "pw": calc_poc(
            wk["High"].to_numpy(float),
            wk["Low"].to_numpy(float),
            wk["Volume"].to_numpy(float),
        ),
        "pd": None,
        "chg": None,
    }
    if d is not None and len(d) >= 2:
        dk = d.tail(DAILY_POC_LOOKBACK)
        lv["pd"] = calc_poc(
            dk["High"].to_numpy(float),
            dk["Low"].to_numpy(float),
            dk["Volume"].to_numpy(float),
        )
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


@st.cache_data(ttl=1800, show_spinner=False)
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
    out = {}
    if wk is None or wk.empty:
        return out
    for s in symbols:
        t = s + ".CA"
        w = _frame(wk, t)
        d = _frame(dy, t) if (dy is not None and not dy.empty) else None
        lv = levels_from_frames(w, d)
        if lv:
            out[s] = lv
    return out


@st.cache_data(ttl=900, show_spinner=False)
def single_levels(ticker: str):
    """مستويات سهم واحد (للشارت): بتتحسب بسرعة من غير ما نستنى السكانر الجماعي."""
    w = load_prices(ticker, "1wk", WEEKLY_PERIOD)
    d = load_prices(ticker, "1d", DAILY_PERIOD)
    return levels_from_frames(w if len(w) else None, d if len(d) else None)


# ---------------------------------------------------------------- السكانر (ترتيب الأسهم)
SCAN = {}  # بيتملّى في آخر الصفحة، بعد ما الشارت يظهر

KEYS = ["e100", "e50", "pw", "pd"]
SCAN_ITEMS = [
    ("e100", "EMA100"),
    ("e50", "EMA50"),
    ("pw", "POC-W"),
    ("pd", "POC-D"),
]


def scan_metrics(lv):
    """يرجع (هل السهم في هبوط، المسافة ٪ لكل مستوى).
    المسافة = صفر لو الشمعة الأسبوعية لمست المستوى، وإلا بعدها عنه
    (سواء كانت فوقه أو كسرته لتحت)."""
    c, h, lo, pc = lv["c"], lv["h"], lv["l"], lv["pc"]
    falling = c < pc
    ds = {}
    for k in KEYS:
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


def dots_for(sym):
    lv = SCAN.get(sym)
    if not lv:
        return ""
    falling, ds = scan_metrics(lv)
    return "".join(
        "●" if (falling and ds[k] is not None and ds[k] <= MATCH_PCT) else "○"
        for k in KEYS
    )


def rank_symbols(selected):
    keys = list(selected) if selected else KEYS
    rows = []
    for i, s in enumerate(SYMBOLS):
        lv = SCAN.get(s)
        if not lv:
            rows.append((0, 1e9, i, s))
            continue
        falling, ds = scan_metrics(lv)
        eff, matches = [], 0
        for k in keys:
            d = ds.get(k)
            if d is None:
                eff.append(100.0)
                continue
            eff.append(d + (0.0 if falling else NOT_FALLING_PENALTY))
            if falling and d <= MATCH_PCT:
                matches += 1
        rows.append((-matches, sum(eff) / len(eff), i, s))
    rows.sort()
    return [r[3] for r in rows]


def toggle_scan(key):
    sel = list(st.session_state.get("scan_sel", []))
    if key in sel:
        sel.remove(key)
    else:
        sel.append(key)
    st.session_state["scan_sel"] = sel


def select_sym(sym):
    st.session_state["sym"] = sym


def fmt(sym: str) -> str:
    lv = SCAN.get(sym)
    pct = lv.get("chg") if lv else None
    if pct is None:
        line2 = ":gray[—]"
    else:
        color = "green" if pct > 0 else "red" if pct < 0 else "gray"
        line2 = f":{color}[{pct:+.2f}%]"
    dots = dots_for(sym)
    out = f"{sym}\n{line2}"
    if dots:
        out += f"\n:gray[{dots}]"
    return out


def filter_symbols(order, q):
    q = (q or "").strip().lower()
    if not q:
        return order
    return [s for s in order if q in s.lower() or q in NAMES.get(s, "").lower()]


if "sym" not in st.session_state:
    st.session_state["sym"] = SYMBOLS[0]
if "full" not in st.session_state:
    st.session_state["full"] = False
if "scan_sel" not in st.session_state:
    st.session_state["scan_sel"] = []


def toggle_full():
    st.session_state["full"] = not st.session_state["full"]


# ---------------------------------------------------------------- الشارت (JS مخصص باللمس)
CHART_TEMPLATE = """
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

  var n = D.o.length;
  var nview = Math.min(D.nview, n);
  var DEC = D.dec;
  var idx = D.o.map(function (_, i) { return i; });
  var vcol = idx.map(function (i) { return D.c[i] >= D.o[i] ? D.up : D.down; });
  var fg = '#d0d0d0';
  var grid = 'rgba(255,255,255,0.09)';
  var C_E100 = '#ff3b3b', C_E50 = '#00e676', C_PW = '#ffffff', C_PD = '#ffd600';
  var MN = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو',
            'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  var last = D.c[n - 1];

  function firstValid(a) {
    for (var i = 0; i < a.length; i++) { if (a[i] !== null) return i; }
    return -1;
  }

  // المستويات الأربعة: اسمها مكتوب على الخط نفسه
  var L = [
    { name: 'EMA100', col: C_E100, ser: D.e100, f: 0.30, fv: firstValid(D.e100) },
    { name: 'EMA50', col: C_E50, ser: D.e50, f: 0.62, fv: firstValid(D.e50) },
    { name: 'POC-W', col: C_PW, val: D.pw, side: 'left' },
    { name: 'POC-D', col: C_PD, val: D.pd, side: 'right' }
  ];

  // حالة العرض: مدى الشموع الظاهرة، وتكبير السعر، وإزاحته رأسياً
  var xr = [n - nview - 0.5, n + 2.5];
  var vscale = 1;
  var yfrac = 0;

  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }
  function pad2(v) { return (v < 10 ? '0' : '') + v; }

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
    return (l && l.xaxis && l.xaxis._length) || Math.max(100, gd.clientWidth - 62);
  }
  function plotH() {
    var l = gd._fullLayout;
    return (l && l.yaxis && l.yaxis._length) || Math.max(100, (gd.clientHeight - 90) * 0.74);
  }
  function plotLeft() {
    var l = gd._fullLayout;
    return (l && l.xaxis && l.xaxis._offset) || 4;
  }

  function clampX() {
    var d;
    if (xr[1] > n + 3) { d = xr[1] - (n + 3); xr[0] -= d; xr[1] -= d; }
    if (xr[0] < -3) { d = -3 - xr[0]; xr[0] += d; xr[1] += d; }
  }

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

  // أماكن الكتابة على الخطوط (بتتبع الخط وقت الحركة)
  // الوسوم: 0..3 أسماء المؤشرات، 4 وسم آخر سعر، 5 و 6 سعر POC-W وسعر POC-D
  function annUpdate(ya, yb) {
    var u = {};
    var w = xr[1] - xr[0];
    var padv = (yb - ya) * 0.012;
    for (var k = 0; k < 4; k++) {
      var it = L[k], p = 'annotations[' + k + '].';
      var isPoc = it.hasOwnProperty('val');
      var pp = isPoc ? 'annotations[' + (k + 3) + '].' : null;
      var x, y, xa;
      if (isPoc) {
        if (it.val === null || it.val === undefined) {
          u[p + 'visible'] = false; u[pp + 'visible'] = false; continue;
        }
        y = it.val;
        if (it.side === 'left') { x = xr[0] + 0.015 * w; xa = 'left'; }
        else { x = xr[1] - 0.015 * w; xa = 'right'; }
        var price = y.toFixed(DEC);
        if (y > yb - padv || y < ya + padv) {
          var up = y > yb - padv;
          u[p + 'visible'] = true;
          u[p + 'x'] = x; u[p + 'y'] = up ? yb - padv : ya + padv;
          u[p + 'xanchor'] = xa; u[p + 'yanchor'] = up ? 'top' : 'bottom';
          u[p + 'text'] = (up ? '▲ ' : '▼ ') + '<b>' + it.name + ' ' + price + '</b>';
          u[pp + 'visible'] = false;
        } else {
          u[p + 'visible'] = true;
          u[p + 'x'] = x; u[p + 'y'] = y;
          u[p + 'xanchor'] = xa; u[p + 'yanchor'] = 'bottom';
          u[p + 'text'] = '<b>' + it.name + '</b>';
          u[pp + 'visible'] = true;
          u[pp + 'x'] = x; u[pp + 'y'] = y;
          u[pp + 'xanchor'] = xa; u[pp + 'yanchor'] = 'top';
          u[pp + 'text'] = '<b>' + price + '</b>';
        }
        continue;
      }
      // مؤشرات EMA
      if (it.fv < 0) { u[p + 'visible'] = false; continue; }
      var xi = clamp(Math.round(xr[0] + it.f * w), 0, n - 1);
      if (xi < it.fv) xi = it.fv;
      y = it.ser[xi]; x = xi;
      if (y === null || x < xr[0] || x > xr[1]) { u[p + 'visible'] = false; continue; }
      var txt = '<b>' + it.name + '</b>';
      var yan = 'bottom';
      if (y > yb - padv) { y = yb - padv; yan = 'top'; txt = '▲ ' + txt; }
      else if (y < ya + padv) { y = ya + padv; yan = 'bottom'; txt = '▼ ' + txt; }
      u[p + 'visible'] = true;
      u[p + 'x'] = x; u[p + 'y'] = y; u[p + 'text'] = txt;
      u[p + 'xanchor'] = 'center'; u[p + 'yanchor'] = yan;
    }
    u['annotations[4].visible'] = (last >= ya && last <= yb);
    return u;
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

  // خطوط البي او سي (كاملة مش متقطعة) + خط آخر سعر
  var shapes = [];
  [2, 3].forEach(function (k) {
    var v = L[k].val;
    var has = (v !== null && v !== undefined);
    shapes.push({
      type: 'line', xref: 'paper', x0: 0, x1: 1, yref: 'y',
      y0: has ? v : 0, y1: has ? v : 0, visible: has,
      line: { color: L[k].col, width: 1.6, dash: 'solid' }
    });
  });
  shapes.push({
    type: 'line', xref: 'paper', x0: 0, x1: 1, yref: 'y', y0: last, y1: last,
    line: { color: 'rgba(255,255,255,0.35)', width: 1, dash: 'dot' }
  });

  // الوسوم من غير أي خلفية
  var anns = [];
  for (var k = 0; k < 4; k++) {
    anns.push({
      xref: 'x', yref: 'y', x: 0, y: 0, text: '', showarrow: false, visible: false,
      font: { color: L[k].col, size: (k < 2 ? 12 : 11) }, align: 'center', borderpad: 0
    });
  }
  // وسم آخر سعر على محور السعر
  anns.push({
    xref: 'paper', yref: 'y', x: 1, y: last, xanchor: 'left', yanchor: 'middle',
    text: '<b>' + last.toFixed(DEC) + '</b>', showarrow: false,
    font: { color: '#ffffff', size: 11 },
    bgcolor: (last >= D.o[n - 1] ? D.up : D.down), borderpad: 2
  });
  // سعر POC-W وسعر POC-D بخط أصغر
  [2, 3].forEach(function (k) {
    anns.push({
      xref: 'x', yref: 'y', x: 0, y: 0, text: '', showarrow: false, visible: false,
      font: { color: L[k].col, size: 10 }, align: 'center', borderpad: 0
    });
  });

  var layout = {
    paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
    font: { color: fg, size: 11 },
    margin: { l: 4, r: 58, t: 46, b: 44 },
    showlegend: false, dragmode: false, hovermode: false,
    shapes: shapes, annotations: anns,
    xaxis: {
      domain: [0, 1], anchor: 'y2', range: xr, rangeslider: { visible: false },
      showgrid: false, zeroline: false, tickmode: 'array',
      tickvals: init ? init.tv : [], ticktext: init ? init.tt : [], tickangle: 0
    },
    yaxis: {
      domain: [0.26, 1], anchor: 'x', side: 'right', fixedrange: true,
      gridcolor: grid, zeroline: false, range: init ? init.yr : undefined,
      tickmode: 'array', tickvals: init ? init.ytv : [],
      tickformat: ',.' + DEC + 'f'
    },
    yaxis2: {
      domain: [0, 0.22], anchor: 'x', side: 'right', fixedrange: true,
      gridcolor: grid, zeroline: false, tickformat: '.2s', nticks: 3,
      range: init ? init.y2r : undefined
    }
  };

  var config = {
    responsive: true, displayModeBar: false, displaylogo: false,
    scrollZoom: false, doubleClick: false
  };

  var pending = false;
  function draw() {
    var c = compute();
    if (!c) return;
    var upd = {
      'xaxis.range': [xr[0], xr[1]],
      'yaxis.range': c.yr, 'yaxis.tickvals': c.ytv,
      'yaxis2.range': c.y2r,
      'xaxis.tickvals': c.tv, 'xaxis.ticktext': c.tt
    };
    var au = annUpdate(c.yr[0], c.yr[1]);
    for (var key in au) { upd[key] = au[key]; }
    Plotly.relayout(gd, upd);
  }
  function schedule() {
    if (pending) return;
    pending = true;
    requestAnimationFrame(function () { pending = false; draw(); });
  }

  Plotly.newPlot(gd, traces, layout, config).then(function () { draw(); });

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
    var nw = clamp(w * ratio, 8, n + 6);
    var rect = gd.getBoundingClientRect();
    var a = clamp((clientX - rect.left - plotLeft()) / plotW(), 0, 1);
    var xa = xr[0] + a * w;
    xr = [xa - a * nw, xa + (1 - a) * nw];
    clampX();
    schedule();
  }

  var ptrs = {};
  var mode = null, lock = null;
  var sx = 0, sy = 0, lx = 0, ly = 0, pd = 0, lastTap = 0;

  function ids() { return Object.keys(ptrs); }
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
    if (c === 1) { mode = 'drag'; lock = null; sx = lx = e.clientX; sy = ly = e.clientY; }
    else if (c === 2) { mode = 'pinch'; pd = pdist(); }
  }, true);

  gd.addEventListener('pointermove', function (e) {
    if (!ptrs[e.pointerId]) return;
    ptrs[e.pointerId].x = e.clientX;
    ptrs[e.pointerId].y = e.clientY;
    var c = ids().length;
    if (mode === 'drag' && c === 1) {
      if (!lock) {
        var tx = e.clientX - sx, ty = e.clientY - sy;
        if (Math.abs(tx) < 6 && Math.abs(ty) < 6) return;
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
    // ضغطتين سريعتين = رجوع التمركز الرأسي للوضع الطبيعي
    if (e.type === 'pointerup' && mode === 'drag' && !lock && ids().length === 1) {
      var now = Date.now();
      if (now - lastTap < 320) { yfrac = 0; vscale = 1; schedule(); lastTap = 0; }
      else { lastTap = now; }
    }
    delete ptrs[e.pointerId];
    var k = ids();
    if (k.length === 0) { mode = null; lock = null; }
    else if (k.length === 1) {
      mode = 'drag'; lock = null;
      sx = lx = ptrs[k[0]].x; sy = ly = ptrs[k[0]].y;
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
    xr = [xr[1] - nw, xr[1]];   // آخر شمعة تفضل ثابتة
    clampX();
    schedule();
  }
  document.getElementById('hplus').addEventListener('click', function () { zoomBtn(1 / 1.3); });
  document.getElementById('hminus').addEventListener('click', function () { zoomBtn(1.3); });
  document.getElementById('vplus').addEventListener('click', function () {
    vscale = Math.min(8, vscale * 1.25); schedule();
  });
  document.getElementById('vminus').addEventListener('click', function () {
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


def build_chart_html(data: pd.DataFrame, lv) -> str:
    close = data["Close"]
    e100 = close.ewm(span=100, adjust=False, min_periods=100).mean()
    e50 = close.ewm(span=50, adjust=False, min_periods=50).mean()

    def series(s):
        return [None if pd.isna(v) else round(float(v), 3) for v in s]

    last = float(close.iloc[-1])
    lv = lv or {}
    payload = {
        "yr": [int(v) for v in data.index.year],
        "mo": [int(v) - 1 for v in data.index.month],
        "dy": [int(v) for v in data.index.day],
        "o": data["Open"].round(3).tolist(),
        "h": data["High"].round(3).tolist(),
        "l": data["Low"].round(3).tolist(),
        "c": data["Close"].round(3).tolist(),
        "v": data["Volume"].fillna(0).round(0).tolist(),
        "e100": series(e100),
        "e50": series(e50),
        "pw": lv.get("pw"),
        "pd": lv.get("pd"),
        "dec": 3 if last < 1 else 2,
        "nview": N_VIEW,
        "up": UP,
        "down": DOWN,
    }
    html = CHART_TEMPLATE.replace("__DATA__", json.dumps(payload))
    html = html.replace("__H__", str(FALLBACK_H))
    return html


# ---------------------------------------------------------------- لوحة الشارت
def draw_panel():
    symbol = st.session_state["sym"]
    ticker = symbol + ".CA"

    # اسم السهم بخط صغير (وتحته مسافة صغيرة قبل أزرار الشارت)
    st.markdown(
        f"<div style='font-size:0.85rem; opacity:0.85; margin-bottom:6px;'>"
        f"{symbol} — {NAMES.get(symbol, symbol)}</div>",
        unsafe_allow_html=True,
    )

    ph = st.empty()
    ph.markdown(loader_html(), unsafe_allow_html=True)
    try:
        data = load_prices(ticker, "1wk", WEEKLY_PERIOD)
    except Exception as e:  # noqa: BLE001
        data = pd.DataFrame()
        st.error(f"حصل خطأ أثناء تحميل البيانات: {e}")
    lv = single_levels(ticker) if len(data) else None
    ph.empty()

    if data.empty:
        st.warning(f"مفيش بيانات أسبوعية للرمز {ticker}.")
    else:
        data = data.tail(MAX_CANDLES)
        components.html(build_chart_html(data, lv), height=FALLBACK_H)

    # عناصر السكانر الأربعة: الضغط عليها بيعيد ترتيب الأسهم
    sel = st.session_state.get("scan_sel", [])
    with st.container(key="scan"):
        cols = st.columns(4)
        for col, (k, label) in zip(cols, SCAN_ITEMS):
            with col:
                st.button(
                    label,
                    key=f"scan_{k}",
                    type="primary" if k in sel else "secondary",
                    on_click=toggle_scan,
                    args=(k,),
                )

    with st.container(key="ctrl"):
        st.button(
            "☰ القائمة" if st.session_state["full"] else "⛶ ملء الشاشة",
            key="fs",
            on_click=toggle_full,
        )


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
            query = st.text_input(
                "بحث", key="q", placeholder="بحث", label_visibility="collapsed"
            )
            wl_box = st.container(key="wl", height=LIST_H)

        with right:
            with st.container(key="chart"):
                draw_panel()

# القائمة بتتملّى في الآخر، بعد ما الشارت يظهر (التحليل الجماعي ممكن ياخد وقت)
if wl_box is not None:
    with wl_box:
        ph_list = st.empty()
        ph_list.markdown(loader_html("تحليل"), unsafe_allow_html=True)
        SCAN = load_scan(tuple(SYMBOLS))
        if not SCAN:
            load_scan.clear()  # ما نخزّنش نتيجة فاضية
        ph_list.empty()

        order = filter_symbols(
            rank_symbols(st.session_state.get("scan_sel", [])), query
        )
        if not order:
            st.markdown(
                "<div style='text-align:center; font-size:0.7rem; opacity:0.6;'>لا نتائج</div>",
                unsafe_allow_html=True,
            )
        for s in order:
            st.button(
                fmt(s),
                key=f"b_{s}",
                type="primary" if s == st.session_state["sym"] else "secondary",
                on_click=select_sym,
                args=(s,),
            )

# رابط تعديل الكود في آخر الصفحة
st.markdown(
    "<div style='text-align:center; font-size:0.7rem; opacity:0.55; padding:8px 0 2px 0;'>"
    "<a href='https://github.com/shenouda-habib/Egx-Tech-Charts/edit/main/app.py' "
    "target='_blank' style='color:inherit;'>تعديل الكود ✏️</a></div>",
    unsafe_allow_html=True,
)
