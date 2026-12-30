from __future__ import annotations

from datetime import datetime
from zoneinfo import ZoneInfo
from urllib.parse import quote_plus

import feedparser
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import yfinance as yf
from streamlit_autorefresh import st_autorefresh

TZ = ZoneInfo("Asia/Jakarta")
WATCHLIST = ["BBCA.JK", "BBRI.JK", "BMRI.JK", "BBNI.JK", "TLKM.JK", "ASII.JK", "ICBP.JK", "ANTM.JK", "GOTO.JK", "BRIS.JK", "UNVR.JK", "PTBA.JK"]
NAMES = {"BBCA.JK":"Bank Central Asia","BBRI.JK":"Bank Rakyat Indonesia","BMRI.JK":"Bank Mandiri","BBNI.JK":"Bank Negara Indonesia","TLKM.JK":"Telkom Indonesia","ASII.JK":"Astra International","ICBP.JK":"Indofood CBP","ANTM.JK":"Aneka Tambang","GOTO.JK":"GoTo Gojek Tokopedia","BRIS.JK":"Bank Syariah Indonesia","UNVR.JK":"Unilever Indonesia","PTBA.JK":"Bukit Asam"}

st.set_page_config(page_title="IDX Insight", page_icon="📈", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@500;600;700;800&display=swap');
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.block-container{max-width:1450px;padding-top:1.2rem}
h1,h2,h3{font-family:Manrope,sans-serif;letter-spacing:-.035em}
[data-testid="stMetric"]{border:1px solid rgba(120,140,160,.18);border-radius:14px;padding:12px;background:rgba(120,140,160,.035)}
.brand{font-family:Manrope,sans-serif;font-size:1.35rem;font-weight:800;letter-spacing:-.05em}
.note{font-size:.78rem;color:#8792a3}
</style>
""", unsafe_allow_html=True)

def now():
    return datetime.now(TZ)

def symbol_of(value: str) -> str:
    s = (value or "").strip().upper().replace(" ", "")
    if not s:
        return "BBCA.JK"
    if s.startswith("^") or "." in s:
        return s
    return s + ".JK"

@st.cache_data(ttl=600, show_spinner=False)
def daily_data(symbol: str, period: str = "1y") -> pd.DataFrame:
    try:
        df = yf.Ticker(symbol).history(period=period, interval="1d", auto_adjust=False, actions=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [c[0] for c in df.columns]
        return df.dropna(subset=["Close"]) if not df.empty else pd.DataFrame()
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=60, show_spinner=False)
def intraday_data(symbol: str) -> pd.DataFrame:
    try:
        df = yf.Ticker(symbol).history(period="1d", interval="1m", auto_adjust=False, actions=False, prepost=False)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = [c[0] for c in df.columns]
        return df.dropna(subset=["Close"]) if not df.empty else pd.DataFrame()
    except Exception:
        return pd.DataFrame()

@st.cache_data(ttl=3600, show_spinner=False)
def company_info(symbol: str) -> dict:
    try:
        data = yf.Ticker(symbol).get_info()
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}

@st.cache_data(ttl=900, show_spinner=False)
def news_items(query: str, limit: int = 15) -> list[dict]:
    url = "https://news.google.com/rss/search?q=" + quote_plus(query) + "&hl=id&gl=ID&ceid=ID:id"
    try:
        feed = feedparser.parse(url)
        return [{"title":e.get("title","Tanpa judul"),"link":e.get("link",""),"published":e.get("published","Waktu tidak tersedia"),"source":e.get("source",{}).get("title","Google News")} for e in feed.entries[:limit]]
    except Exception:
        return []

def indicators(df: pd.DataFrame) -> pd.DataFrame:
    x = df.copy()
    x["SMA20"] = x["Close"].rolling(20).mean()
    x["SMA50"] = x["Close"].rolling(50).mean()
    d = x["Close"].diff()
    gain = d.clip(lower=0).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    loss = (-d.clip(upper=0)).ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    rs = gain / loss.replace(0, np.nan)
    x["RSI14"] = 100 - 100/(1+rs)
    x.loc[(loss == 0) & (gain > 0), "RSI14"] = 100
    x.loc[(loss == 0) & (gain == 0), "RSI14"] = 50
    e12 = x["Close"].ewm(span=12, adjust=False).mean()
    e26 = x["Close"].ewm(span=26, adjust=False).mean()
    x["MACD"] = e12 - e26
    x["SIGNAL"] = x["MACD"].ewm(span=9, adjust=False).mean()
    return x

def fmt(value, digits=2):
    if value is None or pd.isna(value):
        return "—"
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")

def ts_text(value):
    t = pd.Timestamp(value)
    if t.tzinfo is None:
        t = t.tz_localize(TZ)
    else:
        t = t.tz_convert(TZ)
    return t.strftime("%d %b %Y · %H:%M WIB")

def price_summary(daily: pd.DataFrame, intra: pd.DataFrame):
    if not intra.empty:
        x = intra.sort_index()
        last = x.iloc[-1]
        t = pd.Timestamp(x.index[-1])
        if t.tzinfo is None:
            t = t.tz_localize(TZ)
        else:
            t = t.tz_convert(TZ)
        prev = np.nan
        if not daily.empty:
            dd = daily.copy().sort_index()
            lastd = pd.Timestamp(dd.index[-1])
            if lastd.tzinfo is None:
                lastd = lastd.tz_localize(TZ)
            else:
                lastd = lastd.tz_convert(TZ)
            prev = float(dd.iloc[-2]["Close"] if lastd.date() == t.date() and len(dd)>1 else dd.iloc[-1]["Close"])
        close = float(last["Close"])
        return {"price":close,"prev":prev,"change":close-prev if pd.notna(prev) else np.nan,"pct":(close/prev-1)*100 if pd.notna(prev) and prev else np.nan,"time":t,"high":float(x["High"].max()),"low":float(x["Low"].min()),"volume":float(x["Volume"].fillna(0).sum()),"source":"Yahoo Finance · candle intraday 1 menit (dapat tertunda)"}
    if not daily.empty:
        x = daily.dropna(subset=["Close"]).sort_index()
        last = x.iloc[-1]
        prev = float(x.iloc[-2]["Close"] if len(x)>1 else last["Close"])
        return {"price":float(last["Close"]),"prev":prev,"change":float(last["Close"])-prev,"pct":(float(last["Close"])/prev-1)*100 if prev else np.nan,"time":x.index[-1],"high":float(last.get("High",np.nan)),"low":float(last.get("Low",np.nan)),"volume":float(last.get("Volume",np.nan)),"source":"Yahoo Finance · penutupan harian (fallback)"}
    return None

def chart(df, symbol):
    x = indicators(df).tail(180)
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=x.index,open=x["Open"],high=x["High"],low=x["Low"],close=x["Close"],name="Harga"))
    fig.add_trace(go.Scatter(x=x.index,y=x["SMA20"],name="SMA 20",line=dict(width=1.5)))
    fig.add_trace(go.Scatter(x=x.index,y=x["SMA50"],name="SMA 50",line=dict(width=1.5)))
    fig.update_layout(height=480,margin=dict(l=8,r=8,t=24,b=8),xaxis_rangeslider_visible=False,hovermode="x unified",legend=dict(orientation="h",y=1.05),template="plotly_dark")
    return fig

st.sidebar.markdown('<div class="brand">IDX <span style="color:#18A878">INSIGHT</span></div>', unsafe_allow_html=True)
st.sidebar.caption("Indonesia Market Intelligence")
menu = st.sidebar.radio("MENU",["Ringkasan Pasar","Analisis Saham","Berita","Watchlist","Kalkulator Portofolio"])
period_label = st.sidebar.selectbox("Rentang grafik",["1 bulan","3 bulan","6 bulan","1 tahun","2 tahun","5 tahun"],index=3)
period = {"1 bulan":"1mo","3 bulan":"3mo","6 bulan":"6mo","1 tahun":"1y","2 tahun":"2y","5 tahun":"5y"}[period_label]
refresh = st.sidebar.checkbox("Refresh otomatis setiap 60 detik",True)
if st.sidebar.button("Muat ulang sekarang",use_container_width=True):
    st.cache_data.clear()
    st.rerun()
if refresh:
    st_autorefresh(interval=60_000,key="idx_auto_refresh")
st.sidebar.caption("Jam aplikasi mengikuti WIB.")

head1,head2 = st.columns([3,1])
with head1:
    st.markdown('<div class="brand">IDX <span style="color:#18A878">INSIGHT</span></div>',unsafe_allow_html=True)
    st.caption("Riset saham Indonesia · Harga indikatif · Sumber dan waktu observasi ditampilkan")
with head2:
    st.markdown(f"<div style='text-align:right;padding-top:12px'><span class='note'>WAKTU APLIKASI</span><br><b>{now().strftime('%d %b %Y · %H:%M:%S WIB')}</b></div>",unsafe_allow_html=True)

if menu == "Ringkasan Pasar":
    st.subheader("Ringkasan pasar")
    with st.spinner("Mengambil data IHSG..."):
        daily = daily_data("^JKSE",period)
        intra = intraday_data("^JKSE")
    q = price_summary(daily,intra)
    if q:
        a,b,c,d = st.columns(4)
        a.metric("IHSG · indikatif",fmt(q["price"]),f"{fmt(q['change'])} poin ({fmt(q['pct'])}%)")
        b.metric("Tertinggi intraday",fmt(q["high"]))
        c.metric("Terendah intraday",fmt(q["low"]))
        d.metric("Volume",fmt(q["volume"],0))
        st.caption(f"{q['source']} · Observasi data: {ts_text(q['time'])} · bukan feed resmi BEI.")
        if not daily.empty:
            st.plotly_chart(chart(daily,"^JKSE"),use_container_width=True)
        tech = indicators(daily).iloc[-1] if not daily.empty else None
        if tech is not None:
            m1,m2,m3 = st.columns(3)
            m1.metric("RSI 14",fmt(tech.get("RSI14")))
            m2.metric("SMA 20",fmt(tech.get("SMA20")))
            m3.metric("SMA 50",fmt(tech.get("SMA50")))
    else:
        st.error("Data IHSG tidak tersedia dari penyedia saat ini. Coba muat ulang.")
    st.subheader("Saham pilihan")
    rows=[]
    for sym in WATCHLIST:
        h = daily_data(sym,"5d")
        i = intraday_data(sym)
        s = price_summary(h,i)
        if s:
            rows.append({"Kode":sym.replace(".JK",""),"Nama":NAMES.get(sym,sym),"Harga":s["price"],"Perubahan":s["change"],"Perubahan %":s["pct"],"Observasi":ts_text(s["time"])})
    if rows:
        st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True,column_config={"Harga":st.column_config.NumberColumn(format="Rp %.0f"),"Perubahan":st.column_config.NumberColumn(format="%+.0f"),"Perubahan %":st.column_config.NumberColumn(format="%+.2f%%")})
    else:
        st.info("Data saham pilihan belum tersedia.")

elif menu == "Analisis Saham":
    st.subheader("Analisis saham")
    choice = st.selectbox("Pilih saham", [x.replace(".JK","") for x in WATCHLIST]+["Kode lainnya"])
    if choice == "Kode lainnya":
        choice = st.text_input("Masukkan kode saham", "BBCA")
    sym = symbol_of(choice)
    if sym:
        h = daily_data(sym,period)
        i = intraday_data(sym)
        info = company_info(sym)
        q = price_summary(h,i)
        if h.empty or q is None:
            st.error("Data tidak tersedia. Pastikan kode saham benar dan akhiri kode BEI dengan .JK jika perlu.")
        else:
            st.markdown(f"### {info.get('longName',NAMES.get(sym,sym))} ({sym.replace('.JK','')})")
            st.caption(f"{q['source']} · Observasi {ts_text(q['time'])}")
            a,b,c,d=st.columns(4)
            a.metric("Harga indikatif",f"Rp{fmt(q['price'],0)}")
            b.metric("Perubahan",f"{fmt(q['pct'])}%")
            c.metric("Volume",fmt(q['volume'],0))
            d.metric("Rentang",f"{fmt(q['low'])} – {fmt(q['high'])}")
            st.plotly_chart(chart(h,sym),use_container_width=True)
            x=indicators(h).iloc[-1]
            t1,t2,t3=st.tabs(["Teknikal","Fundamental","Berita"])
            with t1:
                m1,m2,m3,m4=st.columns(4)
                m1.metric("RSI 14",fmt(x["RSI14"]))
                m2.metric("MACD",fmt(x["MACD"]))
                m3.metric("SMA 20",fmt(x["SMA20"]))
                m4.metric("SMA 50",fmt(x["SMA50"]))
                if pd.notna(x["RSI14"]):
                    st.info("RSI ≥70: area jenuh beli; RSI ≤30: area jenuh jual. Ini bukan sinyal transaksi otomatis.")
                st.caption("Indikator dihitung dari data historis harian.")
            with t2:
                ratios=[("Kapitalisasi pasar",info.get("marketCap")),("PER",info.get("trailingPE")),("PBV",info.get("priceToBook")),("ROE",info.get("returnOnEquity")),("DER",info.get("debtToEquity")),("EPS",info.get("trailingEps")),("Dividend yield",info.get("dividendYield"))]
                cols=st.columns(4)
                for j,(label,val) in enumerate(ratios):
                    if label in ["Kapitalisasi pasar","EPS"] and val is not None:
                        value=f"Rp{fmt(val,0)}"
                    elif label in ["ROE","Dividend yield"] and val is not None:
                        value=f"{fmt(val*100)}%"
                    else:
                        value=fmt(val)
                    cols[j%4].metric(label,value)
                st.warning("Rasio Yahoo Finance dapat kosong, tertunda, atau berbeda definisi. Verifikasi dengan laporan emiten dan keterbukaan informasi BEI.")
            with t3:
                items=news_items(sym.replace(".JK","")+" saham Indonesia",10)
                for item in items:
                    st.markdown(f"**[{item['title']}]({item['link']})**")
                    st.caption(f"{item['source']} · {item['published']}")
                    st.divider()
                if not items: st.info("Belum ada berita yang tersedia.")

elif menu == "Berita":
    st.subheader("Berita pasar Indonesia")
    query=st.text_input("Cari berita", "IHSG saham Indonesia BEI emiten")
    for item in news_items(query,20):
        st.markdown(f"**[{item['title']}]({item['link']})**")
        st.caption(f"{item['source']} · {item['published']}")
        st.divider()

elif menu == "Watchlist":
    st.subheader("Watchlist saham")
    raw=st.text_input("Kode saham, pisahkan dengan koma","BBCA, BBRI, BMRI, TLKM, ANTM")
    symbols=[symbol_of(x) for x in raw.split(",") if x.strip()]
    rows=[]
    for sym in symbols[:30]:
        h=daily_data(sym,"5d"); i=intraday_data(sym); q=price_summary(h,i)
        if q: rows.append({"Kode":sym.replace(".JK",""),"Harga":q["price"],"Perubahan":q["change"],"Perubahan %":q["pct"],"Waktu":ts_text(q["time"])})
    if rows: st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True,column_config={"Harga":st.column_config.NumberColumn(format="Rp %.0f"),"Perubahan %":st.column_config.NumberColumn(format="%+.2f%%")})
    else: st.info("Belum ada data watchlist.")

elif menu == "Kalkulator Portofolio":
    st.subheader("Kalkulator untung/rugi")
    c1,c2,c3=st.columns(3)
    with c1: ticker=st.text_input("Kode saham","BBCA")
    with c2: avg=st.number_input("Harga beli rata-rata (Rp)",min_value=0.0,value=9000.0,step=10.0)
    with c3: lots=st.number_input("Jumlah lot",min_value=0,value=10,step=1)
    if st.button("Hitung nilai portofolio",type="primary"):
        sym=symbol_of(ticker); q=price_summary(daily_data(sym,"5d"),intraday_data(sym))
        if not q: st.error("Harga tidak tersedia.")
        else:
            shares=int(lots)*100
            cost=avg*shares
            value=q["price"]*shares
            pnl=value-cost
            a,b,c=st.columns(3)
            a.metric("Nilai pasar",f"Rp{fmt(value,0)}")
            b.metric("Modal",f"Rp{fmt(cost,0)}")
            c.metric("Untung / rugi",f"Rp{fmt(pnl,0)}",f"{fmt(pnl/cost*100 if cost else 0)}%")
            st.caption("Belum memperhitungkan biaya broker, pajak, dan aksi korporasi.")

st.divider()
st.caption("IDX Insight adalah alat riset, bukan rekomendasi beli/jual. Yahoo Finance/yfinance bukan feed resmi BEI, harga intraday dapat tertunda atau tidak tersedia. Refresh hanya terjadi saat halaman dibuka. Verifikasi harga dan informasi material melalui BEI serta laporan emiten.")
