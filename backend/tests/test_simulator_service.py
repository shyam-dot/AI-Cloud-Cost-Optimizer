import pandas as pd
import pytest

from app.services import simulator_service

COMMON = {"network_in": 5.0, "network_out": 5.0, "storage_used": 100.0, "running_hours": 24.0}


def _rows(resource_id, service, region, resource_type, instance_type, cpu, memory, requests, cost, days=30):
    return [
        {
            "timestamp": pd.Timestamp("2026-01-01") + pd.Timedelta(days=d),
            "cloud_provider": "azure",
            "region": region,
            "service": service,
            "resource_id": resource_id,
            "resource_type": resource_type,
            "instance_type": instance_type,
            "cpu_utilization": cpu,
            "memory_utilization": memory,
            "request_count": requests,
            "cost": cost,
            **COMMON,
        }
        for d in range(days)
    ]


def _make_df():
    rows = []
    # Healthy VM, unaffected by anything.
    rows += _rows("vm-healthy", "Virtual Machines", "eastus", "vm", "D4s_v5", cpu=55.0, memory=60.0, requests=20000, cost=15.8 * 24)
    # Idle VM -> stop candidate.
    rows += _rows("vm-idle", "Virtual Machines", "eastus", "vm", "D4s_v5", cpu=1.0, memory=2.0, requests=10, cost=15.8 * 24)
    # Two underutilized VMs -> rightsize candidates.
    rows += _rows("vm-under-1", "Virtual Machines", "eastus", "vm", "D8s_v5", cpu=12.0, memory=18.0, requests=5000, cost=31.6 * 24)
    rows += _rows("vm-under-2", "Virtual Machines", "eastus", "vm", "D8s_v5", cpu=14.0, memory=19.0, requests=5000, cost=31.6 * 24)
    # Unused storage -> delete candidate.
    rows += _rows("storage-unused", "Blob Storage", "eastus", "storage", "Premium_SSD", cpu=0.0, memory=0.0, requests=0, cost=12.8 * 100 / 30)

    return pd.DataFrame(rows)


def test_list_scenarios_returns_all_four():
    scenarios = simulator_service.list_scenarios()
    ids = {s.id for s in scenarios}
    assert ids == {"reduce_vm_capacity", "remove_idle", "downsize_vms", "apply_all_recommendations"}


def test_reduce_vm_capacity_scales_with_percent():
    df = _make_df()
    result_20 = simulator_service.simulate_reduce_vm_capacity(df, percent=20)
    result_40 = simulator_service.simulate_reduce_vm_capacity(df, percent=40)

    assert result_20.affected_resources == 4  # all 4 vm rows, not storage
    assert result_20.current_monthly_cost == result_40.current_monthly_cost
    assert result_40.monthly_savings == pytest.approx(result_20.monthly_savings * 2, rel=1e-6)
    assert result_20.optimized_monthly_cost < result_20.current_monthly_cost
    assert result_20.annual_savings == pytest.approx(result_20.monthly_savings * 12, rel=1e-6)


def test_remove_idle_matches_stop_and_delete_recommendations():
    df = _make_df()
    result = simulator_service.simulate_remove_idle(df)
    # vm-idle (stop) + storage-unused (delete) = 2 resources.
    assert result.affected_resources == 2
    assert result.monthly_savings > 0


def test_downsize_vms_caps_at_available_rightsize_candidates():
    df = _make_df()
    result = simulator_service.simulate_downsize_vms(df, count=10)
    # only 2 underutilized VMs exist as rightsize candidates.
    assert result.affected_resources == 2

    result_capped = simulator_service.simulate_downsize_vms(df, count=1)
    assert result_capped.affected_resources == 1
    assert result_capped.monthly_savings < result.monthly_savings


def test_apply_all_recommendations_equals_full_optimization_summary():
    df = _make_df()
    result = simulator_service.simulate_apply_all_recommendations(df)

    from app.services import optimization_service

    recs = optimization_service.generate_recommendations(df)
    expected_savings = sum(r.monthly_savings for r in recs)

    assert result.affected_resources == len(recs)
    assert result.monthly_savings == pytest.approx(expected_savings, rel=1e-6)


def test_run_scenario_dispatches_correctly():
    df = _make_df()
    result = simulator_service.run_scenario("reduce_vm_capacity", df, {"percent": 25})
    assert result.scenario == "reduce_vm_capacity"

    with pytest.raises(simulator_service.UnknownScenarioError):
        simulator_service.run_scenario("not-a-real-scenario", df, {})


def test_savings_pct_is_consistent_with_costs():
    df = _make_df()
    result = simulator_service.simulate_remove_idle(df)
    expected_pct = result.monthly_savings / result.current_monthly_cost * 100
    assert result.savings_pct == pytest.approx(round(expected_pct, 1), abs=0.05)
