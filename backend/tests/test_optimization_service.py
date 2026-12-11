import pandas as pd

from app.services import optimization_service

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
    # Idle VM: near-zero usage, always on -> should recommend "stop".
    rows += _rows("vm-idle", "Virtual Machines", "eastus", "vm", "D4s_v5", cpu=1.0, memory=2.0, requests=10, cost=15.8 * 24)
    # Underutilized VM -> should recommend rightsizing to a smaller tier.
    rows += _rows("vm-under", "Virtual Machines", "eastus", "vm", "D8s_v5", cpu=12.0, memory=18.0, requests=5000, cost=31.6 * 24)
    # Healthy VM -> no recommendation.
    rows += _rows("vm-healthy", "Virtual Machines", "eastus", "vm", "D4s_v5", cpu=55.0, memory=60.0, requests=20000, cost=15.8 * 24)
    # Smallest-tier underutilized VM -> no cheaper tier exists, no recommendation.
    rows += _rows("vm-smallest", "Virtual Machines", "eastus", "vm", "B1s", cpu=15.0, memory=20.0, requests=1000, cost=0.85 * 24)
    # Unused storage -> should recommend delete.
    rows += _rows("storage-unused", "Blob Storage", "eastus", "storage", "Premium_SSD", cpu=0.0, memory=0.0, requests=0, cost=12.8 * 100 / 30)
    # Low-activity storage -> should recommend downgrade.
    rows += _rows("storage-low", "Blob Storage", "eastus", "storage", "Premium_SSD", cpu=0.0, memory=0.0, requests=500, cost=12.8 * 100 / 30)
    # Idle database -> should recommend pause.
    rows += _rows("db-idle", "SQL Database", "eastus", "database", "SQL_Database_Premium", cpu=1.0, memory=1.0, requests=5, cost=22.6 * 24)

    return pd.DataFrame(rows)


def test_generate_recommendations_classifies_each_resource_correctly():
    df = _make_df()
    recs = optimization_service.generate_recommendations(df)
    by_id = {r.resource_id: r for r in recs}

    assert by_id["vm-idle"].action == "stop"
    assert by_id["vm-idle"].optimized_monthly_cost == 0.0

    assert by_id["vm-under"].action == "rightsize"
    assert by_id["vm-under"].recommended_instance_type == "D4s_v5"
    assert by_id["vm-under"].monthly_savings > 0

    assert "vm-healthy" not in by_id
    assert "vm-smallest" not in by_id

    assert by_id["storage-unused"].action == "delete"
    assert by_id["storage-low"].action == "downgrade_storage"
    assert by_id["storage-low"].recommended_instance_type == "Standard_SSD"

    assert by_id["db-idle"].action == "stop"


def test_recommendations_sorted_by_savings_descending():
    df = _make_df()
    recs = optimization_service.generate_recommendations(df)
    savings = [r.monthly_savings for r in recs]
    assert savings == sorted(savings, reverse=True)


def test_confidence_within_bounds():
    df = _make_df()
    recs = optimization_service.generate_recommendations(df)
    for r in recs:
        assert 50 <= r.confidence <= 98


def test_compute_optimization_summary_totals():
    df = _make_df()
    recs = optimization_service.generate_recommendations(df)
    summary = optimization_service.compute_optimization_summary(recs, total_resources_analyzed=7)

    assert summary.total_resources_analyzed == 7
    assert summary.total_recommendations == len(recs)
    expected_savings = sum(r.monthly_savings for r in recs)
    assert abs(summary.total_monthly_savings - expected_savings) < 0.01
    assert abs(summary.total_annual_savings - expected_savings * 12) < 0.1
    assert sum(summary.by_action.values()) == len(recs)
