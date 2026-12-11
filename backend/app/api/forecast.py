from fastapi import APIRouter, HTTPException, Query

from app.schemas.ml import ForecastResponse
from app.services import ml_service
from app.services.ml_service import ModelNotTrainedError

router = APIRouter(prefix="/forecast", tags=["forecast"])


@router.get("", response_model=ForecastResponse)
def get_forecast(horizon_days: int = Query(14, ge=1, le=60)):
    try:
        return ml_service.get_forecast(horizon_days)
    except ModelNotTrainedError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
