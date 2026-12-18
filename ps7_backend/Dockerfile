FROM python:3.12-slim

WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    HF_HOME=/app/.hf_cache \
    DEVICE=cpu \
    VERIFIER_BASE_URL=http://verifier:8001

RUN apt-get update && apt-get install -y --no-install-recommends build-essential curl && rm -rf /var/lib/apt/lists/*

COPY ps7_backend/requirements.txt .
RUN pip install --no-cache-dir torch --index-url https://download.pytorch.org/whl/cpu && \
    pip install --no-cache-dir -r requirements.txt

COPY app/storage ./app/storage
COPY app/schemas ./app/schemas
COPY ps7_backend ./ps7_backend
COPY data/trusted_references.json ./data/trusted_references.json

RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"
ENV HF_LOCAL_ONLY=true

EXPOSE 8000
CMD ["uvicorn", "ps7_backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
