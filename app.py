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
      .stApp { direction: rtl; }
      .block-container { padding: 0.8rem 0.5rem 1rem 0.5rem; }

      /* التقسيمة: قائمة على الشمال والشارت على اليمين، حتى على الموبايل */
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

      /* شكل قائمة الأسهم */
      .st-key-wl [data-testid="stRadio"] label > div:first-of-type { display: none; }
      .st-key-wl [data-testid="stRadio"] label {
        padding: 3px 2px; margin: 0; width: 100%; border-radius: 6px;
        justify-content: center;
      }
      .st-key-wl [data-testid="stRadio"] label p {
        white-space: pre-line; text-align: center; font-size: 0.78rem;
        line-height: 1.2; margin: 0;
      }
      .st-key-wl [data-testid="stRadio"] label:has(input:checked) {
        background: rgba(128, 128, 128, 0.30);
      }
      .st-key-wl [data-testid="stRadio"] [role="radiogroup"] { gap: 1px; }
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
    ar = AR_NAMES.get(sym)
    NAMES[sym] = f"{ar} · {en}" if ar else en

# ---------------------------------------------------------------- الفريمات
TIMEFRAMES = {
    "دقيقة": ("1m", "7d", "%d/%m %H:%M"),
    "5 د": ("5m", "60d", "%d/%m %H:%M"),
    "15 د": ("15m", "60d", "%d/%m %H:%M"),
    "30 د": ("30m", "60d", "%d/%m %H:%M"),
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


# ---------------------------------------------------------------- الواجهة
with st.container(key="main"):
    left, right = st.columns([1, 6])

    # ---------- الشمال: قائمة كل الأسهم
    with left:
        list_height = int(st.session_state.get("h", 650)) + 110
        with st.container(key="wl", height=list_height):
            sel = st.radio(
                "الأسهم",
                SYMBOLS,
                key="sym",
                format_func=fmt,
                label_visibility="collapsed",
            )

    # ---------- اليمين: الشارت
    with right:
        with st.container(key="chart"):
            custom = st.text_input(
                "رمز سهم آخر (اختياري)", placeholder="مثال: ORHD", key="custom"
            )
            symbol = sel
            ticker = sel + ".CA"
            if custom.strip():
                ticker = custom.strip().upper()
                if not ticker.startswith("^") and not ticker.endswith(".CA"):
                    ticker += ".CA"
                symbol = ticker.replace(".CA", "")

            tf_name = st.radio(
                "الفريم الزمني",
                list(TIMEFRAMES.keys()),
                index=5,
                horizontal=True,
                key="tf",
            )
            interval, period, date_fmt = TIMEFRAMES[tf_name]

            settings = st.expander("⚙️ تحكم في الشارت (عرض الشموع، الارتفاع، الإزاحة)")
            with settings:
                n_view = st.slider(
                    "عدد الشموع الظاهرة (أقل = شموع أعرض)",
                    10, 400, 100, step=5, key="nview",
                )
                chart_h = st.slider("ارتفاع الشارت", 400, 1200, 650, step=50, key="h")
                if st.button("🔄 تحديث الأسعار"):
                    st.cache_data.clear()
                    st.rerun()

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

            total = len(data)
            max_shift = max(0, total - n_view)
            with settings:
                if max_shift > 0:
                    shift = st.slider(
                        "إزاحة للخلف (عدد الشموع)", 0, max_shift, 0, key="shift"
                    )
                else:
                    shift = 0

            end = total - shift
            start = max(0, end - n_view)
            df = data.iloc[start:end]

            last = df["Close"].iloc[-1]
            info = WL.get(symbol)
            title = NAMES.get(symbol, symbol)
            head = f"**{symbol}** — {title}"
            if info and info[1] is not None:
                color = "green" if info[1] > 0 else "red" if info[1] < 0 else "gray"
                day = f" · التغير اليومي: :{color}[{info[1]:+.2f}%]"
            else:
                day = ""
            st.markdown(
                f"{head}  \nآخر سعر: **{last:,.2f}**{day} · "
                f"آخر شمعة: {df.index[-1].strftime(date_fmt)}"
            )

            # ---------- الشارت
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
            fig.update_xaxes(
                type="category", nticks=5, tickangle=0, rangeslider_visible=False
            )
            fig.update_yaxes(side="right")
            fig.update_layout(
                height=chart_h,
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
                f"الرمز: {ticker} • المصدر: Yahoo Finance (متأخر حوالي 15 دقيقة، وغير رسمي) "
                "• التوقيت: القاهرة • التغير في القائمة = إغلاق اليوم مقابل إغلاق اليوم السابق"
            )
