# IDX INSIGHT

Dashboard riset saham Indonesia berbasis **Streamlit**.

## Fitur
- Ringkasan IHSG dan watchlist saham Indonesia.
- Harga intraday 1 menit jika tersedia dari Yahoo Finance, dengan fallback ke harga penutupan harian.
- Grafik candlestick, SMA 20/50, RSI 14, dan MACD.
- Ringkasan rasio fundamental jika tersedia.
- Pencarian berita melalui Google News RSS.
- Watchlist saham dan kalkulator untung/rugi portofolio.
- Refresh otomatis setiap 60 detik selama aplikasi terbuka.

## Jalankan lokal
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Buka http://localhost:8501.

## Deploy — Streamlit Community Cloud
Repository ini disiapkan untuk **Streamlit Community Cloud**.

[Deploy IDX INSIGHT](https://share.streamlit.io/deploy?repository=banetbernaldo%2Fidx-insight&branch=main&mainModule=app.py)

Konfigurasi deployment:
- Repository: `banetbernaldo/idx-insight`
- Branch: `main`
- Main file path: `app.py`
- Python: default Community Cloud (Python 3.12)

Repository harus dapat diakses oleh akun Streamlit yang digunakan untuk deployment. Setelah aplikasi dibuat, perubahan di branch `main` akan memicu pembaruan aplikasi.

## Data dan keterbatasan
- Harga menggunakan Yahoo Finance/yfinance, bukan feed resmi Bursa Efek Indonesia.
- Data 1 menit tidak dijamin real-time, lengkap, atau selalu tersedia.
- Jika intraday tidak tersedia, dashboard menggunakan data penutupan harian.
- Google News RSS adalah agregator headline; buka artikel sumber untuk membaca konteks.
- Data fundamental dapat kosong atau berbeda definisi. Verifikasi melalui laporan dan keterbukaan informasi emiten di https://www.idx.co.id/.
- Refresh 60 detik berjalan selama browser membuka aplikasi.
- Aplikasi ditujukan untuk riset informasional, bukan rekomendasi beli/jual atau eksekusi transaksi.
