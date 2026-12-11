from fastapi import APIRouter

from app.schemas.ml import ModelMetricsResponse
from app.services import ml_service

router = APIRouter(prefix="/models", tags=["models"])


@router.get("/metrics", response_model=ModelMetricsResponse)
def get_model_metrics():
    return ml_service.get_model_metrics()
