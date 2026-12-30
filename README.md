# IDX INSIGHT

Dashboard riset saham Indonesia berbasis Streamlit.

## Fitur
- Ringkasan IHSG dan watchlist saham Indonesia.
- Harga intraday 1 menit jika tersedia dari Yahoo Finance; otomatis fallback ke data penutupan harian.
- Grafik candlestick, SMA 20/50, RSI 14, MACD.
- Ringkasan rasio fundamental jika tersedia.
- Pencarian berita via Google News RSS.
- Watchlist dan kalkulator untung/rugi portofolio.
- Refresh otomatis setiap 60 detik selama browser terbuka.

## Jalankan lokal
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```
Buka http://localhost:8501.

## Deploy gratis
Gunakan Streamlit Community Cloud:
https://share.streamlit.io/deploy?repository=banetbernaldo/idx-insight&branch=main&mainModule=app.py

Pilih repository `banetbernaldo/idx-insight`, branch `main`, dan file `app.py`, lalu klik Deploy. Community Cloud menghubungkan repository GitHub dan akan memperbarui app ketika kode berubah.

Alternatif Render: repository ini memiliki `render.yaml`. Buka https://dashboard.render.com/blueprint/new?repo=https://github.com/banetbernaldo/idx-insight dan pilih Free.

## Data dan keterbatasan
- Harga melalui Yahoo Finance/yfinance, bukan feed resmi BEI.
- Interval 1 menit dicoba tetapi tidak dijamin real-time, lengkap, atau selalu tersedia.
- Jika intraday tidak tersedia, dashboard menampilkan data penutupan harian.
- Google News RSS adalah agregator headline; buka artikel sumber untuk membaca konteks.
- Data fundamental dapat kosong atau berbeda definisi. Verifikasi laporan dan keterbukaan informasi emiten di https://www.idx.co.id/.
- Refresh 60 detik hanya saat browser terbuka.
- Aplikasi ditujukan untuk riset informasional, bukan rekomendasi beli/jual atau eksekusi transaksi.
