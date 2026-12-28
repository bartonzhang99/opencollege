FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PYTHONPATH=/app \
    OPENCOLLEGE_DATA_DIR=/app/data

WORKDIR /app

RUN useradd --create-home --shell /usr/sbin/nologin appuser

COPY apps/api/requirements-prod.txt /app/requirements-prod.txt
RUN pip install --upgrade pip \
    && pip install -r /app/requirements-prod.txt

COPY apps/api/src /app/src
COPY apps/api/alembic.ini /app/alembic.ini
COPY apps/api/alembic /app/alembic
COPY data /app/data
RUN chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

CMD ["sh", "-c", "exec uvicorn src.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
