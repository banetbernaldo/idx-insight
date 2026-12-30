# IDX INSIGHT

Web app for Indonesian stock-market research, built with Streamlit and Python.

## Data and limitations

- Market data is retrieved from Yahoo Finance via `yfinance` for personal research. It is not an official IDX feed and is not guaranteed to be real-time or complete.
- The dashboard labels intraday availability and data timestamps; if intraday candles are unavailable, it falls back to daily data.
- News is aggregated from Google News RSS.

## Deploy

The application source is bundled in `app_bundle.b64`. The root Dockerfile decodes and extracts it during image build. Deploy this repository as a Docker web service, listening on the provider's `$PORT`.

## Local app

See the bundled `idx_insight_app/README.md` for local setup instructions.

This project is for informational research only and does not provide personalized investment advice.
