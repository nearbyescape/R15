# syntax=docker/dockerfile:1.7
# KorouX — one image: the web dashboard (static build) served by the API + live signal engine.
# Optional: behind a TLS-inspecting proxy, pass its CA with  --secret id=extra_ca,src=/path/ca.crt

# ---- 1. build the web dashboard -------------------------------------------------------------
FROM node:22.11.0-alpine3.20 AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN --mount=type=secret,id=extra_ca,required=false \
    sh -c '[ -f /run/secrets/extra_ca ] && export NODE_EXTRA_CA_CERTS=/run/secrets/extra_ca; npm ci --no-audit --no-fund'
COPY web/ ./
RUN npm run build                      # -> /web/out (static export, same-origin API)

# ---- 2. runtime ------------------------------------------------------------------------------
FROM python:3.13.1-slim-bookworm
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 \
    KX_DATA_DIR=/data KX_WEB_DIR=/app/web/out TZ=UTC
WORKDIR /app
COPY backend/pyproject.toml backend/pyproject.toml
COPY backend/trader backend/trader
RUN --mount=type=secret,id=extra_ca,required=false \
    sh -c '[ -f /run/secrets/extra_ca ] && export PIP_CERT=/run/secrets/extra_ca; pip install --no-compile "./backend[live]"' \
 && useradd --system --uid 10001 --home /app koroux \
 && mkdir -p /data && chown koroux /data
COPY --from=web /web/out /app/web/out
USER koroux
WORKDIR /app/backend
VOLUME ["/data"]
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=5s --start-period=60s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=4).status == 200 else 1)"
# --proxy-headers: trust X-Forwarded-For/Proto from the Caddy container (the app port is never published)
CMD ["uvicorn", "trader.live.api:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*", "--workers", "1"]
