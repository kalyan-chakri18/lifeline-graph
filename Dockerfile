FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HOST=0.0.0.0 \
    PORT=8080 \
    LIFELINE_DB_PATH=/data/lifeline_graph.db \
    ALLOW_DEMO_LOGIN=false

WORKDIR /app

# Create non-root user and persistent data directory
RUN useradd --create-home --shell /bin/bash appuser \
    && mkdir -p /data \
    && chown -R appuser:appuser /app /data

COPY --chown=appuser:appuser database.py engine.py ai_analyst.py seed_expansion.py migrations.py enterprise.py graph_analytics.py blast_radius.py data_quality.py server.py schema_postgres_postgis.sql ./
COPY --chown=appuser:appuser static ./static

USER appuser

VOLUME ["/data"]
EXPOSE 8080

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
  CMD python -c "import os, urllib.request; port = os.environ.get('PORT', '8080'); urllib.request.urlopen(f'http://127.0.0.1:{port}/api/health', timeout=3)"

CMD ["python", "server.py"]
