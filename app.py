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

# اتجاه الصفحة من اليمين للشمال، مع إبقاء الشارت من الشمال لليمين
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
STOCKS = {
    "مؤشر EGX30": "^CASE30",
    "البنك التجاري الدولي (COMI)": "COMI.CA",
    "هيرميس القابضة (HRHO)": "HRHO.CA",
    "طلعت مصطفى (TMGH)": "TMGH.CA",
    "الشرقية - إيسترن (EAST)": "EAST.CA",
    "السويدي إليكتريك (SWDY)": "SWDY.CA",
    "النساجون الشرقيون (ORWE)": "ORWE.CA",
    "المصرية للاتصالات (ETEL)": "ETEL.CA",
    "أبو قير للأسمدة (ABUK)": "ABUK.CA",
    "موبكو (MFPC)": "MFPC.CA",
    "سيدي كرير للبتروكيماويات (SKPC)": "SKPC.CA",
    "بالم هيلز (PHDC)": "PHDC.CA",
    "حديد عز (ESRS)": "ESRS.CA",
    "فوري (FWRY)": "FWRY.CA",
    "كليوباترا للمستشفيات (CLHO)": "CLHO.CA",
    "أوراسكوم كونستراكشون (ORAS)": "ORAS.CA",
    "جهينة (JUFO)": "JUFO.CA",
    "القابضة المصرية الكويتية (EKHO)": "EKHO.CA",
    "القلعة (CCAP)": "CCAP.CA",
    "إي فاينانس (EFIH)": "EFIH.CA",
    "مصر الجديدة للإسكان (HELI)": "HELI.CA",
    "مدينة نصر للإسكان (MNHD)": "MNHD.CA",
}

# ---------------------------------------------------------------- الفريمات
# الاسم: (interval في yfinance, أقصى فترة متاحة, شكل التاريخ على المحور)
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
    name = st.selectbox("السهم", list(STOCKS.keys()))
with c2:
    custom = st.text_input("أو اكتب رمز سهم آخر", placeholder="مثال: ORHD")

ticker = STOCKS[name]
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
        "جرّب فريم تاني، أو تأكد من الرمز. بيانات الفريمات القصيرة "
        "بتكون ناقصة لبعض الأسهم قليلة التداول على Yahoo."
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

# محور نصي (category) عشان نتخلص من فراغات الإجازات وساعات إغلاق السوق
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
