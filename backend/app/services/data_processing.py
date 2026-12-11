import io

import numpy as np
import pandas as pd

from app.database import engine

# The canonical internal schema every usage record is normalized to,
# regardless of what a source export happens to call its columns. This is
# the schema `load_usage_dataframe()` reads from SQLite and every service
# (analytics, ML, optimization, simulator, AI) downstream assumes.
REQUIRED_COLUMNS = [
    "timestamp",
    "cloud_provider",
    "region",
    "service",
    "resource_id",
    "resource_type",
    "instance_type",
    "cpu_utilization",
    "memory_utilization",
    "network_in",  # GB transferred in
    "network_out",  # GB transferred out
    "storage_used",  # GB provisioned/used
    "running_hours",
    "request_count",
    "cost",
]

NUMERIC_COLUMNS = [
    "cpu_utilization",
    "memory_utilization",
    "network_in",
    "network_out",
    "storage_used",
    "running_hours",
    "request_count",
    "cost",
]

# Common alternate column names accepted on CSV upload (e.g. exports that
# spell out the unit in the header) and normalized to the canonical name
# above before validation. Add new aliases here as other naming
# conventions come up — uploaders should never have to rename columns
# by hand to match our internal schema.
COLUMN_ALIASES = {
    "network_in_gb": "network_in",
    "network_out_gb": "network_out",
    "storage_used_gb": "storage_used",
}


def _normalize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    """Renames recognized alias columns (case/whitespace-insensitive) to
    their canonical name. If a canonical column is already present, an
    alias for it is left alone rather than overwritten, to avoid producing
    a duplicate column name."""
    existing = set(df.columns)
    rename_map = {}
    for col in df.columns:
        canonical = COLUMN_ALIASES.get(str(col).strip().lower())
        if canonical and canonical not in existing:
            rename_map[col] = canonical
    return df.rename(columns=rename_map)


class DatasetValidationError(ValueError):
    pass


def load_usage_dataframe() -> pd.DataFrame:
    query = f"SELECT {', '.join(REQUIRED_COLUMNS)} FROM usage_records"
    with engine.connect() as conn:
        df = pd.read_sql_query(query, conn)

    if df.empty:
        return df

    df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


def parse_and_validate_csv(raw_bytes: bytes) -> pd.DataFrame:
    try:
        df = pd.read_csv(io.BytesIO(raw_bytes), nrows=100_001)
    except Exception as exc:  # pandas raises various parser errors
        raise DatasetValidationError("Could not parse CSV. Check its encoding and format.") from exc

    if len(df) > 100_000:
        raise DatasetValidationError("CSV exceeds the 100,000 row limit.")

    df = _normalize_column_names(df)

    missing = [col for col in REQUIRED_COLUMNS if col not in df.columns]
    if missing:
        raise DatasetValidationError(
            f"Missing required column(s): {', '.join(missing)}"
        )

    df = df[REQUIRED_COLUMNS].copy()

    try:
        df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m-%d")
    except Exception as exc:
        raise DatasetValidationError("Invalid 'timestamp' values. Use valid dates.") from exc

    for col in NUMERIC_COLUMNS:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    numeric = df[NUMERIC_COLUMNS]
    finite = np.isfinite(numeric.to_numpy())
    if numeric.isna().any().any() or not finite.all():
        bad_cols = numeric.columns[
            numeric.isna().any() | ~finite.all(axis=0)
        ].tolist()
        raise DatasetValidationError(
            f"Non-numeric or missing values found in column(s): {', '.join(bad_cols)}"
        )

    if df.empty:
        raise DatasetValidationError("CSV contains no data rows.")

    text_columns = ["cloud_provider", "region", "service", "resource_id", "resource_type", "instance_type"]
    if df[text_columns].isna().any().any() or df[text_columns].astype(str).apply(
        lambda column: column.str.strip().eq("")
    ).any().any():
        raise DatasetValidationError("Text fields must contain non-empty values.")
    if (numeric < 0).any().any():
        raise DatasetValidationError("Numeric usage and cost values cannot be negative.")
    if (df["cpu_utilization"] > 100).any() or (df["memory_utilization"] > 100).any():
        raise DatasetValidationError("CPU and memory utilization must be between 0 and 100.")
    if (df["running_hours"] > 24).any():
        raise DatasetValidationError("Running hours must be between 0 and 24 per day.")
    if (df["request_count"] % 1 != 0).any():
        raise DatasetValidationError("Request counts must be whole numbers.")

    df["request_count"] = df["request_count"].round().astype(int)
    return df
