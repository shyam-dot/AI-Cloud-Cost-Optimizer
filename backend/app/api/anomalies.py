from fastapi import APIRouter, HTTPException, Query

from app.schemas.ml import AnomalyRecord
from app.services import ml_service
from app.services.ml_service import ModelNotTrainedError

router = APIRouter(prefix="/anomalies", tags=["anomalies"])


@router.get("", response_model=list[AnomalyRecord])
def list_anomalies(limit: int = Query(50, ge=1, le=500)):
    try:
        return ml_service.get_anomalies(limit)
    except ModelNotTrainedError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
