from pydantic import BaseModel


class Recommendation(BaseModel):
    resource_id: str
    service: str
    region: str
    resource_type: str
    current_instance_type: str
    recommended_instance_type: str | None
    action: str
    action_label: str
    cpu_utilization: float
    memory_utilization: float
    avg_daily_requests: float
    current_monthly_cost: float
    optimized_monthly_cost: float
    monthly_savings: float
    annual_savings: float
    savings_pct: float
    confidence: int
    reason: str


class OptimizationSummary(BaseModel):
    total_resources_analyzed: int
    total_recommendations: int
    total_current_monthly_cost: float
    total_optimized_monthly_cost: float
    total_monthly_savings: float
    total_annual_savings: float
    by_action: dict[str, int]


class RecommendationsResponse(BaseModel):
    summary: OptimizationSummary
    recommendations: list[Recommendation]
