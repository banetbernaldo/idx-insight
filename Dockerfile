FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY idx_insight_bundle.zip.b64 /tmp/idx_insight_bundle.zip.b64

# Decode and extract the source bundle during image build.
RUN python -c "import base64, pathlib, zipfile; p=pathlib.Path('/tmp/idx_insight_bundle.zip'); p.write_bytes(base64.b64decode(pathlib.Path('/tmp/idx_insight_bundle.zip.b64').read_text())); zipfile.ZipFile(p).extractall('/app'); p.unlink()" \
    && pip install --upgrade pip \
    && pip install -r /app/idx_insight_app/requirements.txt

EXPOSE 10000

CMD ["sh", "-c", "streamlit run /app/idx_insight_app/app.py --server.address 0.0.0.0 --server.port ${PORT:-10000} --server.headless true"]
