import json

import numpy as np
import pandas as pd
import pytest

from app.ml import anomaly_detection, forecasting
from app.services import ml_service

RNG = np.random.default_rng(7)


def _make_usage_df(n_days: int = 40, n_resources: int = 5) -> pd.DataFrame:
    rows = []
    for r in range(n_resources):
        for day in range(n_days):
            rows.append(
                {
                    "timestamp": pd.Timestamp("2026-01-01") + pd.Timedelta(days=day),
                    "cloud_provider": "azure",
                    "region": "eastus",
                    "service": "Virtual Machines",
                    "resource_id": f"vm-{r:02d}",
                    "resource_type": "vm",
                    "instance_type": "D2s_v5",
                    "cpu_utilization": float(RNG.normal(50, 5)),
                    "memory_utilization": float(RNG.normal(50, 5)),
                    "network_in": float(RNG.normal(10, 2)),
                    "network_out": float(RNG.normal(20, 3)),
                    "storage_used": 100.0,
                    "running_hours": 24.0,
                    "request_count": int(RNG.normal(1000, 50)),
                    "cost": float(RNG.normal(100 + r * 10, 5)),
                }
            )
    return pd.DataFrame(rows)


@pytest.fixture
def trained_artifacts(tmp_path, monkeypatch):
    df = _make_usage_df()

    daily = forecasting.build_daily_cost_series(df)
    forecast_model, forecast_metrics = forecasting.train_forecast_model(daily)
    forecast_path = tmp_path / "forecast_model.joblib"
    forecasting.save_forecast_artifacts(forecast_model, forecast_path)

    anomaly_model, anomaly_metrics = anomaly_detection.train_anomaly_model(df)
    anomaly_path = tmp_path / "anomaly_model.joblib"
    anomaly_detection.save_anomaly_artifacts(anomaly_model, anomaly_path)

    metrics_path = tmp_path / "metrics.json"
    metrics = {"forecast": forecast_metrics, "anomaly": anomaly_metrics, "trained_at": "2026-01-01T00:00:00Z"}
    metrics_path.write_text(json.dumps(metrics))

    monkeypatch.setattr(ml_service, "FORECAST_MODEL_PATH", forecast_path)
    monkeypatch.setattr(ml_service, "ANOMALY_MODEL_PATH", anomaly_path)
    monkeypatch.setattr(ml_service, "METRICS_PATH", metrics_path)
    monkeypatch.setattr(ml_service, "_forecast_model_cache", None)
    monkeypatch.setattr(ml_service, "_anomaly_model_cache", None)
    monkeypatch.setattr(ml_service, "load_usage_dataframe", lambda: df)

    return df


def test_get_forecast_returns_historical_and_future_points(trained_artifacts):
    response = ml_service.get_forecast(horizon_days=5)

    assert response.horizon_days == 5
    future_points = [p for p in response.points if p.forecast_cost is not None and p.actual_cost is None]
    assert len(future_points) == 5
    assert response.metrics.holdout_days == forecasting.HOLDOUT_DAYS


def test_get_anomalies_returns_records(trained_artifacts):
    anomalies = ml_service.get_anomalies(limit=10)
    assert isinstance(anomalies, list)
    for record in anomalies:
        assert record.severity in {"critical", "serious", "warning"}


def test_get_model_metrics_reflects_saved_file(trained_artifacts):
    metrics = ml_service.get_model_metrics()
    assert metrics.forecast is not None
    assert metrics.anomaly is not None
    assert metrics.trained_at == "2026-01-01T00:00:00Z"


def test_model_not_trained_error_when_artifacts_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(ml_service, "FORECAST_MODEL_PATH", tmp_path / "missing.joblib")
    monkeypatch.setattr(ml_service, "_forecast_model_cache", None)

    with pytest.raises(ml_service.ModelNotTrainedError):
        ml_service.get_forecast(horizon_days=7)
