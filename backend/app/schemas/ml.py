from pydantic import BaseModel


class ForecastPoint(BaseModel):
    period: str
    actual_cost: float | None = None
    forecast_cost: float | None = None
    lower_bound: float | None = None
    upper_bound: float | None = None


class ForecastMetrics(BaseModel):
    mae: float
    rmse: float
    mape: float
    residual_std: float
    holdout_days: int
    training_days: int


class ForecastResponse(BaseModel):
    horizon_days: int
    points: list[ForecastPoint]
    metrics: ForecastMetrics


class AnomalyRecord(BaseModel):
    resource_id: str
    timestamp: str
    service: str
    region: str
    instance_type: str
    cost: float
    expected_cost: float
    deviation_pct: float
    severity: str
    anomaly_score: float


class AnomalyMetrics(BaseModel):
    contamination: float
    total_records: int
    anomalies_flagged: int


class ModelMetricsResponse(BaseModel):
    forecast: ForecastMetrics | None
    anomaly: AnomalyMetrics | None
    trained_at: str | None
