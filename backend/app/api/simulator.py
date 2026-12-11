from fastapi import APIRouter, HTTPException, Query

from app.schemas.simulator import ScenarioDefinition, SimulationResult
from app.services import simulator_service
from app.services.data_processing import load_usage_dataframe

router = APIRouter(prefix="/simulator", tags=["simulator"])


@router.get("/scenarios", response_model=list[ScenarioDefinition])
def get_scenarios():
    return simulator_service.list_scenarios()


@router.get("/run", response_model=SimulationResult)
def run_simulation(
    scenario: str = Query(..., description="Scenario id, see /simulator/scenarios"),
    percent: float | None = Query(None, ge=1, le=100),
    count: int | None = Query(None, ge=1, le=500),
):
    df = load_usage_dataframe()
    if df.empty:
        raise HTTPException(status_code=503, detail="No usage data available. Seed the database first.")

    params = {}
    if percent is not None:
        params["percent"] = percent
    if count is not None:
        params["count"] = count

    try:
        return simulator_service.run_scenario(scenario, df, params)
    except simulator_service.UnknownScenarioError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
