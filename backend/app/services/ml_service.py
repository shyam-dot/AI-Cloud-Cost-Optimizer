import json

from app.config import settings
from app.ml import anomaly_detection, forecasting
from app.schemas.ml import (
    AnomalyMetrics,
    AnomalyRecord,
    ForecastMetrics,
    ForecastPoint,
    ForecastResponse,
    ModelMetricsResponse,
)
from app.services.data_processing import load_usage_dataframe

FORECAST_MODEL_PATH = settings.models_dir / "forecast_model.joblib"
ANOMALY_MODEL_PATH = settings.models_dir / "anomaly_model.joblib"
METRICS_PATH = settings.models_dir / "metrics.json"


class ModelNotTrainedError(RuntimeError):
    pass


_forecast_model_cache = None
_anomaly_model_cache = None


def _get_forecast_model():
    global _forecast_model_cache
    if _forecast_model_cache is None:
        if not FORECAST_MODEL_PATH.exists():
            raise ModelNotTrainedError(
                "Forecast model not found. Run `python scripts/train_models.py` first."
            )
        _forecast_model_cache = forecasting.load_forecast_model(FORECAST_MODEL_PATH)
    return _forecast_model_cache


def _get_anomaly_model():
    global _anomaly_model_cache
    if _anomaly_model_cache is None:
        if not ANOMALY_MODEL_PATH.exists():
            raise ModelNotTrainedError(
                "Anomaly detection model not found. Run `python scripts/train_models.py` first."
            )
        _anomaly_model_cache = anomaly_detection.load_anomaly_model(ANOMALY_MODEL_PATH)
    return _anomaly_model_cache


def _load_metrics() -> dict:
    if not METRICS_PATH.exists():
        return {}
    with open(METRICS_PATH) as f:
        return json.load(f)


def get_forecast(horizon_days: int) -> ForecastResponse:
    model = _get_forecast_model()
    df = load_usage_dataframe()
    daily = forecasting.build_daily_cost_series(df)

    metrics_dict = _load_metrics().get("forecast")
    residual_std = metrics_dict.get("residual_std", 0.0) if metrics_dict else 0.0

    future = forecasting.forecast_future(model, daily, horizon_days, residual_std)

    points: list[ForecastPoint] = [
        ForecastPoint(period=row.date.strftime("%Y-%m-%d"), actual_cost=round(float(row.cost), 2))
        for row in daily.itertuples()
    ]

    if points:
        # Anchor the forecast series to the last actual point so the two
        # lines connect visually instead of leaving a gap in the chart.
        last = points[-1]
        points[-1] = ForecastPoint(
            period=last.period,
            actual_cost=last.actual_cost,
            forecast_cost=last.actual_cost,
            lower_bound=last.actual_cost,
            upper_bound=last.actual_cost,
        )

    for row in future.itertuples():
        points.append(
            ForecastPoint(
                period=row.date.strftime("%Y-%m-%d"),
                forecast_cost=round(float(row.cost), 2),
                lower_bound=round(float(row.lower_bound), 2),
                upper_bound=round(float(row.upper_bound), 2),
            )
        )

    return ForecastResponse(
        horizon_days=horizon_days,
        points=points,
        metrics=ForecastMetrics(**metrics_dict) if metrics_dict else _zero_forecast_metrics(),
    )


def _zero_forecast_metrics() -> ForecastMetrics:
    return ForecastMetrics(
        mae=0.0, rmse=0.0, mape=0.0, residual_std=0.0, holdout_days=0, training_days=0
    )


def get_anomalies(limit: int) -> list[AnomalyRecord]:
    model = _get_anomaly_model()
    df = load_usage_dataframe()
    anomalies = anomaly_detection.detect_anomalies(model, df)

    return [
        AnomalyRecord(
            resource_id=row.resource_id,
            timestamp=row.timestamp.strftime("%Y-%m-%d"),
            service=row.service,
            region=row.region,
            instance_type=row.instance_type,
            cost=round(float(row.cost), 2),
            expected_cost=round(float(row.expected_cost), 2),
            deviation_pct=round(float(row.deviation_pct), 1),
            severity=row.severity,
            anomaly_score=round(float(row.anomaly_score), 4),
        )
        for row in anomalies.head(limit).itertuples()
    ]


def get_model_metrics() -> ModelMetricsResponse:
    metrics_dict = _load_metrics()
    forecast_metrics = metrics_dict.get("forecast")
    anomaly_metrics = metrics_dict.get("anomaly")
    return ModelMetricsResponse(
        forecast=ForecastMetrics(**forecast_metrics) if forecast_metrics else None,
        anomaly=AnomalyMetrics(**anomaly_metrics) if anomaly_metrics else None,
        trained_at=metrics_dict.get("trained_at"),
    )
