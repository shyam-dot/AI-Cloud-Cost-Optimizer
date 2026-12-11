"""
Generates a synthetic cloud billing/usage dataset with realistic behavior
patterns: normal usage, underutilized resources, idle resources, cost
growth trends and abnormal cost spikes.

Output: data/cloud_usage_dataset.csv (~10,000+ rows)
"""
import json
import uuid
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
PRICING_PATH = DATA_DIR / "pricing.json"
OUTPUT_PATH = DATA_DIR / "cloud_usage_dataset.csv"

RNG = np.random.default_rng(42)

NUM_RESOURCES = 160
DAYS = 90
SERVICES = ["Virtual Machines", "Blob Storage", "SQL Database", "App Service", "Cosmos DB"]
RESOURCE_TYPE_BY_SERVICE = {
    "Virtual Machines": "vm",
    "Blob Storage": "storage",
    "SQL Database": "database",
    "App Service": "vm",
    "Cosmos DB": "database",
}

# Behavior profile distribution
PROFILES = ["normal", "underutilized", "idle", "cost_increasing", "spike_anomaly"]
PROFILE_WEIGHTS = [0.55, 0.17, 0.10, 0.10, 0.08]


def load_pricing():
    with open(PRICING_PATH) as f:
        return json.load(f)


def pick_compute_instance(pricing, category=None):
    options = pricing["compute"]
    if category:
        options = [o for o in options if o["category"] == category]
    idx = RNG.integers(0, len(options))
    return options[idx]


def build_resources(pricing):
    """Create a static roster of resources, each with a fixed profile,
    service, region and instance type for the whole time window."""
    resources = []
    regions = pricing["regions"]
    for i in range(NUM_RESOURCES):
        service = RNG.choice(SERVICES, p=[0.45, 0.20, 0.15, 0.12, 0.08])
        resource_type = RESOURCE_TYPE_BY_SERVICE[service]
        profile = RNG.choice(PROFILES, p=PROFILE_WEIGHTS)
        region = RNG.choice(regions)

        instance_type = None
        if resource_type == "vm":
            category = RNG.choice(
                ["burstable", "general_purpose", "memory_optimized", "compute_optimized"],
                p=[0.3, 0.4, 0.2, 0.1],
            )
            instance_type = pick_compute_instance(pricing, category)["instance_type"]
        elif resource_type == "storage":
            instance_type = RNG.choice(
                ["Standard_HDD", "Standard_SSD", "Premium_SSD", "Blob_Hot", "Blob_Cool"]
            )
        else:
            instance_type = RNG.choice(
                ["SQL_Database_Basic", "SQL_Database_Standard", "SQL_Database_Premium", "CosmosDB_RU"]
            )

        resources.append(
            {
                "resource_id": f"{resource_type}-{i:04d}-{uuid.uuid4().hex[:6]}",
                "resource_type": resource_type,
                "service": service,
                "region": region,
                "instance_type": instance_type,
                "profile": profile,
                # per-resource baseline noise seeds so each resource is distinct
                "base_cpu": RNG.uniform(30, 70),
                "base_mem": RNG.uniform(30, 70),
                "storage_gb": RNG.uniform(50, 2000),
            }
        )
    return resources


def compute_hourly_rate(pricing, resource_type, instance_type, region):
    multiplier = pricing["region_multiplier"].get(region, 1.0)
    if resource_type == "vm":
        row = next(c for c in pricing["compute"] if c["instance_type"] == instance_type)
        return row["hourly_rate"] * multiplier, "hour"
    if resource_type == "storage":
        row = next(s for s in pricing["storage"] if s["storage_type"] == instance_type)
        return row["rate"] * multiplier, "GB-month"
    row = next(d for d in pricing["database"] if d["service"] == instance_type)
    return row["rate"] * multiplier, row["unit"]


def simulate_day(resource, day_index, pricing):
    profile = resource["profile"]
    cpu_base = resource["base_cpu"]
    mem_base = resource["base_mem"]

    running_hours = 24.0
    network_in = RNG.uniform(1, 50)
    network_out = RNG.uniform(1, 80)
    request_count = int(RNG.uniform(1000, 50000))

    if profile == "normal":
        cpu = np.clip(cpu_base + RNG.normal(0, 5), 5, 95)
        mem = np.clip(mem_base + RNG.normal(0, 5), 5, 95)

    elif profile == "underutilized":
        cpu = np.clip(RNG.uniform(5, 25), 1, 100)
        mem = np.clip(RNG.uniform(10, 30), 1, 100)
        request_count = int(request_count * 0.3)

    elif profile == "idle":
        cpu = np.clip(RNG.uniform(0, 5), 0, 100)
        mem = np.clip(RNG.uniform(1, 8), 0, 100)
        network_in *= 0.05
        network_out *= 0.05
        request_count = int(RNG.uniform(0, 200))
        # idle resources are sometimes not running at all
        running_hours = RNG.choice([24.0, 0.0], p=[0.9, 0.1])

    elif profile == "cost_increasing":
        growth = day_index / DAYS  # 0 -> 1 over the window
        cpu = np.clip(cpu_base * (0.6 + 0.8 * growth) + RNG.normal(0, 4), 5, 98)
        mem = np.clip(mem_base * (0.6 + 0.8 * growth) + RNG.normal(0, 4), 5, 98)
        request_count = int(request_count * (0.5 + growth))
        network_out *= (0.5 + growth)

    elif profile == "spike_anomaly":
        cpu = np.clip(cpu_base + RNG.normal(0, 5), 5, 95)
        mem = np.clip(mem_base + RNG.normal(0, 5), 5, 95)
        # rare spike days
        if RNG.random() < 0.04:
            cpu = np.clip(cpu * RNG.uniform(2.5, 4), 0, 100)
            mem = np.clip(mem * RNG.uniform(2, 3), 0, 100)
            network_out *= RNG.uniform(5, 15)
            request_count = int(request_count * RNG.uniform(5, 20))

    else:
        cpu, mem = cpu_base, mem_base

    hourly_rate, _unit = compute_hourly_rate(
        pricing, resource["resource_type"], resource["instance_type"], resource["region"]
    )

    if resource["resource_type"] == "vm":
        cost = hourly_rate * running_hours
    elif resource["resource_type"] == "storage":
        cost = hourly_rate * resource["storage_gb"] / 30.0  # daily share of GB-month rate
    else:
        cost = hourly_rate * running_hours

    # network egress cost add-on
    egress_rate = pricing["network"][0]["rate"]
    cost += network_out * egress_rate * 0.01  # scaled down so it doesn't dominate

    # spike anomaly cost multiplier applied directly too
    if profile == "spike_anomaly" and cpu > cpu_base * 2:
        cost *= RNG.uniform(3, 6)

    return {
        "cpu_utilization": round(float(cpu), 2),
        "memory_utilization": round(float(mem), 2),
        "network_in": round(float(network_in), 2),
        "network_out": round(float(network_out), 2),
        "storage_used": round(float(resource["storage_gb"]), 2),
        "running_hours": round(float(running_hours), 2),
        "request_count": int(request_count),
        "cost": round(float(cost), 2),
    }


def generate():
    pricing = load_pricing()
    resources = build_resources(pricing)

    start_date = pd.Timestamp.utcnow().normalize() - pd.Timedelta(days=DAYS)
    rows = []
    for day_index in range(DAYS):
        timestamp = start_date + pd.Timedelta(days=day_index)
        for resource in resources:
            metrics = simulate_day(resource, day_index, pricing)
            rows.append(
                {
                    "timestamp": timestamp.strftime("%Y-%m-%d"),
                    "cloud_provider": "azure",
                    "region": resource["region"],
                    "service": resource["service"],
                    "resource_id": resource["resource_id"],
                    "resource_type": resource["resource_type"],
                    "instance_type": resource["instance_type"],
                    **metrics,
                }
            )

    df = pd.DataFrame(rows)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUTPUT_PATH, index=False)
    print(f"Generated {len(df)} rows -> {OUTPUT_PATH}")
    print(df.groupby("service")["cost"].agg(["count", "mean", "sum"]))


if __name__ == "__main__":
    generate()
