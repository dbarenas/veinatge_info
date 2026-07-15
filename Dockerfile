# Imagen mínima para servidor pequeño (~130 MB final)
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends sqlite3 \
    && rm -rf /var/lib/apt/lists/* \
    && useradd -m appuser
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY main.py .
COPY src/ src/
COPY scripts/ scripts/
RUN mkdir -p data/db data/storage data/backups && chown -R appuser:appuser /app
USER appuser
EXPOSE 8000
# 1 worker: SQLite + rate-limiter en memoria asumen proceso único
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
