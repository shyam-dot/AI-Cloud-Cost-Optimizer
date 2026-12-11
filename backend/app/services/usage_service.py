from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.usage import UsageRecord
from app.schemas.usage import DatasetSummary


def get_dataset_summary(db: Session) -> DatasetSummary:
    total_records = db.scalar(select(func.count(UsageRecord.id))) or 0
    total_resources = db.scalar(select(func.count(func.distinct(UsageRecord.resource_id)))) or 0
    total_cost = db.scalar(select(func.sum(UsageRecord.cost))) or 0.0
    date_min = db.scalar(select(func.min(UsageRecord.timestamp)))
    date_max = db.scalar(select(func.max(UsageRecord.timestamp)))
    services = [row[0] for row in db.execute(select(UsageRecord.service).distinct())]
    regions = [row[0] for row in db.execute(select(UsageRecord.region).distinct())]

    return DatasetSummary(
        total_records=total_records,
        total_resources=total_resources,
        date_range_start=date_min,
        date_range_end=date_max,
        total_cost=round(float(total_cost), 2),
        services=services,
        regions=regions,
    )


def list_usage_records(db: Session, limit: int = 100, offset: int = 0) -> list[UsageRecord]:
    stmt = select(UsageRecord).order_by(UsageRecord.timestamp.desc()).limit(limit).offset(offset)
    return list(db.scalars(stmt))
