# Stage 1: build the React app
FROM node:22-slim AS frontend
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: Python backend that also serves the built frontend
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/workspace/backend/src \
    PYTHONUNBUFFERED=1

WORKDIR /workspace

COPY backend/requirements.txt /tmp/requirements.txt
RUN pip install --no-cache-dir -r /tmp/requirements.txt

RUN useradd --create-home developer
COPY backend/src /workspace/backend/src
COPY east_trauma_pdfs /workspace/east_trauma_pdfs
COPY --from=frontend /app/dist /workspace/frontend/dist
USER developer

EXPOSE 8000
CMD ["uvicorn", "trauma_copilot.api.main:app", "--host", "0.0.0.0", "--port", "8000"]