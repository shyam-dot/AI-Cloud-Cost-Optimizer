"""Loads data/cloud_usage_dataset.csv into the backend SQLite database."""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))

from app.config import settings  # noqa: E402
from app.database import Base, engine, SessionLocal  # noqa: E402
from app.models.usage import UsageRecord  # noqa: E402


def seed():
    if not settings.dataset_path.exists():
        raise SystemExit(
            f"Dataset not found at {settings.dataset_path}. Run scripts/generate_dataset.py first."
        )

    df = pd.read_csv(settings.dataset_path)

    Base.metadata.drop_all(bind=engine, tables=[UsageRecord.__table__])
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()
    try:
        records = df.to_dict(orient="records")
        db.bulk_insert_mappings(UsageRecord, records)
        db.commit()
        print(f"Seeded {len(records)} usage records into {settings.database_path}")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
