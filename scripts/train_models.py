"""Trains the forecasting (XGBoost) and anomaly detection (Isolation Forest)
models on the currently-seeded usage data and saves them under
backend/app/ml/artifacts/, along with a metrics.json summarizing evaluation
results (MAE/RMSE/MAPE for forecasting, contamination/flag-rate for anomaly
detection).

Run this after seeding or updating the database:
    python scripts/train_models.py
"""
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings  # noqa: E402
from app.ml import anomaly_detection, forecasting  # noqa: E402
from app.services.data_processing import load_usage_dataframe  # noqa: E402


def main():
    df = load_usage_dataframe()
    if df.empty:
        raise SystemExit("No usage data found. Run scripts/seed_database.py first.")

    settings.models_dir.mkdir(parents=True, exist_ok=True)

    print(f"Loaded {len(df)} usage records.")

    print("Training forecast model...")
    daily = forecasting.build_daily_cost_series(df)
    forecast_model, forecast_metrics = forecasting.train_forecast_model(daily)
    forecasting.save_forecast_artifacts(forecast_model, settings.models_dir / "forecast_model.joblib")
    print(f"  Forecast metrics: {forecast_metrics}")

    print("Training anomaly detection model...")
    anomaly_model, anomaly_metrics = anomaly_detection.train_anomaly_model(df)
    anomaly_detection.save_anomaly_artifacts(anomaly_model, settings.models_dir / "anomaly_model.joblib")
    print(f"  Anomaly metrics: {anomaly_metrics}")

    metrics = {
        "forecast": forecast_metrics,
        "anomaly": anomaly_metrics,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    with open(settings.models_dir / "metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)

    print(f"Saved models and metrics to {settings.models_dir}")


if __name__ == "__main__":
    main()
