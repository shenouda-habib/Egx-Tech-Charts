import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from plotly.subplots import make_subplots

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
      /* مسافة فاضية تحت عشان أيقونة Streamlit ما تغطيش الأزرار */
      .block-container { padding: 1rem 0.5rem 5rem 0.5rem; }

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
      div[data-testid="stPlotlyChart"] { direction: ltr; }

      /* صف الأزرار الصغيرة تحت الشارت */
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
TIMEFRAMES = {
    "دقيقة": ("1m", "7d", "%d/%m<br>%H:%M"),
    "5 د": ("5m", "60d", "%d/%m<br>%H:%M"),
    "15 د": ("15m", "60d", "%d/%m<br>%H:%M"),
    "30 د": ("30m", "60d", "%d/%m<br>%H:%M"),
    "ساعة": ("1h", "730d", "%d/%m<br>%H:%M"),
    "يومي": ("1d", "max", "%d/%m/%y"),
    "أسبوعي": ("1wk", "max", "%d/%m/%y"),
    "شهري": ("1mo", "max", "%m/%y"),
}

UP = "#26a69a"
DOWN = "#ef5350"
MAX_CANDLES = 1500  # أقصى عدد شموع نحمّله في الشارت (للسرعة)
N_VIEW = 100  # عدد الشموع الظاهرة عند فتح الشارت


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


# ---------------------------------------------------------------- لوحة الشارت
def draw_panel():
    tf_name = st.session_state.get("tf", "يومي")
    chart_h = int(st.session_state.get("h", 600))
    interval, period, date_fmt = TIMEFRAMES[tf_name]
    symbol = st.session_state["sym"]
    ticker = symbol + ".CA"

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
        total = len(data)
        n_view = min(N_VIEW, total)
        view = data.iloc[-n_view:]

        x = data.index.strftime(date_fmt)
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
                open=data["Open"],
                high=data["High"],
                low=data["Low"],
                close=data["Close"],
                increasing_line_color=UP,
                decreasing_line_color=DOWN,
                increasing_fillcolor=UP,
                decreasing_fillcolor=DOWN,
                name="السعر",
            ),
            row=1,
            col=1,
        )
        vol_colors = np.where(data["Close"] >= data["Open"], UP, DOWN)
        fig.add_trace(
            go.Bar(x=x, y=data["Volume"], marker_color=vol_colors, name="الحجم"),
            row=2,
            col=1,
        )

        lo, hi = float(view["Low"].min()), float(view["High"].max())
        pad = (hi - lo) * 0.06 or hi * 0.02
        vmax = float(view["Volume"].max())

        fig.update_xaxes(
            type="category",
            nticks=4,
            tickangle=0,
            tickfont=dict(size=10),
            rangeslider_visible=False,
            range=[total - n_view - 0.5, total + 2.5],
        )
        fig.update_yaxes(side="right")
        fig.update_yaxes(range=[lo - pad, hi + pad], row=1, col=1)
        fig.update_yaxes(range=[0, vmax * 1.15 if vmax > 0 else 1], row=2, col=1)
        fig.update_layout(
            height=chart_h,
            margin=dict(l=0, r=0, t=6, b=0),
            showlegend=False,
            dragmode="pan",
            hovermode="x unified",
        )
        st.plotly_chart(
            fig,
            use_container_width=True,
            config={
                "scrollZoom": True,
                "displaylogo": False,
                "displayModeBar": False,
                "doubleClick": "reset",
            },
        )

    # أزرار صغيرة تحت الشارت
    with st.container(key="ctrl"):
        c1, c2 = st.columns(2)
        with c1:
            with st.popover(f"⏱ {tf_name}"):
                st.radio(
                    "الفريم الزمني",
                    list(TIMEFRAMES.keys()),
                    index=5,
                    key="tf",
                )
                st.slider("ارتفاع الشارت", 400, 1000, 600, step=50, key="h")
                if st.button("🔄 تحديث الأسعار"):
                    st.cache_data.clear()
                    st.rerun()
        with c2:
            st.button(
                "☰ القائمة" if st.session_state["full"] else "⛶ ملء الشاشة",
                key="fs",
                on_click=toggle_full,
            )


# ---------------------------------------------------------------- الواجهة
with st.container(key="main"):
    if st.session_state["full"]:
        with st.container(key="chart"):
            draw_panel()
    else:
        left, right = st.columns([1, 6])

        with left:
            list_height = int(st.session_state.get("h", 600)) + 100
            with st.container(key="wl", height=list_height):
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
