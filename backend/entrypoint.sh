#!/bin/sh
set -e

# Idempotent first-run bootstrap: generate the synthetic dataset, seed the
# database, and train the ML models only if they aren't already present
# (e.g. restored from a Docker volume on container restart).

if [ ! -f /app/data/cloud_usage_dataset.csv ]; then
  echo "[entrypoint] Generating synthetic dataset..."
  python /app/scripts/generate_dataset.py
fi

if [ ! -f /app/backend/data/app.db ]; then
  echo "[entrypoint] Seeding database..."
  python /app/scripts/seed_database.py
fi

if [ ! -f /app/backend/app/ml/artifacts/metrics.json ]; then
  echo "[entrypoint] Training forecasting + anomaly detection models..."
  python /app/scripts/train_models.py
fi

echo "[entrypoint] Starting API server..."
exec uvicorn app.main:app --host 0.0.0.0 --port 8020
