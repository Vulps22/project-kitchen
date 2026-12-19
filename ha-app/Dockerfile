FROM alpine:3.24

RUN apk add --no-cache python3 py3-aiohttp tzdata

WORKDIR /app
COPY kitchen /app/kitchen
COPY migrations /app/migrations
COPY web /app/web

ENV KITCHEN_DB=/config/kitchen.db \
    KITCHEN_WEB=/app/web \
    KITCHEN_ADDR=0.0.0.0:8420 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

CMD ["python3", "-m", "kitchen"]
