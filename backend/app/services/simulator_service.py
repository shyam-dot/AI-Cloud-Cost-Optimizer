import pandas as pd

from app.schemas.simulator import ScenarioDefinition, ScenarioParam, SimulationResult
from app.services import optimization_service

SCENARIOS: list[ScenarioDefinition] = [
    ScenarioDefinition(
        id="reduce_vm_capacity",
        label="Reduce VM capacity",
        description="Reduce compute capacity (and cost) by a percentage across every VM resource.",
        params=[
            ScenarioParam(name="percent", label="Reduction %", type="number", default=20, min=5, max=50)
        ],
    ),
    ScenarioDefinition(
        id="remove_idle",
        label="Remove idle resources",
        description="Stop or delete every resource the optimization engine flagged as idle.",
        params=[],
    ),
    ScenarioDefinition(
        id="downsize_vms",
        label="Downsize N VMs",
        description="Rightsize the N VMs with the largest potential savings to a smaller instance tier.",
        params=[
            ScenarioParam(name="count", label="Number of VMs", type="number", default=5, min=1, max=50)
        ],
    ),
    ScenarioDefinition(
        id="apply_all_recommendations",
        label="Apply all recommendations",
        description="Apply every recommendation from the optimization engine at once.",
        params=[],
    ),
]

SCENARIOS_BY_ID = {s.id: s for s in SCENARIOS}


def list_scenarios() -> list[ScenarioDefinition]:
    return SCENARIOS


def get_fleet_monthly_cost(summary_df: pd.DataFrame) -> float:
    return float((summary_df["avg_daily_cost"] * optimization_service.DAYS_PER_MONTH).sum())


def _result(
    scenario_id: str,
    *,
    fleet_current_monthly_cost: float,
    monthly_savings: float,
    affected_resources: int,
) -> SimulationResult:
    definition = SCENARIOS_BY_ID[scenario_id]
    optimized = fleet_current_monthly_cost - monthly_savings
    savings_pct = (monthly_savings / fleet_current_monthly_cost * 100) if fleet_current_monthly_cost else 0.0

    return SimulationResult(
        scenario=scenario_id,
        label=definition.label,
        description=definition.description,
        affected_resources=affected_resources,
        current_monthly_cost=round(fleet_current_monthly_cost, 2),
        optimized_monthly_cost=round(optimized, 2),
        monthly_savings=round(monthly_savings, 2),
        annual_savings=round(monthly_savings * 12, 2),
        savings_pct=round(savings_pct, 1),
    )


def simulate_reduce_vm_capacity(df: pd.DataFrame, percent: float) -> SimulationResult:
    summary_df = optimization_service.build_resource_summary(df)
    fleet_current = get_fleet_monthly_cost(summary_df)

    vm_rows = summary_df[summary_df["resource_type"] == "vm"]
    vm_monthly_cost = vm_rows["avg_daily_cost"] * optimization_service.DAYS_PER_MONTH
    savings = float(vm_monthly_cost.sum()) * (percent / 100)

    return _result(
        "reduce_vm_capacity",
        fleet_current_monthly_cost=fleet_current,
        monthly_savings=savings,
        affected_resources=int(len(vm_rows)),
    )


def simulate_remove_idle(df: pd.DataFrame) -> SimulationResult:
    summary_df = optimization_service.build_resource_summary(df)
    fleet_current = get_fleet_monthly_cost(summary_df)

    recommendations = optimization_service.generate_recommendations(df)
    idle_recs = [r for r in recommendations if r.action in ("stop", "delete")]
    savings = sum(r.monthly_savings for r in idle_recs)

    return _result(
        "remove_idle",
        fleet_current_monthly_cost=fleet_current,
        monthly_savings=savings,
        affected_resources=len(idle_recs),
    )


def simulate_downsize_vms(df: pd.DataFrame, count: int) -> SimulationResult:
    summary_df = optimization_service.build_resource_summary(df)
    fleet_current = get_fleet_monthly_cost(summary_df)

    recommendations = optimization_service.generate_recommendations(df)
    rightsize_recs = [r for r in recommendations if r.action == "rightsize"][:count]
    savings = sum(r.monthly_savings for r in rightsize_recs)

    return _result(
        "downsize_vms",
        fleet_current_monthly_cost=fleet_current,
        monthly_savings=savings,
        affected_resources=len(rightsize_recs),
    )


def simulate_apply_all_recommendations(df: pd.DataFrame) -> SimulationResult:
    summary_df = optimization_service.build_resource_summary(df)
    fleet_current = get_fleet_monthly_cost(summary_df)

    recommendations = optimization_service.generate_recommendations(df)
    savings = sum(r.monthly_savings for r in recommendations)

    return _result(
        "apply_all_recommendations",
        fleet_current_monthly_cost=fleet_current,
        monthly_savings=savings,
        affected_resources=len(recommendations),
    )


class UnknownScenarioError(ValueError):
    pass


def run_scenario(scenario_id: str, df: pd.DataFrame, params: dict) -> SimulationResult:
    if scenario_id == "reduce_vm_capacity":
        return simulate_reduce_vm_capacity(df, percent=float(params.get("percent", 20)))
    if scenario_id == "remove_idle":
        return simulate_remove_idle(df)
    if scenario_id == "downsize_vms":
        return simulate_downsize_vms(df, count=int(params.get("count", 5)))
    if scenario_id == "apply_all_recommendations":
        return simulate_apply_all_recommendations(df)
    raise UnknownScenarioError(f"Unknown scenario '{scenario_id}'.")
