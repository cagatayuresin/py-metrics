# syntax=docker/dockerfile:1.7
# --------------------------------------------------------------------
# PyMetrics frontend — React + Vite bundle served by Nginx
# --------------------------------------------------------------------

# ---- Stage 1: build ----------------------------------------------------
FROM node:20-alpine AS builder

WORKDIR /app

# Leverage Docker layer cache: install deps first, then copy source
COPY package.json package-lock.json* ./
RUN npm ci --prefer-offline --no-audit --progress=false \
 || npm install --no-audit --progress=false

COPY . .
RUN npm run build


# ---- Stage 2: runtime --------------------------------------------------
FROM nginx:1.27-alpine AS runtime

ARG VERSION=0.1.0
ARG VCS_REF
ARG BUILD_DATE

LABEL org.opencontainers.image.title="PyMetrics frontend" \
      org.opencontainers.image.description="React 18 + Vite dashboard for the PyMetrics software-metrics platform." \
      org.opencontainers.image.source="https://github.com/cagatayuresin/py-metrics" \
      org.opencontainers.image.url="https://github.com/cagatayuresin/py-metrics" \
      org.opencontainers.image.documentation="https://cagatayuresin.github.io/py-metrics/" \
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.authors="Cagatay Uresin <cagatayuresin@gmail.com>" \
      org.opencontainers.image.version="${VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}" \
      org.opencontainers.image.vendor="cagatayuresin"

# Bring in built assets and nginx config
COPY --from=builder /app/dist /usr/share/nginx/html
COPY nginx.conf /etc/nginx/conf.d/default.conf

EXPOSE 80

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD wget --spider --quiet http://127.0.0.1/ || exit 1

CMD ["nginx", "-g", "daemon off;"]
