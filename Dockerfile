# LeeView in one container: the API, the dashboard and the Chrome extension zip, all on port 8000.
#   docker run -p 127.0.0.1:8000:8000 -v leeview-data:/data ghcr.io/devams23/leeview

# ---- 1. Build the dashboard and the extension ---------------------------------------------
# The web build is the same on every platform, so it runs natively even in a multi-arch build.
FROM --platform=$BUILDPLATFORM node:22-slim AS web

WORKDIR /build/dashboard
COPY app/dashboard/package.json app/dashboard/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY app/dashboard/ ./
RUN npm run build

WORKDIR /build/extension
COPY app/extension/package.json app/extension/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY app/extension/ ./
RUN npm run build

# ---- 2. Run the backend ------------------------------------------------------------------
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    STORAGE=sqlite \
    DATA_DIR=/data \
    FRONTEND_DIR=/app/frontend \
    EXTENSION_ZIP=/app/extension.zip

WORKDIR /app

# Dependencies first, from pyproject.toml, so code changes don't reinstall them.
COPY app/backend/pyproject.toml ./
RUN python -c "import tomllib; print('\n'.join(tomllib.load(open('pyproject.toml', 'rb'))['project']['dependencies']))" > requirements.txt \
    && pip install --no-cache-dir -r requirements.txt \
    && rm requirements.txt

COPY app/backend/src ./src
COPY --from=web /build/dashboard/dist ./frontend

# The zip unpacks to a leeview-extension/ folder, ready for "Load unpacked".
COPY --from=web /build/extension/dist /tmp/leeview-extension
RUN cd /tmp && python -m zipfile -c /app/extension.zip leeview-extension/ && rm -rf /tmp/leeview-extension

RUN useradd --system --uid 10001 --home-dir /data --no-create-home leeview \
    && mkdir -p /data \
    && chown leeview /data
USER leeview
VOLUME /data

EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=3s --start-period=10s \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/api/health', timeout=2)"

WORKDIR /app/src
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
