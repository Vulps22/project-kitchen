FROM alpine:3.24

RUN apk add --no-cache python3 py3-aiohttp tzdata bash curl libgcc libstdc++ ripgrep sqlite imagemagick imagemagick-jpeg imagemagick-webp imagemagick-heic \
 && curl -fsSL https://claude.ai/install.sh | bash \
 && cp -L /root/.local/bin/claude /usr/local/bin/claude \
 && rm -rf /root/.local /root/.claude /root/.claude.json /root/.cache

WORKDIR /app
COPY kitchen /app/kitchen
COPY migrations /app/migrations
COPY web /app/web

ENV KITCHEN_DB=/config/kitchen.db \
    KITCHEN_WEB=/app/web \
    KITCHEN_ADDR=0.0.0.0:8420 \
    KITCHEN_OPTIONS=/data/options.json \
    HOME=/data/claude \
    USE_BUILTIN_RIPGREP=0 \
    DISABLE_AUTOUPDATER=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

CMD ["python3", "-m", "kitchen"]
