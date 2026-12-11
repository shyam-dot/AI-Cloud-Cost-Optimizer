import pandas as pd

from app.schemas.optimization import OptimizationSummary, Recommendation
from app.services import pricing_service

DAYS_PER_MONTH = 30

IDLE_CPU_THRESHOLD = 5.0
IDLE_MEMORY_THRESHOLD = 10.0
UNDERUTILIZED_CPU_THRESHOLD = 30.0
UNDERUTILIZED_MEMORY_THRESHOLD = 40.0

STORAGE_UNUSED_REQUESTS_THRESHOLD = 5.0
STORAGE_LOW_ACTIVITY_REQUESTS_THRESHOLD = 2000.0

DATABASE_IDLE_REQUESTS_THRESHOLD = 50.0


def _clamp(value: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, value))


def build_resource_summary(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregates the raw usage dataframe into one row per resource_id with
    the stats the optimization rules need."""
    grouped = (
        df.groupby("resource_id")
        .agg(
            service=("service", "first"),
            region=("region", "first"),
            resource_type=("resource_type", "first"),
            instance_type=("instance_type", "first"),
            avg_cpu=("cpu_utilization", "mean"),
            avg_memory=("memory_utilization", "mean"),
            avg_request_count=("request_count", "mean"),
            total_cost=("cost", "sum"),
            days_observed=("cost", "count"),
        )
        .reset_index()
    )
    grouped["avg_daily_cost"] = grouped["total_cost"] / grouped["days_observed"]
    return grouped


def _build_recommendation(
    row,
    *,
    action: str,
    action_label: str,
    recommended_instance_type: str | None,
    optimized_ratio: float,
    confidence: float,
    reason: str,
) -> Recommendation:
    current_monthly_cost = row.avg_daily_cost * DAYS_PER_MONTH
    optimized_monthly_cost = current_monthly_cost * optimized_ratio
    monthly_savings = current_monthly_cost - optimized_monthly_cost
    savings_pct = (monthly_savings / current_monthly_cost * 100) if current_monthly_cost else 0.0

    return Recommendation(
        resource_id=row.resource_id,
        service=row.service,
        region=row.region,
        resource_type=row.resource_type,
        current_instance_type=row.instance_type,
        recommended_instance_type=recommended_instance_type,
        action=action,
        action_label=action_label,
        cpu_utilization=round(float(row.avg_cpu), 2),
        memory_utilization=round(float(row.avg_memory), 2),
        avg_daily_requests=round(float(row.avg_request_count), 1),
        current_monthly_cost=round(float(current_monthly_cost), 2),
        optimized_monthly_cost=round(float(optimized_monthly_cost), 2),
        monthly_savings=round(float(monthly_savings), 2),
        annual_savings=round(float(monthly_savings) * 12, 2),
        savings_pct=round(float(savings_pct), 1),
        confidence=int(round(_clamp(confidence, 50, 98))),
        reason=reason,
    )


def _classify_vm(row) -> Recommendation | None:
    if row.avg_cpu < IDLE_CPU_THRESHOLD and row.avg_memory < IDLE_MEMORY_THRESHOLD:
        confidence = 95 if row.days_observed >= 30 else 80
        reason = (
            f"Average CPU utilization is {row.avg_cpu:.1f}% and memory "
            f"{row.avg_memory:.1f}% over {row.days_observed} days - this resource "
            "shows no meaningful usage and can likely be stopped or terminated."
        )
        return _build_recommendation(
            row,
            action="stop",
            action_label="Stop idle resource",
            recommended_instance_type=None,
            optimized_ratio=0.0,
            confidence=confidence,
            reason=reason,
        )

    if row.avg_cpu < UNDERUTILIZED_CPU_THRESHOLD and row.avg_memory < UNDERUTILIZED_MEMORY_THRESHOLD:
        cheaper = pricing_service.find_cheaper_compute(row.instance_type)
        if cheaper is None:
            return None
        new_type, new_rate = cheaper
        current_rate, _category = pricing_service.get_compute_rate(row.instance_type)
        ratio = new_rate / current_rate
        confidence = 95 - row.avg_cpu * 1.3
        reason = (
            f"Average CPU utilization is {row.avg_cpu:.1f}% and memory "
            f"{row.avg_memory:.1f}% over {row.days_observed} days - the workload "
            f"fits comfortably on a smaller {new_type} instance."
        )
        return _build_recommendation(
            row,
            action="rightsize",
            action_label=f"Rightsize to {new_type}",
            recommended_instance_type=new_type,
            optimized_ratio=ratio,
            confidence=confidence,
            reason=reason,
        )

    return None


def _classify_storage(row) -> Recommendation | None:
    if row.avg_request_count < STORAGE_UNUSED_REQUESTS_THRESHOLD:
        reason = (
            f"Average of {row.avg_request_count:.0f} requests/day over "
            f"{row.days_observed} days - this volume appears unused and can "
            "likely be deleted."
        )
        return _build_recommendation(
            row,
            action="delete",
            action_label="Delete unused storage",
            recommended_instance_type=None,
            optimized_ratio=0.0,
            confidence=90,
            reason=reason,
        )

    if row.avg_request_count < STORAGE_LOW_ACTIVITY_REQUESTS_THRESHOLD:
        cheaper = pricing_service.find_cheaper_storage(row.instance_type)
        if cheaper is None:
            return None
        new_type, new_rate = cheaper
        current_rate = pricing_service.get_storage_rate(row.instance_type)
        ratio = new_rate / current_rate
        reason = (
            f"Average of {row.avg_request_count:.0f} requests/day - this access "
            f"pattern doesn't need {row.instance_type}; {new_type} offers the "
            "same capacity at a lower tier."
        )
        return _build_recommendation(
            row,
            action="downgrade_storage",
            action_label=f"Downgrade to {new_type}",
            recommended_instance_type=new_type,
            optimized_ratio=ratio,
            confidence=78,
            reason=reason,
        )

    return None


def _classify_database(row) -> Recommendation | None:
    if row.avg_cpu < IDLE_CPU_THRESHOLD and row.avg_request_count < DATABASE_IDLE_REQUESTS_THRESHOLD:
        confidence = 92 if row.days_observed >= 30 else 78
        reason = (
            f"Average CPU utilization is {row.avg_cpu:.1f}% with "
            f"{row.avg_request_count:.0f} requests/day over {row.days_observed} "
            "days - this database appears idle and can likely be paused or removed."
        )
        return _build_recommendation(
            row,
            action="stop",
            action_label="Pause idle database",
            recommended_instance_type=None,
            optimized_ratio=0.0,
            confidence=confidence,
            reason=reason,
        )

    if row.avg_cpu < UNDERUTILIZED_CPU_THRESHOLD:
        cheaper = pricing_service.find_cheaper_database(row.instance_type)
        if cheaper is None:
            return None
        new_service, new_rate = cheaper
        current_rate = pricing_service.get_database_rate(row.instance_type)
        ratio = new_rate / current_rate
        confidence = 90 - row.avg_cpu * 1.3
        reason = (
            f"Average CPU utilization is {row.avg_cpu:.1f}% over "
            f"{row.days_observed} days - {new_service} covers this workload at "
            "a lower tier."
        )
        return _build_recommendation(
            row,
            action="downgrade_database",
            action_label=f"Downgrade to {new_service}",
            recommended_instance_type=new_service,
            optimized_ratio=ratio,
            confidence=confidence,
            reason=reason,
        )

    return None


CLASSIFIERS = {
    "vm": _classify_vm,
    "storage": _classify_storage,
    "database": _classify_database,
}


def generate_recommendations(df: pd.DataFrame) -> list[Recommendation]:
    summary_df = build_resource_summary(df)
    recommendations: list[Recommendation] = []

    for row in summary_df.itertuples():
        classifier = CLASSIFIERS.get(row.resource_type)
        if classifier is None:
            continue
        recommendation = classifier(row)
        if recommendation is not None:
            recommendations.append(recommendation)

    recommendations.sort(key=lambda r: r.monthly_savings, reverse=True)
    return recommendations


def compute_optimization_summary(
    recommendations: list[Recommendation], total_resources_analyzed: int
) -> OptimizationSummary:
    total_current = sum(r.current_monthly_cost for r in recommendations)
    total_optimized = sum(r.optimized_monthly_cost for r in recommendations)
    total_savings = total_current - total_optimized

    by_action: dict[str, int] = {}
    for r in recommendations:
        by_action[r.action] = by_action.get(r.action, 0) + 1

    return OptimizationSummary(
        total_resources_analyzed=total_resources_analyzed,
        total_recommendations=len(recommendations),
        total_current_monthly_cost=round(total_current, 2),
        total_optimized_monthly_cost=round(total_optimized, 2),
        total_monthly_savings=round(total_savings, 2),
        total_annual_savings=round(total_savings * 12, 2),
        by_action=by_action,
    )
