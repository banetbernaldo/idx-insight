from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import feedparser
import yfinance as yf

TZ=ZoneInfo("Asia/Jakarta")
WATCH=["BBCA.JK","BBRI.JK","BMRI.JK","BBNI.JK","TLKM.JK","ASII.JK","ANTM.JK","GOTO.JK"]
def fmt(v):
    try: return f"{float(v):,.2f}".replace(",","X").replace(".",",").replace("X",".")
    except Exception: return "—"
def main():
    now=datetime.now(TZ)
    lines=[f"# IDX Insight — Laporan Pasar {now:%d %B %Y}", "", f"Dibuat: {now:%H:%M WIB}", "", "> Sumber harga Yahoo Finance melalui yfinance. Bukan feed resmi BEI dan bukan harga real-time yang dijamin.", "", "## IHSG"]
    try:
        h=yf.Ticker("^JKSE").history(period="1mo",interval="1d")
        if not h.empty:
            last=h.iloc[-1]; prev=h.iloc[-2] if len(h)>1 else last
            lines += [f"- Penutupan terakhir: **{fmt(last['Close'])}**",f"- Perubahan: **{fmt(last['Close']-prev['Close'])} poin ({fmt((last['Close']/prev['Close']-1)*100)}%)**",f"- Tanggal data: {h.index[-1]}"]
        else: lines.append("- Data IHSG belum tersedia.")
    except Exception as e: lines.append(f"- Pengambilan data IHSG gagal: {type(e).__name__}")
    lines += ["","## Watchlist","| Kode | Harga terakhir | Perubahan harian | Tanggal data |","|---|---:|---:|---|"]
    for sym in WATCH:
        try:
            h=yf.Ticker(sym).history(period="5d",interval="1d")
            if len(h)>=1:
                last=h.iloc[-1]; prev=h.iloc[-2] if len(h)>1 else last
                lines.append(f"| {sym.replace('.JK','')} | {fmt(last['Close'])} | {fmt(last['Close']-prev['Close'])} ({fmt((last['Close']/prev['Close']-1)*100)}%) | {h.index[-1].date()} |")
            else: lines.append(f"| {sym.replace('.JK','')} | Tidak tersedia | — | — |")
        except Exception: lines.append(f"| {sym.replace('.JK','')} | Gagal diambil | — | — |")
    lines += ["","## Berita pasar Indonesia"]
    try:
        feed=feedparser.parse("https://news.google.com/rss/search?q=IHSG+saham+Indonesia+BEI+emiten&hl=id&gl=ID&ceid=ID:id")
        for e in feed.entries[:10]:
            title=e.get("title","Tanpa judul").replace("[","(").replace("]",")")
            lines.append(f"- [{title}]({e.get('link','')}) — {e.get('published','Waktu tidak tersedia')}")
        if not feed.entries: lines.append("- Tidak ada headline yang tersedia.")
    except Exception: lines.append("- Pengambilan berita tidak berhasil.")
    lines += ["","## Catatan","Harga dan indikator bersifat informasional. Verifikasi data, keterbukaan informasi, dan laporan keuangan melalui BEI atau emiten. Jangan mengambil keputusan dari satu indikator atau headline saja."]
    out=Path("reports"); out.mkdir(exist_ok=True)
    (out/f"{now:%Y-%m-%d}.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    (out/"latest.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
if __name__=="__main__": main()
