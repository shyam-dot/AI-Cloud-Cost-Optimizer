import pandas as pd

from app.services import analytics_service

SAMPLE = pd.DataFrame(
    [
        {
            "timestamp": pd.Timestamp("2026-01-01"),
            "cloud_provider": "azure",
            "region": "centralindia",
            "service": "Virtual Machines",
            "resource_id": "vm-0001",
            "resource_type": "vm",
            "instance_type": "D2s_v5",
            "cpu_utilization": 10.0,
            "memory_utilization": 15.0,
            "cost": 100.0,
        },
        {
            "timestamp": pd.Timestamp("2026-01-02"),
            "cloud_provider": "azure",
            "region": "eastus",
            "service": "Blob Storage",
            "resource_id": "storage-0001",
            "resource_type": "storage",
            "instance_type": "Standard_SSD",
            "cpu_utilization": 0.0,
            "memory_utilization": 0.0,
            "cost": 50.0,
        },
    ]
)


def test_cost_trend_daily():
    points = analytics_service.compute_cost_trend(SAMPLE, "daily")
    assert len(points) == 2
    assert points[0].cost == 100.0
    assert points[1].cost == 50.0


def test_cost_trend_empty():
    assert analytics_service.compute_cost_trend(pd.DataFrame(), "daily") == []


def test_cost_breakdown_by_service():
    breakdown = analytics_service.compute_cost_breakdown(SAMPLE, "service")
    names = {item.name for item in breakdown}
    assert names == {"Virtual Machines", "Blob Storage"}
    total_pct = sum(item.percentage for item in breakdown)
    assert round(total_pct) == 100


def test_top_resources_sorted_by_cost():
    top = analytics_service.compute_top_resources(SAMPLE, limit=1)
    assert len(top) == 1
    assert top[0].resource_id == "vm-0001"
    assert top[0].total_cost == 100.0
