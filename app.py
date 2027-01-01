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

st.set_page_config(page_title="IDX Insight — Market Intelligence", page_icon="◈", layout="wide", initial_sidebar_state="expanded")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
:root{--ink:#17231f;--muted:#78857f;--line:#e8eeea;--green:#087e5b;--green2:#e8f5ef;--canvas:#f7f9f7;--red:#c45151}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif;color:var(--ink)}
.stApp{background:var(--canvas)}
.block-container{max-width:1500px;padding:2rem 2.5rem 3rem}
h1,h2,h3{font-family:'Manrope',sans-serif;letter-spacing:-.045em;color:var(--ink)}
h1{font-size:2rem!important;font-weight:800!important}
h2{font-size:1.35rem!important;font-weight:750!important}
h3{font-size:1.05rem!important;font-weight:700!important}
[data-testid="stSidebar"]{background:#fff;border-right:1px solid var(--line)}
[data-testid="stSidebar"] .block-container{padding:1.6rem 1.1rem}
[data-testid="stSidebar"] [data-testid="stRadio"] label{font-weight:600;font-size:.92rem;padding:.22rem 0}
[data-testid="stMetric"]{background:#fff;border:1px solid var(--line);padding:17px 18px;border-radius:15px;box-shadow:0 2px 10px rgba(21,50,36,.025)}
[data-testid="stMetricLabel"]{font-size:.78rem!important;color:#7c8982!important;font-weight:600}
[data-testid="stMetricValue"]{font-family:'Manrope',sans-serif;font-weight:800;color:var(--ink);font-size:1.55rem}
[data-testid="stMetricDelta"]{font-size:.8rem}
[data-testid="stDataFrame"]{border:1px solid var(--line);border-radius:14px;overflow:hidden;background:#fff}
.stButton button{border-radius:10px;font-weight:650}
.stTextInput input,.stSelectbox div[data-baseweb="select"]>div,.stNumberInput input{border-radius:10px}
hr{border-color:var(--line)!important}
section[data-testid="stMain"]>div{padding-top:0}
.brand{font-family:'Manrope',sans-serif;font-weight:800;font-size:1.3rem;letter-spacing:-.07em;color:#17231f}
.brand em{font-style:normal;color:#07845d}
.eyebrow{font-size:.68rem;letter-spacing:.13em;font-weight:800;color:#87948d;text-transform:uppercase}
.page-title{font-family:'Manrope',sans-serif;font-size:1.95rem;font-weight:800;letter-spacing:-.06em;color:#17231f;margin:.12rem 0 .25rem}
.subline{color:#87928c;font-size:.86rem}
.panel{background:#fff;border:1px solid #e8eeea;border-radius:17px;padding:19px 21px;box-shadow:0 3px 16px rgba(22,49,36,.025)}
.panel-title{font-family:'Manrope',sans-serif;font-weight:750;font-size:1rem;color:#17231f}
.small-muted{color:#89958e;font-size:.76rem}
.market-pill{display:inline-block;background:#e8f5ef;color:#087e5b;border-radius:99px;padding:5px 10px;font-size:.7rem;font-weight:700}
.status-dot{display:inline-block;width:7px;height:7px;border-radius:50%;background:#0a9b6b;margin-right:6px}
.stock-symbol{font-family:'Manrope',sans-serif;font-weight:800;color:#17231f}
.stock-name{font-size:.75rem;color:#8a968f}
.news-title{font-weight:650;line-height:1.45;color:#24332c}
div[data-testid="stTabs"] button{font-weight:650}
footer{visibility:hidden}
</style>
""", unsafe_allow_html=True)

def now():
    return datetime.now(TZ)

def symbol_of(value: str) -> str:
    s = (value or "").strip().upper().replace(" ", "")
    if not s: return "BBCA.JK"
    return s if s.startswith("^") or "." in s else s + ".JK"

@st.cache_data(ttl=600, show_spinner=False)
def daily_data(symbol: str, period: str = "1y") -> pd.DataFrame:
    try:
        df = yf.Ticker(symbol).history(period=period, interval="1d", auto_adjust=False, actions=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = [c[0] for c in df.columns]
        return df.dropna(subset=["Close"]) if not df.empty else pd.DataFrame()
    except Exception: return pd.DataFrame()

@st.cache_data(ttl=60, show_spinner=False)
def intraday_data(symbol: str) -> pd.DataFrame:
    try:
        df = yf.Ticker(symbol).history(period="1d", interval="1m", auto_adjust=False, actions=False, prepost=False)
        if isinstance(df.columns, pd.MultiIndex): df.columns = [c[0] for c in df.columns]
        return df.dropna(subset=["Close"]) if not df.empty else pd.DataFrame()
    except Exception: return pd.DataFrame()

@st.cache_data(ttl=3600, show_spinner=False)
def company_info(symbol: str) -> dict:
    try:
        data = yf.Ticker(symbol).get_info()
        return data if isinstance(data, dict) else {}
    except Exception: return {}

@st.cache_data(ttl=900, show_spinner=False)
def news_items(query: str, limit: int = 15) -> list[dict]:
    url = "https://news.google.com/rss/search?q=" + quote_plus(query) + "&hl=id&gl=ID&ceid=ID:id"
    try:
        feed = feedparser.parse(url)
        return [{"title":e.get("title","Tanpa judul"),"link":e.get("link",""),"published":e.get("published","Waktu tidak tersedia"),"source":e.get("source",{}).get("title","Google News")} for e in feed.entries[:limit]]
    except Exception: return []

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
    if value is None or pd.isna(value): return "—"
    return f"{value:,.{digits}f}".replace(",", "X").replace(".", ",").replace("X", ".")

def ts_text(value):
    t = pd.Timestamp(value)
    t = t.tz_localize(TZ) if t.tzinfo is None else t.tz_convert(TZ)
    return t.strftime("%d %b %Y · %H:%M WIB")

def price_summary(daily: pd.DataFrame, intra: pd.DataFrame):
    if not intra.empty:
        x = intra.sort_index(); last = x.iloc[-1]; t = pd.Timestamp(x.index[-1])
        t = t.tz_localize(TZ) if t.tzinfo is None else t.tz_convert(TZ)
        prev = np.nan
        if not daily.empty:
            dd = daily.sort_index(); lastd = pd.Timestamp(dd.index[-1])
            lastd = lastd.tz_localize(TZ) if lastd.tzinfo is None else lastd.tz_convert(TZ)
            prev = float(dd.iloc[-2]["Close"] if lastd.date() == t.date() and len(dd)>1 else dd.iloc[-1]["Close"])
        close = float(last["Close"])
        return {"price":close,"prev":prev,"change":close-prev if pd.notna(prev) else np.nan,"pct":(close/prev-1)*100 if pd.notna(prev) and prev else np.nan,"time":t,"high":float(x["High"].max()),"low":float(x["Low"].min()),"volume":float(x["Volume"].fillna(0).sum()),"source":"Yahoo Finance · intraday 1 menit (dapat tertunda)"}
    if not daily.empty:
        x = daily.dropna(subset=["Close"]).sort_index(); last = x.iloc[-1]
        prev = float(x.iloc[-2]["Close"] if len(x)>1 else last["Close"])
        return {"price":float(last["Close"]),"prev":prev,"change":float(last["Close"])-prev,"pct":(float(last["Close"])/prev-1)*100 if prev else np.nan,"time":x.index[-1],"high":float(last.get("High",np.nan)),"low":float(last.get("Low",np.nan)),"volume":float(last.get("Volume",np.nan)),"source":"Yahoo Finance · penutupan harian (fallback)"}
    return None

def chart(df, symbol, height=430):
    x = indicators(df).tail(180)
    fig = go.Figure()
    fig.add_trace(go.Candlestick(x=x.index,open=x["Open"],high=x["High"],low=x["Low"],close=x["Close"],name="Harga",increasing_line_color="#07845d",decreasing_line_color="#d65b61",increasing_fillcolor="#07845d",decreasing_fillcolor="#d65b61"))
    fig.add_trace(go.Scatter(x=x.index,y=x["SMA20"],name="SMA 20",line=dict(color="#e5a33b",width=1.5)))
    fig.add_trace(go.Scatter(x=x.index,y=x["SMA50"],name="SMA 50",line=dict(color="#6685c7",width=1.5)))
    fig.update_layout(height=height,margin=dict(l=8,r=12,t=12,b=8),xaxis_rangeslider_visible=False,hovermode="x unified",legend=dict(orientation="h",y=1.08,x=0),template="plotly_white",paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="#fff",font=dict(family="DM Sans",color="#66736c",size=11))
    fig.update_xaxes(showgrid=False,zeroline=False,linecolor="#edf1ee")
    fig.update_yaxes(showgrid=True,gridcolor="#f0f3f0",zeroline=False,side="right")
    return fig

def page_header(kicker, title, description):
    st.markdown(f'<div class="eyebrow">{kicker}</div><div class="page-title">{title}</div><div class="subline">{description}</div>', unsafe_allow_html=True)

def metric_card(label, value, delta=None, positive=True):
    delta_html = ""
    if delta is not None:
        color = "#07845d" if positive else "#c45151"
        delta_html = f'<div style="font-size:.78rem;font-weight:700;color:{color};margin-top:7px">{delta}</div>'
    st.markdown(f'<div class="panel" style="padding:17px 18px"><div class="small-muted" style="font-weight:650">{label}</div><div style="font-family:Manrope,sans-serif;font-size:1.55rem;font-weight:800;letter-spacing:-.045em;margin-top:5px">{value}</div>{delta_html}</div>', unsafe_allow_html=True)

# Sidebar
with st.sidebar:
    st.markdown('<div class="brand">IDX <em>INSIGHT</em></div>', unsafe_allow_html=True)
    st.markdown('<div class="small-muted" style="margin:3px 0 24px">Market intelligence, made clear.</div>', unsafe_allow_html=True)
    st.markdown('<div class="eyebrow">Workspace</div>', unsafe_allow_html=True)
    menu = st.radio("Navigasi", ["Ringkasan Pasar","Analisis Saham","Watchlist","Berita","Kalkulator Portofolio"], label_visibility="collapsed")
    st.markdown("---")
    st.markdown('<div class="eyebrow">Preferensi data</div>', unsafe_allow_html=True)
    period_label = st.selectbox("Rentang grafik",["1 bulan","3 bulan","6 bulan","1 tahun","2 tahun","5 tahun"],index=3)
    period = {"1 bulan":"1mo","3 bulan":"3mo","6 bulan":"6mo","1 tahun":"1y","2 tahun":"2y","5 tahun":"5y"}[period_label]
    refresh = st.toggle("Refresh otomatis · 60 dtk", True)
    if st.button("↻  Segarkan data",use_container_width=True):
        st.cache_data.clear(); st.rerun()
    st.markdown("---")
    st.markdown('<div class="small-muted">DATA SOURCE</div><div style="font-size:.84rem;font-weight:700;margin-top:4px">Yahoo Finance</div><div class="small-muted">Bukan feed resmi Bursa Efek Indonesia.</div>',unsafe_allow_html=True)
    st.markdown('<div style="height:20px"></div><div class="small-muted">IDX INSIGHT · BETA 1.1</div>',unsafe_allow_html=True)

if refresh: st_autorefresh(interval=60_000,key="idx_auto_refresh")

# Top status bar
left,right = st.columns([3,1])
with left:
    st.markdown('<span class="status-dot"></span><span style="font-size:.78rem;font-weight:700;color:#718078">INDONESIA EQUITY MARKET</span>',unsafe_allow_html=True)
with right:
    st.markdown(f'<div style="text-align:right;font-size:.78rem;color:#87928c;font-weight:600">{now().strftime("%A, %d %B %Y · %H:%M WIB")}</div>',unsafe_allow_html=True)

if menu == "Ringkasan Pasar":
    page_header("Market overview","Pasar hari ini","Pantau pergerakan indeks dan saham pilihan dalam satu tampilan.")
    with st.spinner("Memuat data pasar..."):
        daily = daily_data("^JKSE",period); intra = intraday_data("^JKSE"); q = price_summary(daily,intra)
    if q:
        change_text = f"{fmt(q['change'])} poin · {fmt(q['pct'])}%"
        metric_card("IHSG · indikatif",fmt(q["price"]),change_text,pd.notna(q["pct"]) and q["pct"]>=0)
        a,b,c = st.columns(3)
        with a: metric_card("High hari ini",fmt(q["high"]))
        with b: metric_card("Low hari ini",fmt(q["low"]))
        with c: metric_card("Volume",fmt(q["volume"],0))
        st.markdown(f'<div class="small-muted" style="margin:10px 2px 18px">Observasi terakhir: {ts_text(q["time"])} · {q["source"]}</div>',unsafe_allow_html=True)
        st.markdown('<div class="panel-title">Pergerakan IHSG</div><div class="small-muted">Candlestick harian · SMA 20 dan SMA 50</div>',unsafe_allow_html=True)
        if not daily.empty: st.plotly_chart(chart(daily,"^JKSE",420),use_container_width=True,config={"displayModeBar":False})
        else: st.info("Grafik historis IHSG belum tersedia.")
    else: st.error("Data IHSG tidak tersedia dari penyedia saat ini.")
    st.markdown("## Saham yang dipantau")
    st.markdown('<div class="subline" style="margin-top:-10px;margin-bottom:12px">Snapshot saham likuid dan emiten populer di Bursa Efek Indonesia.</div>',unsafe_allow_html=True)
    rows=[]
    with st.spinner("Mengambil snapshot saham..."):
        for sym in WATCHLIST:
            h=daily_data(sym,"5d"); i=intraday_data(sym); s=price_summary(h,i)
            if s: rows.append({"Kode":sym.replace(".JK",""),"Emiten":NAMES.get(sym,sym),"Harga (Rp)":s["price"],"Perubahan":s["change"],"Perubahan (%)":s["pct"]})
    if rows:
        table=pd.DataFrame(rows).sort_values("Perubahan (%)",ascending=False,na_position="last")
        st.dataframe(table,use_container_width=True,hide_index=True,height=440,column_config={"Kode":st.column_config.TextColumn(width="small"),"Emiten":st.column_config.TextColumn(width="large"),"Harga (Rp)":st.column_config.NumberColumn(format="Rp %.0f"),"Perubahan":st.column_config.NumberColumn(format="%+.0f"),"Perubahan (%)":st.column_config.NumberColumn(format="%+.2f%%")})
    else: st.info("Snapshot saham belum tersedia. Coba segarkan data.")
    st.caption("Catatan: harga dapat tertunda. Perubahan dihitung terhadap acuan penutupan sebelumnya jika tersedia.")

elif menu == "Analisis Saham":
    page_header("Equity research","Analisis saham","Bedah harga, momentum teknikal, fundamental, dan berita emiten.")
    c1,c2=st.columns([2,3])
    with c1: choice=st.selectbox("Pilih emiten",[x.replace(".JK","") for x in WATCHLIST]+["Kode lainnya"])
    with c2:
        if choice=="Kode lainnya": choice=st.text_input("Kode saham BEI","BBCA")
        else: st.markdown('<div style="height:28px"></div>',unsafe_allow_html=True)
    sym=symbol_of(choice); h=daily_data(sym,period); i=intraday_data(sym); info=company_info(sym); q=price_summary(h,i)
    if h.empty or q is None: st.error("Data tidak tersedia. Periksa kode saham atau coba lagi.")
    else:
        company=info.get("longName",NAMES.get(sym,sym))
        price_color = "#07845d" if q["pct"] >= 0 else "#c45151"
        company_symbol = sym.replace(".JK", "")
        sector = info.get("sector", "Sektor tidak tersedia")
        price_text = fmt(q["price"], 0)
        pct_text = fmt(q["pct"])
        source_text = q["source"]
        st.markdown(
            f"""<div class="panel" style="margin:8px 0 18px"><div class="eyebrow">COMPANY PROFILE</div><div style="font-family:Manrope,sans-serif;font-size:1.45rem;font-weight:800;margin-top:5px">{company}</div><div class="small-muted">{company_symbol} · {sector} · Data {ts_text(q["time"])}</div><div style="font-family:Manrope,sans-serif;font-size:2rem;font-weight:800;margin-top:15px">Rp {price_text} <span style="font-size:.9rem;color:{price_color}">{pct_text}%</span></div><div class="small-muted">{source_text}</div></div>""",
            unsafe_allow_html=True,
        )
        a,b,c=st.columns(3)
        with a: metric_card("Perubahan",f"{fmt(q['change'])}","vs. penutupan sebelumnya",q["change"]>=0)
        with b: metric_card("Volume",fmt(q["volume"],0))
        with c: metric_card("Rentang hari ini",f"{fmt(q['low'],0)} – {fmt(q['high'],0)}")
        st.markdown("### Price action")
        st.plotly_chart(chart(h,sym,450),use_container_width=True,config={"displayModeBar":False})
        x=indicators(h).iloc[-1]
        t1,t2,t3=st.tabs(["Teknikal","Fundamental","Berita emiten"])
        with t1:
            a,b,c,d=st.columns(4)
            with a: metric_card("RSI · 14",fmt(x["RSI14"]))
            with b: metric_card("MACD",fmt(x["MACD"]))
            with c: metric_card("SMA · 20",fmt(x["SMA20"]))
            with d: metric_card("SMA · 50",fmt(x["SMA50"]))
            if pd.notna(x["RSI14"]):
                label="Jenuh beli" if x["RSI14"]>=70 else ("Jenuh jual" if x["RSI14"]<=30 else "Zona netral")
                st.info(f"RSI berada di {label.lower()} ({fmt(x['RSI14'])}). RSI bukan sinyal transaksi tunggal; kombinasikan dengan tren, volume, dan konteks fundamental.")
            st.caption("Indikator dihitung dari harga historis harian.")
        with t2:
            ratios=[("Kapitalisasi pasar",info.get("marketCap"),"currency"),("PER",info.get("trailingPE"),"number"),("PBV",info.get("priceToBook"),"number"),("ROE",info.get("returnOnEquity"),"percent"),("DER",info.get("debtToEquity"),"number"),("EPS",info.get("trailingEps"),"currency"),("Dividend yield",info.get("dividendYield"),"percent")]
            cols=st.columns(4)
            for j,(label,val,kind) in enumerate(ratios):
                value="—" if val is None else (f"Rp {fmt(val,0)}" if kind=="currency" else (f"{fmt(val*100)}%" if kind=="percent" else fmt(val)))
                with cols[j%4]: metric_card(label,value)
            st.warning("Data fundamental dari Yahoo Finance dapat kosong atau berbeda definisi. Cocokkan dengan laporan keuangan dan keterbukaan informasi emiten.")
        with t3:
            for item in news_items(sym.replace(".JK","")+" saham Indonesia",10):
                st.markdown(f'<div class="panel" style="margin:8px 0"><a href="{item["link"]}" target="_blank" style="text-decoration:none;color:#23342b"><div class="news-title">{item["title"]}</div></a><div class="small-muted" style="margin-top:7px">{item["source"]} · {item["published"]}</div></div>',unsafe_allow_html=True)
            if not news_items(sym.replace(".JK","")+" saham Indonesia",10): st.info("Belum ada berita yang tersedia.")

elif menu == "Watchlist":
    page_header("Your market","Watchlist","Bangun daftar pantauan dan cek perubahan harga tanpa berpindah halaman.")
    raw=st.text_input("Kode saham · pisahkan dengan koma","BBCA, BBRI, BMRI, TLKM, ANTM")
    symbols=list(dict.fromkeys(symbol_of(x) for x in raw.split(",") if x.strip()))[:30]
    rows=[]
    with st.spinner("Memuat watchlist..."):
        for sym in symbols:
            h=daily_data(sym,"5d"); i=intraday_data(sym); q=price_summary(h,i)
            if q: rows.append({"Kode":sym.replace(".JK",""),"Harga (Rp)":q["price"],"Perubahan (Rp)":q["change"],"Perubahan (%)":q["pct"],"Update":ts_text(q["time"])})
    if rows:
        st.dataframe(pd.DataFrame(rows),use_container_width=True,hide_index=True,height=min(650,90+len(rows)*42),column_config={"Harga (Rp)":st.column_config.NumberColumn(format="Rp %.0f"),"Perubahan (Rp)":st.column_config.NumberColumn(format="%+.0f"),"Perubahan (%)":st.column_config.NumberColumn(format="%+.2f%%")})
    else: st.info("Tidak ada data yang cocok dengan kode saham tersebut.")

elif menu == "Berita":
    page_header("Market pulse","Berita pasar","Ikuti perkembangan IHSG, emiten, kebijakan, dan sentimen pasar.")
    query=st.text_input("Topik atau emiten","IHSG saham Indonesia BEI emiten")
    items=news_items(query,25)
    if items:
        for item in items:
            st.markdown(f'<div class="panel" style="margin:9px 0"><a href="{item["link"]}" target="_blank" style="text-decoration:none"><div class="news-title">{item["title"]}</div></a><div class="small-muted" style="margin-top:8px">{item["source"]} · {item["published"]}</div></div>',unsafe_allow_html=True)
    else: st.info("Berita tidak ditemukan untuk kata kunci tersebut.")

elif menu == "Kalkulator Portofolio":
    page_header("Portfolio tools","Kalkulator portofolio","Hitung nilai pasar dan estimasi untung/rugi posisi saham.")
    with st.container(border=True):
        c1,c2,c3=st.columns(3)
        with c1: ticker=st.text_input("Kode saham","BBCA")
        with c2: avg=st.number_input("Harga beli rata-rata (Rp)",min_value=0.0,value=9000.0,step=10.0)
        with c3: lots=st.number_input("Jumlah lot",min_value=0,value=10,step=1)
        if st.button("Hitung posisi",type="primary",use_container_width=True):
            sym=symbol_of(ticker); q=price_summary(daily_data(sym,"5d"),intraday_data(sym))
            if not q: st.error("Harga saham tidak tersedia.")
            else:
                shares=int(lots)*100; cost=avg*shares; value=q["price"]*shares; pnl=value-cost
                st.markdown("### Ringkasan posisi")
                a,b,c=st.columns(3)
                with a: metric_card("Nilai pasar",f"Rp {fmt(value,0)}")
                with b: metric_card("Modal awal",f"Rp {fmt(cost,0)}")
                with c: metric_card("Estimasi P/L",f"Rp {fmt(pnl,0)}",f"{fmt(pnl/cost*100 if cost else 0)}%",pnl>=0)
                st.caption(f"Harga referensi Rp {fmt(q['price'],0)} · {q['source']}. Belum termasuk biaya broker, pajak, dan aksi korporasi.")

st.markdown("---")
st.markdown('<div class="small-muted">IDX INSIGHT · BETA · Alat bantu riset, bukan rekomendasi beli atau jual. Data harga menggunakan Yahoo Finance/yfinance, bukan feed resmi BEI; data intraday dapat tertunda atau tidak tersedia. Verifikasi informasi material melalui Bursa Efek Indonesia dan laporan resmi emiten.</div>',unsafe_allow_html=True)
