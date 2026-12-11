from fastapi import APIRouter, Query

from app.schemas.optimization import RecommendationsResponse
from app.services import optimization_service
from app.services.data_processing import load_usage_dataframe

router = APIRouter(prefix="/recommendations", tags=["recommendations"])


@router.get("", response_model=RecommendationsResponse)
def get_recommendations(
    action: str | None = Query(None, description="Filter by action, e.g. 'stop', 'rightsize'"),
    limit: int = Query(100, ge=1, le=1000),
):
    df = load_usage_dataframe()
    recommendations = optimization_service.generate_recommendations(df)

    summary = optimization_service.compute_optimization_summary(
        recommendations, total_resources_analyzed=df["resource_id"].nunique() if not df.empty else 0
    )

    if action:
        recommendations = [r for r in recommendations if r.action == action]

    return RecommendationsResponse(summary=summary, recommendations=recommendations[:limit])
