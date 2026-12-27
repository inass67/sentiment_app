# Image de l'API, version finale en deux étapes.
# Le modèle n'est pas dans l'image : il est monté dans /app/models (voir docker-compose.yml).

# --- Étape 1 : installer les dépendances dans un environnement virtuel ---
FROM python:3.12-slim AS construction
RUN python -m venv /opt/venv
COPY requirements-api.txt .
RUN /opt/venv/bin/pip install --no-cache-dir -r requirements-api.txt

# --- Étape 2 : l'image livrée, sans les restes de la construction ---
FROM python:3.12-slim
RUN useradd --create-home --uid 1000 appuser
WORKDIR /app
COPY --from=construction /opt/venv /opt/venv
COPY src/ src/
# rag/ et llm/ sont importés par api/main.py ; sans leurs bibliothèques, le RAG reste désactivé
COPY rag/ rag/
COPY llm/ llm/
COPY api/ api/
ENV PATH=/opt/venv/bin:$PATH \
    PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/src \
    MODEL_PATH=/app/models/sentiment.joblib \
    UVICORN_LOG_LEVEL=info
USER appuser
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=3 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=2)"]
CMD ["sh", "-c", "exec uvicorn api.main:app --host 0.0.0.0 --port 8000 --log-level $UVICORN_LOG_LEVEL"]
