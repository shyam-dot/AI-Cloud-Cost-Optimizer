from pydantic import BaseModel


class ScenarioParam(BaseModel):
    name: str
    label: str
    type: str
    default: float
    min: float
    max: float


class ScenarioDefinition(BaseModel):
    id: str
    label: str
    description: str
    params: list[ScenarioParam]


class SimulationResult(BaseModel):
    scenario: str
    label: str
    description: str
    affected_resources: int
    current_monthly_cost: float
    optimized_monthly_cost: float
    monthly_savings: float
    annual_savings: float
    savings_pct: float
