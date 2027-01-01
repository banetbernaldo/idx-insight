from __future__ import annotations

from datetime import datetime
from typing import Any
from urllib.parse import quote_plus
from zoneinfo import ZoneInfo

import feedparser
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import streamlit as st
import yfinance as yf
from streamlit_autorefresh import st_autorefresh

TZ = ZoneInfo("Asia/Jakarta")
WATCHLIST = (
    "BBCA.JK", "BBRI.JK", "BMRI.JK", "BBNI.JK", "TLKM.JK", "ASII.JK",
    "ICBP.JK", "ANTM.JK", "GOTO.JK", "BRIS.JK", "UNVR.JK", "PTBA.JK",
)
NAMES = {
    "BBCA.JK": "Bank Central Asia",
    "BBRI.JK": "Bank Rakyat Indonesia",
    "BMRI.JK": "Bank Mandiri",
    "BBNI.JK": "Bank Negara Indonesia",
    "TLKM.JK": "Telkom Indonesia",
    "ASII.JK": "Astra International",
    "ICBP.JK": "Indofood CBP",
    "ANTM.JK": "Aneka Tambang",
    "GOTO.JK": "GoTo Gojek Tokopedia",
    "BRIS.JK": "Bank Syariah Indonesia",
    "UNVR.JK": "Unilever Indonesia",
    "PTBA.JK": "Bukit Asam",
}
PERIODS = {
    "1B": "1mo",
    "3B": "3mo",
    "6B": "6mo",
    "1T": "1y",
    "2T": "2y",
    "5T": "5y",
}

st.set_page_config(
    page_title="IDX Insight",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Keep styling restrained. Most of the interface uses native Streamlit elements.
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap');
    :root {
        --ink: #17231f;
        --muted: #74817a;
        --line: #e7ece8;
        --surface: #ffffff;
        --canvas: #f6f8f6;
        --green: #07845d;
        --red: #c6535c;
    }
    html, body, [class*="css"] { font-family: 'DM Sans', sans-serif; }
    .stApp { background: var(--canvas); color: var(--ink); }
    .block-container { max-width: 1540px; padding: 1.35rem 2.2rem 2.6rem; }
    [data-testid="stSidebar"] { background: #fff; border-right: 1px solid var(--line); }
    [data-testid="stSidebar"] .block-container { padding: 1.35rem 1rem; }
    [data-testid="stSidebar"] [data-testid="stRadio"] label { font-weight: 600; }
    h1, h2, h3 { color: var(--ink); letter-spacing: -0.035em; }
    h1 { font-size: 1.9rem !important; font-weight: 750 !important; }
    h2 { font-size: 1.25rem !important; font-weight: 700 !important; }
    h3 { font-size: 1rem !important; font-weight: 700 !important; }
    p, label, .stMarkdown { color: var(--ink); }
    [data-testid="stMetric"] { padding: .35rem 0 .15rem; }
    [data-testid="stMetricLabel"] { color: var(--muted) !important; font-size: .78rem !important; font-weight: 600; }
    [data-testid="stMetricValue"] { color: var(--ink); font-family: 'IBM Plex Mono', monospace; font-size: 1.55rem; font-weight: 600; letter-spacing: -.045em; }
    [data-testid="stMetricDelta"] { font-size: .78rem; font-weight: 600; }
    [data-testid="stDataFrame"] { border: 1px solid var(--line); border-radius: 10px; overflow: hidden; background: #fff; }
    .stButton button, .stDownloadButton button { border-radius: 8px; font-weight: 600; }
    .stTextInput input, .stSelectbox div[data-baseweb="select"] > div, .stNumberInput input { border-radius: 8px; }
    div[data-testid="stTabs"] button { font-weight: 600; }
    hr { border-color: var(--line) !important; }
    .idx-brand { font-family: 'DM Sans', sans-serif; font-size: 1.24rem; font-weight: 800; letter-spacing: -.07em; color: #17231f; }
    .idx-brand span { color: #07845d; }
    .idx-kicker { color: #7c8982; text-transform: uppercase; letter-spacing: .12em; font-size: .66rem; font-weight: 700; }
    .idx-note { color: #7c8982; font-size: .76rem; }
    .idx-divider { height: 1px; background: var(--line); margin: .6rem 0 1rem; }
    @media (max-width: 900px) {
      .block-container { padding: 1rem 1rem 2rem; }
      [data-testid="stMetricValue"] { font-size: 1.25rem; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def now() -> datetime:
    return datetime.now(TZ)


def symbol_of(value: str) -> str:
    symbol = (value or "").strip().upper().replace(" ", "")
    if not symbol:
        return "BBCA.JK"
    if symbol.startswith("^") or "." in symbol:
        return symbol
    return f"{symbol}.JK"


def fmt(value: Any, digits: int = 2) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"{float(value):,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def rupiah(value: Any, digits: int = 0) -> str:
    if value is None or pd.isna(value):
        return "—"
    return f"Rp {fmt(value, digits)}"


def ts_text(value: Any) -> str:
    timestamp = pd.Timestamp(value)
    timestamp = timestamp.tz_localize(TZ) if timestamp.tzinfo is None else timestamp.tz_convert(TZ)
    return timestamp.strftime("%d %b %Y, %H:%M WIB")


@st.cache_data(ttl=600, show_spinner=False)
def daily_data(symbol: str, period: str = "1y") -> pd.DataFrame:
    try:
        frame = yf.Ticker(symbol).history(
            period=period, interval="1d", auto_adjust=False, actions=False
        )
        if isinstance(frame.columns, pd.MultiIndex):
            frame.columns = [column[0] for column in frame.columns]
        if frame.empty or "Close" not in frame:
            return pd.DataFrame()
        return frame.dropna(subset=["Close"])
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=90, show_spinner=False)
def intraday_data(symbol: str) -> pd.DataFrame:
    try:
        frame = yf.Ticker(symbol).history(
            period="1d", interval="1m", auto_adjust=False,
            actions=False, prepost=False,
        )
        if isinstance(frame.columns, pd.MultiIndex):
            frame.columns = [column[0] for column in frame.columns]
        if frame.empty or "Close" not in frame:
            return pd.DataFrame()
        return frame.dropna(subset=["Close"])
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=3600, show_spinner=False)
def company_info(symbol: str) -> dict:
    try:
        result = yf.Ticker(symbol).get_info()
        return result if isinstance(result, dict) else {}
    except Exception:
        return {}


@st.cache_data(ttl=900, show_spinner=False)
def news_items(query: str, limit: int = 15) -> list[dict]:
    url = (
        "https://news.google.com/rss/search?q="
        + quote_plus(query)
        + "&hl=id&gl=ID&ceid=ID:id"
    )
    try:
        feed = feedparser.parse(url)
        items = []
        for entry in feed.entries[:limit]:
            source = entry.get("source", {})
            items.append(
                {
                    "title": entry.get("title", "Tanpa judul"),
                    "link": entry.get("link", ""),
                    "published": entry.get("published", "Waktu tidak tersedia"),
                    "source": source.get("title", "Google News") if isinstance(source, dict) else "Google News",
                }
            )
        return items
    except Exception:
        return []


def indicators(frame: pd.DataFrame) -> pd.DataFrame:
    data = frame.copy()
    data["SMA20"] = data["Close"].rolling(20).mean()
    data["SMA50"] = data["Close"].rolling(50).mean()

    delta = data["Close"].diff()
    gains = delta.clip(lower=0).ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    losses = (-delta.clip(upper=0)).ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
    relative_strength = gains / losses.replace(0, np.nan)
    data["RSI14"] = 100 - 100 / (1 + relative_strength)
    data.loc[(losses == 0) & (gains > 0), "RSI14"] = 100
    data.loc[(losses == 0) & (gains == 0), "RSI14"] = 50

    ema12 = data["Close"].ewm(span=12, adjust=False).mean()
    ema26 = data["Close"].ewm(span=26, adjust=False).mean()
    data["MACD"] = ema12 - ema26
    data["SIGNAL"] = data["MACD"].ewm(span=9, adjust=False).mean()
    return data


def price_summary(daily: pd.DataFrame, intraday: pd.DataFrame) -> dict | None:
    if not intraday.empty:
        frame = intraday.sort_index()
        latest = frame.iloc[-1]
        observed_at = pd.Timestamp(frame.index[-1])
        observed_at = (
            observed_at.tz_localize(TZ)
            if observed_at.tzinfo is None
            else observed_at.tz_convert(TZ)
        )

        previous_close = np.nan
        if not daily.empty:
            history = daily.sort_index()
            last_daily_at = pd.Timestamp(history.index[-1])
            last_daily_at = (
                last_daily_at.tz_localize(TZ)
                if last_daily_at.tzinfo is None
                else last_daily_at.tz_convert(TZ)
            )
            previous_close = float(
                history.iloc[-2]["Close"]
                if last_daily_at.date() == observed_at.date() and len(history) > 1
                else history.iloc[-1]["Close"]
            )

        price = float(latest["Close"])
        change = price - previous_close if pd.notna(previous_close) else np.nan
        change_pct = (
            (price / previous_close - 1) * 100
            if pd.notna(previous_close) and previous_close
            else np.nan
        )
        return {
            "price": price,
            "previous": previous_close,
            "change": change,
            "pct": change_pct,
            "time": observed_at,
            "high": float(frame["High"].max()),
            "low": float(frame["Low"].min()),
            "volume": float(frame["Volume"].fillna(0).sum()),
            "source": "Yahoo Finance · intraday 1 menit (dapat tertunda)",
        }

    if not daily.empty:
        frame = daily.dropna(subset=["Close"]).sort_index()
        latest = frame.iloc[-1]
        previous_close = float(
            frame.iloc[-2]["Close"] if len(frame) > 1 else latest["Close"]
        )
        price = float(latest["Close"])
        change = price - previous_close
        return {
            "price": price,
            "previous": previous_close,
            "change": change,
            "pct": (change / previous_close * 100) if previous_close else np.nan,
            "time": frame.index[-1],
            "high": float(latest.get("High", np.nan)),
            "low": float(latest.get("Low", np.nan)),
            "volume": float(latest.get("Volume", np.nan)),
            "source": "Yahoo Finance · penutupan harian (fallback)",
        }
    return None


@st.cache_data(ttl=180, show_spinner=False)
def market_snapshot(symbols: tuple[str, ...]) -> pd.DataFrame:
    rows = []
    for symbol in symbols:
        summary = price_summary(daily_data(symbol, "5d"), intraday_data(symbol))
        if summary:
            rows.append(
                {
                    "Kode": symbol.replace(".JK", ""),
                    "Emiten": NAMES.get(symbol, symbol),
                    "Harga": summary["price"],
                    "Perubahan": summary["change"],
                    "Perubahan (%)": summary["pct"],
                    "Waktu": ts_text(summary["time"]),
                }
            )
    return pd.DataFrame(rows)


def price_chart(frame: pd.DataFrame, height: int = 430) -> go.Figure:
    data = indicators(frame).tail(180)
    figure = make_subplots(
        rows=2,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.035,
        row_heights=[0.78, 0.22],
    )
    figure.add_trace(
        go.Candlestick(
            x=data.index,
            open=data["Open"],
            high=data["High"],
            low=data["Low"],
            close=data["Close"],
            name="Harga",
            increasing_line_color="#0b9670",
            decreasing_line_color="#d45b65",
            increasing_fillcolor="#0b9670",
            decreasing_fillcolor="#d45b65",
        ),
        row=1,
        col=1,
    )
    figure.add_trace(
        go.Scatter(
            x=data.index, y=data["SMA20"], name="SMA 20",
            line=dict(color="#d39a3d", width=1.35),
        ),
        row=1,
        col=1,
    )
    figure.add_trace(
        go.Scatter(
            x=data.index, y=data["SMA50"], name="SMA 50",
            line=dict(color="#6d88bd", width=1.35),
        ),
        row=1,
        col=1,
    )
    volume_colors = np.where(data["Close"] >= data["Open"], "#9dcbb9", "#e5a5aa")
    figure.add_trace(
        go.Bar(
            x=data.index,
            y=data.get("Volume", pd.Series(index=data.index, dtype=float)),
            marker_color=volume_colors,
            name="Volume",
            showlegend=False,
            opacity=0.85,
        ),
        row=2,
        col=1,
    )
    figure.update_layout(
        height=height,
        margin=dict(l=8, r=8, t=18, b=8),
        template="plotly_white",
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        hovermode="x unified",
        xaxis_rangeslider_visible=False,
        legend=dict(orientation="h", y=1.04, x=0, font=dict(size=10)),
        font=dict(family="DM Sans, sans-serif", color="#65736b", size=11),
        bargap=0.15,
    )
    figure.update_xaxes(showgrid=False, zeroline=False, linecolor="#edf1ed")
    figure.update_yaxes(
        showgrid=True, gridcolor="#f0f3f0", zeroline=False,
        side="right", row=1, col=1,
    )
    figure.update_yaxes(
        showgrid=False, zeroline=False, showticklabels=False,
        row=2, col=1,
    )
    return figure


def indicator_chart(frame: pd.DataFrame, height: int = 180) -> go.Figure:
    data = indicators(frame).tail(100)
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=data.index, y=data["RSI14"], name="RSI 14",
            line=dict(color="#4779a8", width=1.8),
        )
    )
    figure.add_hline(y=70, line_dash="dot", line_color="#d45b65", opacity=0.65)
    figure.add_hline(y=30, line_dash="dot", line_color="#0b9670", opacity=0.65)
    figure.update_layout(
        height=height,
        margin=dict(l=4, r=8, t=8, b=4),
        template="plotly_white",
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        showlegend=False,
        yaxis=dict(range=[0, 100], side="right", gridcolor="#f0f3f0"),
        xaxis=dict(showgrid=False),
        font=dict(family="DM Sans, sans-serif", color="#65736b", size=10),
    )
    return figure


def section_title(title: str, caption: str | None = None) -> None:
    st.subheader(title)
    if caption:
        st.caption(caption)


def render_news(items: list[dict]) -> None:
    if not items:
        st.info("Belum ada berita untuk kata kunci ini.")
        return
    for item in items:
        with st.container(border=True):
            st.write(f"**{item['title']}**")
            st.caption(f"{item['source']} · {item['published']}")
            if item["link"]:
                st.link_button("Baca artikel", item["link"])


# Sidebar / navigation
with st.sidebar:
    st.markdown(
        '<div class="idx-brand">IDX <span>INSIGHT</span></div>',
        unsafe_allow_html=True,
    )
    st.caption("Market research workspace")
    st.divider()
    st.markdown('<div class="idx-kicker">Workspace</div>', unsafe_allow_html=True)
    page = st.radio(
        "Navigasi",
        [
            "Ringkasan pasar",
            "Analisis saham",
            "Watchlist",
            "Berita pasar",
            "Kalkulator portofolio",
        ],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown('<div class="idx-kicker">Pengaturan</div>', unsafe_allow_html=True)
    period_label = st.selectbox("Periode grafik", list(PERIODS.keys()), index=3)
    selected_period = PERIODS[period_label]
    auto_refresh = st.toggle("Perbarui otomatis · 60 dtk", value=True)
    if st.button("Segarkan data", use_container_width=True):
        st.cache_data.clear()
        st.rerun()
    st.divider()
    st.caption("Sumber harga")
    st.write("Yahoo Finance")
    st.caption("Bukan feed resmi Bursa Efek Indonesia.")

if auto_refresh:
    st_autorefresh(interval=60_000, key="idx_insight_refresh")

# Compact global header
head_left, head_right = st.columns([3, 1])
with head_left:
    st.markdown(
        '<span class="idx-kicker">INDONESIA EQUITY MARKET</span>',
        unsafe_allow_html=True,
    )
with head_right:
    st.markdown(
        f'<div style="text-align:right;color:#74817a;font-size:.76rem;">{now().strftime("%d %B %Y · %H:%M WIB")}</div>',
        unsafe_allow_html=True,
    )

# ── Market overview ────────────────────────────────────────────────────────
if page == "Ringkasan pasar":
    st.title("Ringkasan pasar")
    st.caption("Gambaran IHSG dan saham pilihan dalam satu layar.")

    with st.spinner("Mengambil data indeks..."):
        index_daily = daily_data("^JKSE", selected_period)
        index_intraday = intraday_data("^JKSE")
        index_quote = price_summary(index_daily, index_intraday)

    if index_quote:
        change_delta = (
            f"{fmt(index_quote['change'])}  ({fmt(index_quote['pct'])}%)"
            if pd.notna(index_quote["pct"])
            else None
        )
        with st.container(border=True):
            left, right = st.columns([1.45, 2.2], gap="large")
            with left:
                st.caption("JAKARTA COMPOSITE INDEX · IHSG")
                st.metric(
                    "Harga terakhir",
                    fmt(index_quote["price"], 2),
                    delta=change_delta,
                    delta_color="normal",
                )
                st.caption(f"Update: {ts_text(index_quote['time'])}")
                st.caption(index_quote["source"])
            with right:
                m1, m2, m3 = st.columns(3)
                m1.metric("Tertinggi", fmt(index_quote["high"], 2))
                m2.metric("Terendah", fmt(index_quote["low"], 2))
                m3.metric("Volume", fmt(index_quote["volume"], 0))

        snapshot = market_snapshot(tuple(WATCHLIST))
        chart_col, mover_col = st.columns([2.1, 1], gap="large")

        with chart_col:
            with st.container(border=True):
                section_title("Pergerakan IHSG", f"Grafik harian · SMA 20 / SMA 50 · Volume · {period_label}")
                if not index_daily.empty:
                    st.plotly_chart(
                        price_chart(index_daily, 430),
                        use_container_width=True,
                        config={"displayModeBar": False, "scrollZoom": False},
                    )
                else:
                    st.info("Grafik historis belum tersedia.")

        with mover_col:
            with st.container(border=True):
                section_title("Market movers", "Perubahan harian saham dalam watchlist.")
                if not snapshot.empty:
                    movers = snapshot.dropna(subset=["Perubahan (%)"]).sort_values(
                        "Perubahan (%)", ascending=False
                    )
                    st.markdown("**Top gainers**")
                    if movers.empty:
                        st.caption("Data perubahan belum tersedia.")
                    else:
                        for _, row in movers.head(4).iterrows():
                            a, b = st.columns([1.25, 1])
                            a.markdown(f"**{row['Kode']}**")
                            b.markdown(
                                f"<div style='text-align:right;color:#07845d;font-weight:700'>{fmt(row['Perubahan (%)'])}%</div>",
                                unsafe_allow_html=True,
                            )
                    st.divider()
                    st.markdown("**Top losers**")
                    for _, row in movers.tail(4).sort_values("Perubahan (%)").iterrows():
                        a, b = st.columns([1.25, 1])
                        a.markdown(f"**{row['Kode']}**")
                        b.markdown(
                            f"<div style='text-align:right;color:#c6535c;font-weight:700'>{fmt(row['Perubahan (%)'])}%</div>",
                            unsafe_allow_html=True,
                        )
                else:
                    st.info("Snapshot saham belum tersedia.")

        section_title("Saham pilihan", "Daftar emiten yang dipantau. Pilih kolom untuk mengurutkan data.")
        if not snapshot.empty:
            display = snapshot.drop(columns=["Waktu"]).sort_values(
                "Perubahan (%)", ascending=False, na_position="last"
            )
            st.dataframe(
                display,
                use_container_width=True,
                hide_index=True,
                height=430,
                column_config={
                    "Kode": st.column_config.TextColumn(width="small"),
                    "Emiten": st.column_config.TextColumn(width="large"),
                    "Harga": st.column_config.NumberColumn("Harga (Rp)", format="Rp %.0f"),
                    "Perubahan": st.column_config.NumberColumn("Perubahan (Rp)", format="%+.0f"),
                    "Perubahan (%)": st.column_config.NumberColumn(format="%+.2f%%"),
                },
            )
        else:
            st.info("Data saham pilihan belum tersedia.")
    else:
        st.error("Data IHSG belum tersedia dari penyedia saat ini. Coba segarkan data.")

# ── Stock analysis ─────────────────────────────────────────────────────────
elif page == "Analisis saham":
    st.title("Analisis saham")
    st.caption("Harga, tren, momentum, fundamental, dan berita untuk satu emiten.")

    select_col, custom_col = st.columns([1, 1.6], gap="medium")
    with select_col:
        selected_symbol = st.selectbox(
            "Pilih emiten",
            [symbol.replace(".JK", "") for symbol in WATCHLIST] + ["Kode lainnya"],
        )
    with custom_col:
        if selected_symbol == "Kode lainnya":
            custom_symbol = st.text_input("Kode saham BEI", "BBCA")
        else:
            custom_symbol = selected_symbol

    symbol = symbol_of(custom_symbol)
    with st.spinner(f"Mengambil data {symbol.replace('.JK', '')}..."):
        history = daily_data(symbol, selected_period)
        intraday = intraday_data(symbol)
        quote = price_summary(history, intraday)
        info = company_info(symbol)

    if history.empty or quote is None:
        st.error("Data saham tidak ditemukan. Periksa kode saham yang dimasukkan.")
    else:
        company_name = info.get("longName", NAMES.get(symbol, symbol))
        sector = info.get("sector", "Sektor tidak tersedia")
        delta_text = (
            f"{fmt(quote['change'])}  ({fmt(quote['pct'])}%)"
            if pd.notna(quote["pct"])
            else None
        )
        with st.container(border=True):
            st.caption(f"{symbol.replace('.JK', '')} · {sector}")
            st.subheader(company_name)
            p1, p2, p3 = st.columns([1.3, 1, 1])
            p1.metric("Harga terakhir", rupiah(quote["price"]), delta=delta_text)
            p2.metric("Volume", fmt(quote["volume"], 0))
            p3.metric("Rentang hari ini", f"{fmt(quote['low'], 0)} – {fmt(quote['high'], 0)}")
            st.caption(f"Observasi {ts_text(quote['time'])} · {quote['source']}")

        with st.container(border=True):
            section_title("Grafik harga", f"Candlestick, SMA 20 / 50, dan volume · {period_label}")
            st.plotly_chart(
                price_chart(history, 450),
                use_container_width=True,
                config={"displayModeBar": False, "scrollZoom": False},
            )

        technical_tab, fundamental_tab, news_tab = st.tabs(
            ["Teknikal", "Fundamental", "Berita emiten"]
        )

        with technical_tab:
            latest = indicators(history).iloc[-1]
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("RSI 14", fmt(latest["RSI14"]))
            c2.metric("MACD", fmt(latest["MACD"]))
            c3.metric("SMA 20", rupiah(latest["SMA20"]))
            c4.metric("SMA 50", rupiah(latest["SMA50"]))
            st.markdown("**Relative Strength Index**")
            st.plotly_chart(
                indicator_chart(history),
                use_container_width=True,
                config={"displayModeBar": False},
            )
            if pd.notna(latest["RSI14"]):
                if latest["RSI14"] >= 70:
                    st.warning("RSI berada di atas 70. Momentum masuk area jenuh beli; ini bukan sinyal jual otomatis.")
                elif latest["RSI14"] <= 30:
                    st.info("RSI berada di bawah 30. Momentum masuk area jenuh jual; ini bukan sinyal beli otomatis.")
                else:
                    st.caption("RSI berada di area netral. Baca bersama tren harga dan volume.")
            st.caption("Semua indikator dihitung dari harga historis harian.")

        with fundamental_tab:
            fundamentals = [
                ("Kapitalisasi pasar", info.get("marketCap"), "money"),
                ("PER", info.get("trailingPE"), "number"),
                ("PBV", info.get("priceToBook"), "number"),
                ("ROE", info.get("returnOnEquity"), "percent"),
                ("DER", info.get("debtToEquity"), "number"),
                ("EPS", info.get("trailingEps"), "money"),
                ("Dividend yield", info.get("dividendYield"), "percent"),
            ]
            rows = []
            for label, value, kind in fundamentals:
                if value is None:
                    formatted = "—"
                elif kind == "money":
                    formatted = rupiah(value)
                elif kind == "percent":
                    formatted = f"{fmt(float(value) * 100)}%"
                else:
                    formatted = fmt(value)
                rows.append({"Metrik": label, "Nilai": formatted})
            st.dataframe(pd.DataFrame(rows), hide_index=True, use_container_width=True)
            st.caption(
                "Rasio dapat kosong, tertunda, atau berbeda definisi. Verifikasi dengan laporan keuangan dan keterbukaan informasi emiten."
            )

        with news_tab:
            render_news(news_items(f"{symbol.replace('.JK', '')} saham Indonesia", 10))

# ── Watchlist ───────────────────────────────────────────────────────────────
elif page == "Watchlist":
    st.title("Watchlist")
    st.caption("Pantau daftar saham yang ingin kamu ikuti.")

    default_codes = "BBCA, BBRI, BMRI, TLKM, ANTM"
    codes = st.text_input(
        "Kode saham, pisahkan dengan koma",
        value=st.session_state.get("watchlist_codes", default_codes),
        key="watchlist_input",
        help="Contoh: BBCA, BBRI, TLKM, ANTM",
    )
    st.session_state["watchlist_codes"] = codes
    symbols = tuple(dict.fromkeys(
        symbol_of(item) for item in codes.split(",") if item.strip()
    ))[:30]

    with st.spinner("Memuat watchlist..."):
        snapshot = market_snapshot(symbols)

    if not snapshot.empty:
        st.dataframe(
            snapshot,
            use_container_width=True,
            hide_index=True,
            height=min(680, 90 + len(snapshot) * 38),
            column_config={
                "Kode": st.column_config.TextColumn(width="small"),
                "Emiten": st.column_config.TextColumn(width="large"),
                "Harga": st.column_config.NumberColumn("Harga (Rp)", format="Rp %.0f"),
                "Perubahan": st.column_config.NumberColumn("Perubahan (Rp)", format="%+.0f"),
                "Perubahan (%)": st.column_config.NumberColumn(format="%+.2f%%"),
            },
        )
        st.download_button(
            "Unduh watchlist CSV",
            snapshot.to_csv(index=False).encode("utf-8"),
            file_name="idx-insight-watchlist.csv",
            mime="text/csv",
        )
    else:
        st.info("Tidak ada data untuk kode saham tersebut.")

# ── News ───────────────────────────────────────────────────────────────────
elif page == "Berita pasar":
    st.title("Berita pasar")
    st.caption("Cari headline pasar, emiten, dan kebijakan ekonomi.")

    query_col, _ = st.columns([2, 1])
    with query_col:
        query = st.text_input("Topik pencarian", "IHSG saham Indonesia BEI emiten")
    render_news(news_items(query, 25))

# ── Portfolio calculator ───────────────────────────────────────────────────
elif page == "Kalkulator portofolio":
    st.title("Kalkulator portofolio")
    st.caption("Hitung nilai posisi dan estimasi untung atau rugi berdasarkan harga terakhir.")

    with st.container(border=True):
        with st.form("portfolio_calculator"):
            c1, c2, c3 = st.columns(3)
            with c1:
                ticker = st.text_input("Kode saham", "BBCA")
            with c2:
                average_price = st.number_input(
                    "Harga beli rata-rata (Rp)", min_value=0.0,
                    value=9000.0, step=10.0,
                )
            with c3:
                lots = st.number_input(
                    "Jumlah lot", min_value=0, value=10, step=1,
                )
            submitted = st.form_submit_button("Hitung posisi", type="primary")

    if submitted:
        if average_price <= 0 or lots <= 0:
            st.warning("Masukkan harga beli dan jumlah lot yang lebih besar dari nol.")
        else:
            symbol = symbol_of(ticker)
            with st.spinner("Mengambil harga terakhir..."):
                quote = price_summary(daily_data(symbol, "5d"), intraday_data(symbol))
            if quote is None:
                st.error("Harga tidak tersedia untuk kode saham tersebut.")
            else:
                shares = int(lots) * 100
                capital = average_price * shares
                market_value = quote["price"] * shares
                profit_loss = market_value - capital
                percentage = profit_loss / capital * 100 if capital else 0
                st.divider()
                st.subheader(f"Hasil perhitungan · {symbol.replace('.JK', '')}")
                a, b, c = st.columns(3)
                a.metric("Nilai pasar", rupiah(market_value))
                b.metric("Modal awal", rupiah(capital))
                c.metric(
                    "Estimasi P/L",
                    rupiah(profit_loss),
                    delta=f"{fmt(percentage)}%",
                    delta_color="normal",
                )
                st.caption(
                    f"Harga referensi {rupiah(quote['price'])} · {quote['source']}. "
                    "Belum termasuk biaya broker, pajak, dan aksi korporasi."
                )

st.divider()
st.caption(
    "IDX Insight adalah alat bantu riset, bukan rekomendasi beli atau jual. "
    "Data harga berasal dari Yahoo Finance/yfinance, bukan feed resmi BEI. "
    "Harga intraday dapat tertunda atau tidak tersedia. Verifikasi informasi material "
    "melalui Bursa Efek Indonesia dan laporan resmi emiten."
)
