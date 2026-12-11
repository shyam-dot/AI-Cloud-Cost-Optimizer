from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest

RAW_FEATURES = [
    "cpu_utilization",
    "memory_utilization",
    "network_out",
    "request_count",
    "cost",
]

CONTAMINATION = 0.01
SEVERITY_THRESHOLDS = {"critical": 4.0, "serious": 2.5}


def _zscore(series: pd.Series) -> pd.Series:
    std = series.std()
    if not std or np.isnan(std):
        return pd.Series(np.zeros(len(series)), index=series.index)
    return (series - series.mean()) / std


def build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Z-scores each numeric feature within its own resource_id group, so
    the model compares each resource against its own baseline rather than
    being dominated by absolute cost differences between resource types."""
    out = df.copy()
    grouped = out.groupby("resource_id")
    for col in RAW_FEATURES:
        out[f"z_{col}"] = grouped[col].transform(_zscore)
    return out


def train_anomaly_model(df: pd.DataFrame) -> tuple[IsolationForest, dict]:
    featured = build_features(df)
    feature_cols = [f"z_{col}" for col in RAW_FEATURES]

    model = IsolationForest(
        n_estimators=200,
        contamination=CONTAMINATION,
        random_state=42,
    )
    model.fit(featured[feature_cols])

    labels = model.predict(featured[feature_cols])
    metrics = {
        "contamination": CONTAMINATION,
        "total_records": len(featured),
        "anomalies_flagged": int((labels == -1).sum()),
    }
    return model, metrics


def detect_anomalies(model: IsolationForest, df: pd.DataFrame) -> pd.DataFrame:
    featured = build_features(df)
    feature_cols = [f"z_{col}" for col in RAW_FEATURES]

    featured["anomaly_label"] = model.predict(featured[feature_cols])
    featured["anomaly_score"] = model.decision_function(featured[feature_cols])

    anomalies = featured[featured["anomaly_label"] == -1].copy()

    baseline = df.groupby("resource_id")["cost"].mean().rename("expected_cost")
    anomalies = anomalies.join(baseline, on="resource_id")
    anomalies["deviation_pct"] = (
        (anomalies["cost"] - anomalies["expected_cost"]) / anomalies["expected_cost"].replace(0, np.nan)
    ) * 100
    anomalies["deviation_pct"] = anomalies["deviation_pct"].fillna(0.0)

    def severity(z_cost: float) -> str:
        if z_cost >= SEVERITY_THRESHOLDS["critical"]:
            return "critical"
        if z_cost >= SEVERITY_THRESHOLDS["serious"]:
            return "serious"
        return "warning"

    anomalies["severity"] = anomalies["z_cost"].apply(severity)
    anomalies = anomalies.sort_values("anomaly_score", ascending=True)
    return anomalies


def save_anomaly_artifacts(model: IsolationForest, path: Path) -> None:
    import joblib

    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)


def load_anomaly_model(path: Path) -> IsolationForest:
    import joblib

    return joblib.load(path)
