import pandas as pd

from app.schemas.analytics import CostBreakdownItem, CostTrendPoint, TopResourceItem

GRANULARITY_FREQ = {
    "daily": "D",
    "weekly": "W-MON",
    "monthly": "MS",
}

DIMENSION_COLUMNS = {
    "service": "service",
    "region": "region",
    "resource_type": "resource_type",
    "cloud_provider": "cloud_provider",
    "instance_type": "instance_type",
}


def compute_cost_trend(df: pd.DataFrame, granularity: str = "daily") -> list[CostTrendPoint]:
    if df.empty:
        return []

    freq = GRANULARITY_FREQ.get(granularity, "D")
    grouped = (
        df.set_index("timestamp")
        .resample(freq)
        .agg(cost=("cost", "sum"), record_count=("cost", "count"))
        .reset_index()
    )

    label_format = "%Y-%m-%d" if granularity != "monthly" else "%Y-%m"
    return [
        CostTrendPoint(
            period=row.timestamp.strftime(label_format),
            cost=round(float(row.cost), 2),
            record_count=int(row.record_count),
        )
        for row in grouped.itertuples()
    ]


def compute_cost_breakdown(df: pd.DataFrame, dimension: str) -> list[CostBreakdownItem]:
    if df.empty:
        return []

    column = DIMENSION_COLUMNS.get(dimension, "service")
    total_cost = df["cost"].sum()

    grouped = (
        df.groupby(column)
        .agg(cost=("cost", "sum"), record_count=("cost", "count"))
        .reset_index()
        .sort_values("cost", ascending=False)
    )

    return [
        CostBreakdownItem(
            name=str(getattr(row, column)),
            cost=round(float(row.cost), 2),
            percentage=round(float(row.cost) / float(total_cost) * 100, 2) if total_cost else 0.0,
            record_count=int(row.record_count),
        )
        for row in grouped.itertuples()
    ]


def compute_top_resources(df: pd.DataFrame, limit: int = 10) -> list[TopResourceItem]:
    if df.empty:
        return []

    grouped = (
        df.groupby("resource_id")
        .agg(
            service=("service", "first"),
            region=("region", "first"),
            resource_type=("resource_type", "first"),
            instance_type=("instance_type", "first"),
            total_cost=("cost", "sum"),
            avg_cpu_utilization=("cpu_utilization", "mean"),
            avg_memory_utilization=("memory_utilization", "mean"),
            record_count=("cost", "count"),
        )
        .reset_index()
        .sort_values("total_cost", ascending=False)
        .head(limit)
    )

    return [
        TopResourceItem(
            resource_id=row.resource_id,
            service=row.service,
            region=row.region,
            resource_type=row.resource_type,
            instance_type=row.instance_type,
            total_cost=round(float(row.total_cost), 2),
            avg_cpu_utilization=round(float(row.avg_cpu_utilization), 2),
            avg_memory_utilization=round(float(row.avg_memory_utilization), 2),
            record_count=int(row.record_count),
        )
        for row in grouped.itertuples()
    ]
