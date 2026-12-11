from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.usage import UsageRecord
from app.schemas.analytics import UploadResult
from app.schemas.usage import DatasetSummary, UsageRecordSchema
from app.services import usage_service
from app.services.data_processing import DatasetValidationError, parse_and_validate_csv

router = APIRouter(prefix="/data", tags=["data"])
MAX_UPLOAD_BYTES = 10 * 1024 * 1024


@router.get("/summary", response_model=DatasetSummary)
def dataset_summary(db: Session = Depends(get_db)):
    return usage_service.get_dataset_summary(db)


@router.get("/records", response_model=list[UsageRecordSchema])
def usage_records(
    limit: int = Query(100, ge=1, le=1000),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
):
    return usage_service.list_usage_records(db, limit=limit, offset=offset)


@router.post("/upload", response_model=UploadResult)
async def upload_billing_csv(
    file: UploadFile = File(...),
    mode: Literal["append", "replace"] = Query("append"),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Only .csv files are supported.")

    raw_bytes = await file.read(MAX_UPLOAD_BYTES + 1)
    await file.close()
    if len(raw_bytes) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="CSV file exceeds the 10 MiB upload limit.")
    try:
        df = parse_and_validate_csv(raw_bytes)
    except DatasetValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    if mode == "replace":
        db.query(UsageRecord).delete()

    db.bulk_insert_mappings(UsageRecord, df.to_dict(orient="records"))
    db.commit()

    total_after = db.scalar(select(func.count(UsageRecord.id))) or 0

    return UploadResult(
        filename=file.filename,
        mode=mode,
        rows_ingested=len(df),
        total_records_after=total_after,
    )
