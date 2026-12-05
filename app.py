import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(
    page_title="شارت البورصة المصرية",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      .stApp { direction: rtl; }
      div[data-testid="stPlotlyChart"] { direction: ltr; }
      .block-container { padding-top: 1.2rem; padding-left: 0.6rem; padding-right: 0.6rem; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------- الأسهم
# الصيغة: الرمز|الاسم. القائمة مرتبة تقريباً حسب القيمة السوقية.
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

# أسماء عربية لأشهر الأسهم (للبحث بالعربي)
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


def build_stocks():
    out = {}
    for line in RAW_STOCKS.strip().splitlines():
        sym, en = line.split("|", 1)
        sym = sym.strip()
        ar = AR_NAMES.get(sym)
        label = f"{sym} — {ar} · {en}" if ar else f"{sym} — {en}"
        out[label] = sym
    return out


STOCKS = build_stocks()

# ---------------------------------------------------------------- الفريمات
TIMEFRAMES = {
    "دقيقة": ("1m", "7d", "%d/%m %H:%M"),
    "5 دقائق": ("5m", "60d", "%d/%m %H:%M"),
    "15 دقيقة": ("15m", "60d", "%d/%m %H:%M"),
    "30 دقيقة": ("30m", "60d", "%d/%m %H:%M"),
    "ساعة": ("1h", "730d", "%d/%m %H:%M"),
    "يومي": ("1d", "max", "%d/%m/%Y"),
    "أسبوعي": ("1wk", "max", "%d/%m/%Y"),
    "شهري": ("1mo", "max", "%m/%Y"),
}

UP = "#26a69a"
DOWN = "#ef5350"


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


# ---------------------------------------------------------------- الواجهة
st.markdown("### 📈 شارت البورصة المصرية")

c1, c2 = st.columns([3, 2])
with c1:
    label = st.selectbox(f"السهم ({len(STOCKS)} سهم، اكتب للبحث)", list(STOCKS.keys()))
with c2:
    custom = st.text_input("أو اكتب رمز سهم آخر", placeholder="مثال: ORHD")

symbol = STOCKS[label]
ticker = symbol + ".CA"
if custom.strip():
    ticker = custom.strip().upper()
    if not ticker.startswith("^") and not ticker.endswith(".CA"):
        ticker += ".CA"

tf_name = st.radio("الفريم الزمني", list(TIMEFRAMES.keys()), index=5, horizontal=True)
interval, period, date_fmt = TIMEFRAMES[tf_name]

c3, c4 = st.columns([4, 1])
with c3:
    n_candles = st.slider("عدد الشموع المعروضة", 30, 500, 120, step=10)
with c4:
    st.write("")
    if st.button("🔄 تحديث"):
        st.cache_data.clear()

try:
    data = load_prices(ticker, interval, period)
except Exception as e:  # noqa: BLE001
    data = pd.DataFrame()
    st.error(f"حصل خطأ أثناء تحميل البيانات: {e}")

if data.empty:
    st.warning(
        f"مفيش بيانات للرمز {ticker} على فريم {tf_name}. "
        "جرّب فريم تاني. بعض الأسهم قليلة التداول مش متاحة على Yahoo "
        "أو بيانات فريماتها القصيرة ناقصة."
    )
    st.stop()

df = data.tail(n_candles)

last = df["Close"].iloc[-1]
prev = df["Close"].iloc[-2] if len(df) > 1 else last
chg = last - prev
chg_pct = (chg / prev * 100) if prev else 0

m1, m2, m3 = st.columns(3)
m1.metric("آخر سعر", f"{last:,.2f}")
m2.metric("التغير عن الشمعة السابقة", f"{chg:+,.2f}", f"{chg_pct:+.2f}%")
m3.metric("وقت آخر شمعة", df.index[-1].strftime(date_fmt))

# ---------------------------------------------------------------- الشارت
x = df.index.strftime(date_fmt)

fig = make_subplots(
    rows=2,
    cols=1,
    shared_xaxes=True,
    row_heights=[0.75, 0.25],
    vertical_spacing=0.03,
)

fig.add_trace(
    go.Candlestick(
        x=x,
        open=df["Open"],
        high=df["High"],
        low=df["Low"],
        close=df["Close"],
        increasing_line_color=UP,
        decreasing_line_color=DOWN,
        increasing_fillcolor=UP,
        decreasing_fillcolor=DOWN,
        name="السعر",
    ),
    row=1,
    col=1,
)

vol_colors = np.where(df["Close"] >= df["Open"], UP, DOWN)
fig.add_trace(
    go.Bar(x=x, y=df["Volume"], marker_color=vol_colors, name="الحجم"),
    row=2,
    col=1,
)

fig.update_xaxes(type="category", nticks=6, tickangle=0, rangeslider_visible=False)
fig.update_yaxes(side="right")
fig.update_layout(
    height=640,
    margin=dict(l=0, r=0, t=10, b=0),
    showlegend=False,
    dragmode="pan",
    hovermode="x unified",
)

st.plotly_chart(
    fig,
    use_container_width=True,
    config={"scrollZoom": True, "displaylogo": False},
)

st.caption(
    f"الرمز: {ticker} • المصدر: Yahoo Finance (متأخر حوالي 15 دقيقة، وغير رسمي) • "
    "التوقيت: القاهرة"
)
