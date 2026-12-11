import numpy as np
import pandas as pd

from app.ml import anomaly_detection

RNG = np.random.default_rng(1)


def _make_usage_df() -> pd.DataFrame:
    rows = []
    for resource_id in [f"vm-{i:02d}" for i in range(10)]:
        for day in range(30):
            cost = float(RNG.normal(100, 5))
            rows.append(
                {
                    "resource_id": resource_id,
                    "timestamp": pd.Timestamp("2026-01-01") + pd.Timedelta(days=day),
                    "service": "Virtual Machines",
                    "region": "eastus",
                    "instance_type": "D2s_v5",
                    "cpu_utilization": float(RNG.normal(50, 5)),
                    "memory_utilization": float(RNG.normal(50, 5)),
                    "network_out": float(RNG.normal(20, 3)),
                    "request_count": int(RNG.normal(1000, 50)),
                    "cost": cost,
                }
            )

    df = pd.DataFrame(rows)
    # Inject one obvious spike on a single resource-day.
    spike_idx = df[(df["resource_id"] == "vm-00")].index[15]
    df.loc[spike_idx, "cost"] = 900.0
    df.loc[spike_idx, "cpu_utilization"] = 99.0
    df.loc[spike_idx, "network_out"] = 400.0
    return df


def test_build_features_zscores_within_resource_group():
    df = _make_usage_df()
    featured = anomaly_detection.build_features(df)
    for col in anomaly_detection.RAW_FEATURES:
        assert f"z_{col}" in featured.columns

    per_resource_mean = featured.groupby("resource_id")["z_cost"].mean()
    assert (per_resource_mean.abs() < 1e-6).all()


def test_detect_anomalies_flags_injected_spike():
    df = _make_usage_df()
    model, metrics = anomaly_detection.train_anomaly_model(df)

    assert metrics["total_records"] == len(df)
    assert metrics["anomalies_flagged"] > 0

    anomalies = anomaly_detection.detect_anomalies(model, df)
    assert (anomalies["cost"] == 900.0).any()

    spike_row = anomalies[anomalies["cost"] == 900.0].iloc[0]
    assert spike_row["severity"] in {"critical", "serious", "warning"}
    assert spike_row["deviation_pct"] > 0
