FROM node:22-alpine AS frontend
WORKDIR /app/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run typecheck && npm run build

FROM python:3.12-slim
WORKDIR /app/backend
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 libgl1 tesseract-ocr tesseract-ocr-swe tesseract-ocr-eng \
    && rm -rf /var/lib/apt/lists/*
COPY backend/requirements-workspace.txt ./requirements-workspace.txt
COPY backend/requirements-workspace-observability.txt ./requirements-workspace-observability.txt
RUN pip install --no-cache-dir -r requirements-workspace-observability.txt
COPY backend/workspace/ ./workspace/
COPY --from=frontend /app/frontend/dist /app/frontend/dist
RUN useradd --uid 10001 --create-home bim && mkdir -p /data && chown bim:bim /data
USER bim
ENV PYTHONUNBUFFERED=1 PERSIST_DIR=/data WORKSPACE_RUN_WORKER=0 WORKSPACE_AI_MODE=sources
EXPOSE 8000
CMD ["sh", "-c", "uvicorn workspace.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
