#!/bin/bash
# start.sh

echo "🚀 Iniciando aplicación en modo producción"
echo "📍 Ejecutando migraciones..."
alembic upgrade head

echo "📍 Iniciando servidor..."
gunicorn app.main:app \
  -k uvicorn.workers.UvicornWorker \
  --workers 4 \
  --bind 0.0.0.0:${PORT:-8000} \
  --timeout 30 \
  --max-requests 1000 \
  --max-requests-jitter 100 \
  --access-logfile - \
  --error-logfile -
