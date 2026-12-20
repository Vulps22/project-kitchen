FROM python:3.14-slim

ARG KROKO=https://huggingface.co/csukuangfj/sherpa-onnx-streaming-zipformer-en-kroko-2025-08-06/resolve/main

RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl bash tzdata sqlite3 imagemagick ripgrep \
 && rm -rf /var/lib/apt/lists/* \
 && pip install --no-cache-dir aiohttp==3.13.5 sherpa-onnx==2.0.4 numpy==2.4.6 \
 && curl -fsSL https://claude.ai/install.sh | bash \
 && cp -L /root/.local/bin/claude /usr/local/bin/claude \
 && rm -rf /root/.local /root/.claude /root/.claude.json /root/.cache \
 && mkdir -p /app/models/kroko \
 && for f in encoder.onnx decoder.onnx joiner.onnx tokens.txt; do curl -fsSL -o /app/models/kroko/$f "$KROKO/$f"; done

WORKDIR /app
COPY kitchen /app/kitchen
COPY migrations /app/migrations
COPY web /app/web

ENV KITCHEN_DB=/config/kitchen.db \
    KITCHEN_WEB=/app/web \
    KITCHEN_ADDR=0.0.0.0:8420 \
    KITCHEN_OPTIONS=/data/options.json \
    KITCHEN_SPEECH_MODEL=/app/models/kroko \
    HOME=/data/claude \
    DISABLE_AUTOUPDATER=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

CMD ["python3", "-m", "kitchen"]
