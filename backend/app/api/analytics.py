from typing import Literal

from fastapi import APIRouter, Query

from app.schemas.analytics import CostBreakdownItem, CostTrendPoint, TopResourceItem
from app.services import analytics_service
from app.services.data_processing import load_usage_dataframe

router = APIRouter(prefix="/analytics", tags=["analytics"])


@router.get("/trend", response_model=list[CostTrendPoint])
def cost_trend(granularity: Literal["daily", "weekly", "monthly"] = "daily"):
    df = load_usage_dataframe()
    return analytics_service.compute_cost_trend(df, granularity)


@router.get("/breakdown", response_model=list[CostBreakdownItem])
def cost_breakdown(
    dimension: Literal["service", "region", "resource_type", "cloud_provider", "instance_type"] = "service",
):
    df = load_usage_dataframe()
    return analytics_service.compute_cost_breakdown(df, dimension)


@router.get("/top-resources", response_model=list[TopResourceItem])
def top_resources(limit: int = Query(10, ge=1, le=100)):
    df = load_usage_dataframe()
    return analytics_service.compute_top_resources(df, limit)
