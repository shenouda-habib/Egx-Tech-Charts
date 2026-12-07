import json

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

st.markdown(
    """
    <style>
      /* إخفاء الشريط العلوي (النقط التلاتة وأيقونة GitHub وFork) */
      header[data-testid="stHeader"], .stAppHeader,
      [data-testid="stToolbar"], [data-testid="stAppToolbar"],
      [data-testid="stMainMenu"], [data-testid="stAppDeployButton"],
      [data-testid="stDecoration"], #MainMenu, footer {
        display: none !important; visibility: hidden !important;
      }

      .stApp { direction: rtl; }
      .block-container { padding: 0.8rem 0.5rem 3rem 0.5rem; }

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
      .st-key-chart { direction: rtl; }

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

      /* صف الأزرار الصغيرة تحت الشارت (على الشمال بعيد عن أيقونة Streamlit) */
      .st-key-ctrl { direction: ltr; }
      .st-key-main .st-key-ctrl div[data-testid="stHorizontalBlock"] {
        flex-wrap: wrap !important; gap: 0.35rem !important;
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
        padding: 2px 12px; min-height: 0; font-size: 0.8rem;
      }

      /* أزرار قائمة الأسهم */
      .st-key-wl { padding-top: 4px; }
      .st-key-wl [data-testid="stVerticalBlock"] { gap: 2px; padding-top: 4px; }
      .st-key-wl .stButton, .st-key-wl [data-testid="stButton"] { width: 100%; }
      .st-key-wl button {
        width: 100%; min-height: 0; padding: 3px 2px; border: none;
        background: transparent;
      }
      .st-key-wl button p {
        white-space: pre-line; text-align: center; font-size: 0.78rem;
        line-height: 1.2; margin: 0;
      }
      .st-key-wl button[kind="primary"],
      .st-key-wl [data-testid="stBaseButton-primary"] {
        background: rgba(128, 128, 128, 0.30);
      }
    </style>
    """,
    unsafe_allow_html=True,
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
for line in RAW_STOCKS.strip().splitlines():
    sym, en = line.split("|", 1)
    sym = sym.strip()
    SYMBOLS.append(sym)
    NAMES[sym] = AR_NAMES.get(sym) or en

# ---------------------------------------------------------------- الفريمات
# التاريخ في سطرين (فوق: اليوم/الشهر، تحت: السنة أو الساعة) عشان نحط تواريخ أكتر
TIMEFRAMES = {
    "دقيقة": ("1m", "7d", "%d/%m<br>%H:%M"),
    "5 د": ("5m", "60d", "%d/%m<br>%H:%M"),
    "15 د": ("15m", "60d", "%d/%m<br>%H:%M"),
    "30 د": ("30m", "60d", "%d/%m<br>%H:%M"),
    "ساعة": ("1h", "730d", "%d/%m<br>%H:%M"),
    "يومي": ("1d", "max", "%d/%m<br>%Y"),
    "أسبوعي": ("1wk", "max", "%d/%m<br>%Y"),
    "شهري": ("1mo", "max", "%m<br>%Y"),
}

UP = "#26a69a"
DOWN = "#ef5350"
MAX_CANDLES = 1500  # أقصى عدد شموع نحمّله في الشارت (للسرعة)
N_VIEW = 100  # عدد الشموع الظاهرة عند فتح الشارت
FALLBACK_H = 600  # ارتفاع احتياطي (الصفحة بتغيّره حسب الشاشة)
LIST_H = 640  # ارتفاع قائمة الأسهم


@st.cache_data(ttl=300, show_spinner="جاري تحميل الأسعار...")
def load_prices(ticker: str, interval: str, period: str) -> pd.DataFrame:
    df = yf.Ticker(ticker).history(period=period, interval=interval, auto_adjust=False)
    if df is None or df.empty:
        return pd.DataFrame()
    df = df[["Open", "High", "Low", "Close", "Volume"]].dropna(
        subset=["Open", "High", "Low", "Close"]
    )
    idx = df.index
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_convert("Africa/Cairo").tz_localize(None)
    df.index = idx
    return df


@st.cache_data(ttl=600, show_spinner="جاري تحميل أسعار كل الأسهم... (أول مرة بتاخد وقت)")
def load_watchlist(symbols: tuple) -> dict:
    tickers = [s + ".CA" for s in symbols]
    out = {}
    try:
        raw = yf.download(
            tickers,
            period="5d",
            interval="1d",
            group_by="ticker",
            auto_adjust=False,
            progress=False,
            threads=True,
        )
    except Exception:  # noqa: BLE001
        return out
    if raw is None or raw.empty:
        return out
    for s in symbols:
        try:
            close = raw[s + ".CA"]["Close"].dropna()
        except KeyError:
            continue
        if len(close) >= 2:
            out[s] = (
                float(close.iloc[-1]),
                float((close.iloc[-1] / close.iloc[-2] - 1) * 100),
            )
        elif len(close) == 1:
            out[s] = (float(close.iloc[-1]), None)
    return out


WL = load_watchlist(tuple(SYMBOLS))
if not WL:
    load_watchlist.clear()  # ما نخزّنش نتيجة فاضية


def fmt(sym: str) -> str:
    info = WL.get(sym)
    if not info or info[1] is None:
        return f"{sym}\n:gray[—]"
    pct = info[1]
    color = "green" if pct > 0 else "red" if pct < 0 else "gray"
    return f"{sym}\n:{color}[{pct:+.2f}%]"


if "sym" not in st.session_state:
    st.session_state["sym"] = SYMBOLS[0]
if "full" not in st.session_state:
    st.session_state["full"] = False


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
  .btns { position: absolute; top: 4px; left: 4px; display: flex; gap: 4px; z-index: 10; }
  .btns button {
    min-width: 34px; height: 26px; border-radius: 6px;
    border: 1px solid rgba(128,128,128,0.5);
    background: rgba(128,128,128,0.18); color: __FG__;
    font: 13px sans-serif; line-height: 1; padding: 0 4px;
    touch-action: manipulation;
  }
  .leg {
    position: absolute; top: 8px; right: 54px; z-index: 9;
    font: 11px sans-serif; text-align: right; pointer-events: none;
  }
  .leg span { margin-left: 8px; }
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
<div class="leg" id="leg"></div>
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
  var idx = D.o.map(function (_, i) { return i; });
  var hover = idx.map(function (i) {
    return D.x[i].replace(/<br>/g, ' ') + '<br>O ' + D.o[i] + '  H ' + D.h[i] +
           '<br>L ' + D.l[i] + '  C ' + D.c[i];
  });
  var vcol = idx.map(function (i) { return D.c[i] >= D.o[i] ? D.up : D.down; });
  var fg = D.dark ? '#cfcfcf' : '#333333';
  var grid = D.dark ? 'rgba(255,255,255,0.08)' : 'rgba(0,0,0,0.08)';
  var ecol = ['#ffb300', '#42a5f5'];

  // مفتاح الألوان (EMA / VP) فوق على اليمين
  var legHtml = D.emas.map(function (e, k) {
    return '<span style="color:' + ecol[k % 2] + '">EMA' + e.p + '</span>';
  }).join('');
  if (D.vp) legHtml += '<span style="color:#ffc107">VP</span>';
  document.getElementById('leg').innerHTML = legHtml;

  // حالة العرض: مدى الشموع الظاهرة، وتكبير السعر، وإزاحته رأسياً
  var xr = [n - nview - 0.5, n + 2.5];
  var vscale = 1;
  var yfrac = 0;

  function clamp(v, a, b) { return Math.max(a, Math.min(b, v)); }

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
    return (l && l.xaxis && l.xaxis._length) || Math.max(100, gd.clientWidth - 54);
  }
  function plotH() {
    var l = gd._fullLayout;
    return (l && l.yaxis && l.yaxis._length) || Math.max(100, (gd.clientHeight - 78) * 0.74);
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

  // Volume Profile: حجم التداول موزع على مستويات السعر للشموع الظاهرة
  function vpCalc(lo, hi, mn, mx) {
    var nb = D.vpBins;
    var R = mx - mn;
    if (!(R > 0)) return null;
    var bh = R / nb;
    var vols = [];
    for (var z = 0; z < nb; z++) vols.push(0);
    for (var i = lo; i <= hi; i++) {
      var l = D.l[i], h = D.h[i], v = D.v[i];
      if (!(v > 0)) continue;
      var b0 = Math.min(nb - 1, Math.max(0, Math.floor((l - mn) / bh)));
      var b1 = Math.min(nb - 1, Math.max(0, Math.floor((h - mn) / bh)));
      if (h <= l || b0 === b1) { vols[b0] += v; continue; }
      for (var j = b0; j <= b1; j++) {
        var bl = mn + j * bh, bu = bl + bh;
        var ov = Math.min(h, bu) - Math.max(l, bl);
        if (ov > 0) vols[j] += v * ov / (h - l);
      }
    }
    var mxv = 0, pj = 0;
    for (var q = 0; q < nb; q++) { if (vols[q] > mxv) { mxv = vols[q]; pj = q; } }
    var cs = [], col = [];
    for (q = 0; q < nb; q++) {
      cs.push(mn + bh * (q + 0.5));
      col.push(q === pj ? 'rgba(255,193,7,0.55)' : 'rgba(120,144,200,0.35)');
    }
    return { x: vols, y: cs, w: bh * 0.9, col: col, R: (mxv > 0 ? mxv / 0.28 : 1) };
  }

  // يحسب كل حاجة من حالة العرض الحالية
  function compute() {
    var lo = Math.max(0, Math.ceil(xr[0]));
    var hi = Math.min(n - 1, Math.floor(xr[1]));
    if (hi < lo) return null;
    var mn = Infinity, mx = -Infinity, vm = 0;
    for (var i = lo; i <= hi; i++) {
      if (D.l[i] < mn) mn = D.l[i];
      if (D.h[i] > mx) mx = D.h[i];
      if (D.v[i] > vm) vm = D.v[i];
    }
    var vp = D.vp ? vpCalc(lo, hi, mn, mx) : null;
    var R = mx - mn;
    if (!(R > 0)) R = Math.abs(mx) * 0.02 || 1;
    var a = mn - 0.06 * R, b = mx + 0.14 * R;
    var c = (a + b) / 2, hh = (b - a) / 2 / vscale;
    var ya = c - hh + yfrac * 2 * hh, yb = ya + 2 * hh;

    // أرقام السعر: رقم تقريباً كل 26 بكسل
    var N = Math.max(5, Math.floor(plotH() / 26));
    var step = niceStep((yb - ya) / N);
    var ytv = [];
    for (var q = Math.ceil(ya / step); q * step <= yb; q++) {
      ytv.push(Math.round(q * step * 1e6) / 1e6);
      if (ytv.length > 80) break;
    }

    // أرقام التاريخ: تاريخ تقريباً كل 36 بكسل
    var k = Math.max(4, Math.floor(plotW() / 36));
    var tv = [], tt = [];
    for (var j = 0; j < k; j++) {
      var p = lo + Math.round((hi - lo) * (j + 0.5) / k);
      if (tv.indexOf(p) < 0) { tv.push(p); tt.push(D.x[p]); }
    }
    return {
      yr: [ya, yb], ytv: ytv,
      y2r: [0, vm > 0 ? vm * 1.15 : 1], tv: tv, tt: tt, vp: vp
    };
  }

  var init = compute();

  var traces = [];
  var vpIdx = -1;
  if (D.vp) {
    var v0 = init && init.vp;
    traces.push({
      type: 'bar', orientation: 'h',
      x: v0 ? v0.x : [], y: v0 ? v0.y : [], width: v0 ? v0.w : 1,
      marker: { color: v0 ? v0.col : [] },
      xaxis: 'x3', yaxis: 'y', hoverinfo: 'skip', name: ''
    });
    vpIdx = 0;
  }
  traces.push({
    type: 'candlestick', x: idx, open: D.o, high: D.h, low: D.l, close: D.c,
    increasing: { line: { color: D.up }, fillcolor: D.up },
    decreasing: { line: { color: D.down }, fillcolor: D.down },
    hovertext: hover, hoverinfo: 'text', xaxis: 'x', yaxis: 'y', name: ''
  });
  traces.push({
    type: 'bar', x: idx, y: D.v, marker: { color: vcol },
    hoverinfo: 'skip', xaxis: 'x', yaxis: 'y2', name: ''
  });
  D.emas.forEach(function (e, k) {
    traces.push({
      type: 'scatter', mode: 'lines', x: idx, y: e.v,
      line: { color: ecol[k % 2], width: 1.6 },
      connectgaps: false, hoverinfo: 'skip', xaxis: 'x', yaxis: 'y', name: ''
    });
  });

  var layout = {
    paper_bgcolor: 'rgba(0,0,0,0)', plot_bgcolor: 'rgba(0,0,0,0)',
    font: { color: fg, size: 11 },
    margin: { l: 4, r: 50, t: 36, b: 42 },
    showlegend: false, dragmode: false, hovermode: 'x',
    xaxis: {
      domain: [0, 1], anchor: 'y2', range: xr, rangeslider: { visible: false },
      showgrid: false, zeroline: false, tickmode: 'array',
      tickvals: init ? init.tv : [], ticktext: init ? init.tt : [], tickangle: 0
    },
    yaxis: {
      domain: [0.26, 1], anchor: 'x', side: 'right', fixedrange: true,
      gridcolor: grid, zeroline: false, range: init ? init.yr : undefined,
      tickmode: 'array', tickvals: init ? init.ytv : [], tickformat: ',.2~f'
    },
    yaxis2: {
      domain: [0, 0.22], anchor: 'x', side: 'right', fixedrange: true,
      gridcolor: grid, zeroline: false, tickformat: '.2s', nticks: 3,
      range: init ? init.y2r : undefined
    }
  };
  if (D.vp) {
    // الأعمدة بتبدأ من الحافة اليمين وبتكبر ناحية الشمال
    layout.xaxis3 = {
      overlaying: 'x', anchor: 'y', visible: false, fixedrange: true,
      range: [init && init.vp ? init.vp.R : 1, 0]
    };
  }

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
    if (vpIdx >= 0 && c.vp) {
      upd['xaxis3.range'] = [c.vp.R, 0];
      Plotly.update(gd, {
        x: [c.vp.x], y: [c.vp.y], width: [c.vp.w], 'marker.color': [c.vp.col]
      }, upd, [vpIdx]);
    } else {
      Plotly.relayout(gd, upd);
    }
  }
  function schedule() {
    if (pending) return;
    pending = true;
    requestAnimationFrame(function () { pending = false; draw(); });
  }

  Plotly.newPlot(gd, traces, layout, config);

  // ---------- الحركة باللمس
  function panX(dx) {
    var w = xr[1] - xr[0];
    var d = dx * w / plotW();
    xr = [xr[0] - d, xr[1] - d];
    clampX();
    schedule();
  }
  function panY(dy) {
    yfrac = clamp(yfrac + dy / plotH(), -2, 2);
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
  var sx = 0, sy = 0, lx = 0, ly = 0, pd = 0;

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


def build_chart_html(
    data: pd.DataFrame, date_fmt: str, emas: list, vp_on: bool, vp_bins: int
) -> str:
    dark = st.get_option("theme.base") != "light"
    payload = {
        "x": data.index.strftime(date_fmt).tolist(),
        "o": data["Open"].round(3).tolist(),
        "h": data["High"].round(3).tolist(),
        "l": data["Low"].round(3).tolist(),
        "c": data["Close"].round(3).tolist(),
        "v": data["Volume"].fillna(0).round(0).tolist(),
        "emas": emas,
        "vp": bool(vp_on),
        "vpBins": int(vp_bins),
        "nview": N_VIEW,
        "dark": dark,
        "up": UP,
        "down": DOWN,
    }
    html = CHART_TEMPLATE.replace("__DATA__", json.dumps(payload))
    html = html.replace("__H__", str(FALLBACK_H))
    html = html.replace("__FG__", "#cfcfcf" if dark else "#333333")
    return html


def compute_emas(data: pd.DataFrame, periods: list) -> list:
    out = []
    seen = set()
    for p in periods:
        if not p or p < 2 or p in seen:
            continue
        seen.add(p)
        ser = data["Close"].ewm(span=p, adjust=False, min_periods=p).mean()
        out.append(
            {"p": int(p), "v": [None if pd.isna(v) else round(float(v), 3) for v in ser]}
        )
    return out


# ---------------------------------------------------------------- لوحة الشارت
def draw_panel():
    tf_name = st.session_state.get("tf", "يومي")
    interval, period, date_fmt = TIMEFRAMES[tf_name]
    symbol = st.session_state["sym"]
    ticker = symbol + ".CA"

    # إعدادات المؤشرات (من القوايم اللي تحت الشارت)
    ema_on = st.session_state.get("ema_on", True)
    ema1 = int(st.session_state.get("ema1", 20))
    ema2 = int(st.session_state.get("ema2", 50))
    vp_on = st.session_state.get("vp_on", True)
    vp_bins = int(st.session_state.get("vp_bins", 24))

    # اسم السهم بخط صغير
    st.markdown(
        f"<div style='font-size:0.85rem; opacity:0.85;'>"
        f"{symbol} — {NAMES.get(symbol, symbol)}</div>",
        unsafe_allow_html=True,
    )

    try:
        data = load_prices(ticker, interval, period)
    except Exception as e:  # noqa: BLE001
        data = pd.DataFrame()
        st.error(f"حصل خطأ أثناء تحميل البيانات: {e}")

    if data.empty:
        st.warning(
            f"مفيش بيانات للرمز {ticker} على فريم {tf_name}. "
            "جرّب فريم تاني من الزرار اللي تحت."
        )
    else:
        data = data.tail(MAX_CANDLES)
        emas = compute_emas(data, [ema1, ema2]) if ema_on else []
        components.html(
            build_chart_html(data, date_fmt, emas, vp_on, vp_bins), height=FALLBACK_H
        )

    # أزرار صغيرة تحت الشارت
    with st.container(key="ctrl"):
        c1, c2, c3, c4 = st.columns(4)
        with c1:
            with st.popover(f"⏱ {tf_name}"):
                st.radio(
                    "الفريم الزمني",
                    list(TIMEFRAMES.keys()),
                    index=5,
                    key="tf",
                )
                if st.button("🔄 تحديث الأسعار"):
                    st.cache_data.clear()
                    st.rerun()
        with c2:
            st.button(
                "☰ القائمة" if st.session_state["full"] else "⛶ ملء الشاشة",
                key="fs",
                on_click=toggle_full,
            )
        with c3:
            with st.popover("EMA"):
                st.toggle("إظهار EMA", value=True, key="ema_on")
                st.number_input(
                    "الفترة الأولى", min_value=2, max_value=400, value=20, step=1, key="ema1"
                )
                st.number_input(
                    "الفترة التانية (0 = إلغاء)",
                    min_value=0, max_value=400, value=50, step=1, key="ema2",
                )
        with c4:
            with st.popover("VP"):
                st.toggle("إظهار Volume Profile", value=True, key="vp_on")
                st.number_input(
                    "عدد المستويات", min_value=8, max_value=80, value=24, step=2, key="vp_bins"
                )


# ---------------------------------------------------------------- الواجهة
with st.container(key="main"):
    if st.session_state["full"]:
        with st.container(key="chart"):
            draw_panel()
    else:
        left, right = st.columns([1, 6])

        with left:
            with st.container(key="wl", height=LIST_H):
                for s in SYMBOLS:
                    is_sel = s == st.session_state["sym"]
                    if st.button(
                        fmt(s),
                        key=f"b_{s}",
                        type="primary" if is_sel else "secondary",
                    ):
                        st.session_state["sym"] = s
                        st.rerun()

        with right:
            with st.container(key="chart"):
                draw_panel()

# رابط تعديل الكود في آخر الصفحة
st.markdown(
    "<div style='text-align:center; font-size:0.7rem; opacity:0.55; padding:8px 0 2px 0;'>"
    "<a href='https://github.com/shenouda-habib/Egx-Tech-Charts/edit/main/app.py' "
    "target='_blank' style='color:inherit;'>تعديل الكود ✏️</a></div>",
    unsafe_allow_html=True,
)
