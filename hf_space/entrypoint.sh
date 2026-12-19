#!/bin/sh
set -e

echo "Starting TrueScholar PS2 AI Reliability Verifier on 127.0.0.1:8001..."
uvicorn app.main:app --host 127.0.0.1 --port 8001 &

echo "Starting TrueScholar PS7 Local RAG Backend on 127.0.0.1:8000..."
uvicorn ps7_backend.main:app --host 127.0.0.1 --port 8000 &

echo "Starting Nginx gateway on 0.0.0.0:7860..."
exec nginx -g "daemon off;"
