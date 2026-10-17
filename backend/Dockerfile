FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/workspace/backend/src

WORKDIR /workspace

COPY backend/requirements.txt /tmp/requirements.txt

RUN pip install --no-cache-dir \
    -r /tmp/requirements.txt

RUN useradd --create-home developer
COPY backend/src /workspace/backend/src
# COPY frontend/index.html /workspace/frontend/index.html
# COPY frontend/js /workspace/frontend/js
USER developer

CMD ["uvicorn", "trauma_copilot.api.main:app", "--host", "0.0.0.0", "--port", "8000"]
