from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

FEATURE_COLUMNS = [
    "day_index",
    "day_of_week",
    "lag_1",
    "lag_7",
    "rolling_mean_7",
    "rolling_mean_14",
]

HOLDOUT_DAYS = 14
MIN_HISTORY_FOR_FEATURES = 14


def build_daily_cost_series(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregates the raw usage dataframe into one total-cost-per-day series."""
    daily = (
        df.groupby(df["timestamp"].dt.normalize())["cost"]
        .sum()
        .reset_index()
        .rename(columns={"timestamp": "date"})
        .sort_values("date")
        .reset_index(drop=True)
    )
    return daily


def _add_features(daily: pd.DataFrame) -> pd.DataFrame:
    out = daily.copy()
    out["day_index"] = np.arange(len(out))
    out["day_of_week"] = out["date"].dt.dayofweek
    out["lag_1"] = out["cost"].shift(1)
    out["lag_7"] = out["cost"].shift(7)
    out["rolling_mean_7"] = out["cost"].shift(1).rolling(7).mean()
    out["rolling_mean_14"] = out["cost"].shift(1).rolling(14).mean()
    return out


def train_forecast_model(daily: pd.DataFrame) -> tuple[XGBRegressor, dict]:
    """Trains an XGBoost regressor to predict next-day total cost and
    evaluates it on a held-out tail of the series. Returns the model
    (refit on the full series) plus evaluation metrics."""
    if len(daily) < MIN_HISTORY_FOR_FEATURES + HOLDOUT_DAYS + 5:
        raise ValueError(
            f"Need at least {MIN_HISTORY_FOR_FEATURES + HOLDOUT_DAYS + 5} days of "
            f"history to train a forecast model, got {len(daily)}."
        )

    featured = _add_features(daily).dropna().reset_index(drop=True)

    split_idx = len(featured) - HOLDOUT_DAYS
    train_df = featured.iloc[:split_idx]
    test_df = featured.iloc[split_idx:]

    model = XGBRegressor(
        n_estimators=200,
        max_depth=3,
        learning_rate=0.08,
        subsample=0.9,
        colsample_bytree=0.9,
        random_state=42,
    )
    model.fit(train_df[FEATURE_COLUMNS], train_df["cost"])

    predictions = model.predict(test_df[FEATURE_COLUMNS])
    actual = test_df["cost"].to_numpy()

    mae = float(np.mean(np.abs(actual - predictions)))
    rmse = float(np.sqrt(np.mean((actual - predictions) ** 2)))
    mape = float(np.mean(np.abs((actual - predictions) / actual)) * 100)
    residual_std = float(np.std(actual - predictions))

    metrics = {
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "mape": round(mape, 2),
        "residual_std": round(residual_std, 2),
        "holdout_days": HOLDOUT_DAYS,
        "training_days": len(train_df),
    }

    # Refit on the entire available history so the production model uses
    # every known data point (the holdout above was only for evaluation).
    model.fit(featured[FEATURE_COLUMNS], featured["cost"])

    return model, metrics


def forecast_future(
    model: XGBRegressor,
    daily: pd.DataFrame,
    horizon: int,
    residual_std: float = 0.0,
) -> pd.DataFrame:
    """Recursively forecasts `horizon` days beyond the last known date,
    feeding each prediction back in as history for the next step's lag
    features."""
    history = daily[["date", "cost"]].copy()
    forecasts = []

    for step in range(horizon):
        featured = _add_features(history)
        last_row = featured.iloc[[-1]].copy()
        next_date = last_row["date"].iloc[0] + timedelta(days=1)

        next_features = pd.DataFrame(
            {
                "day_index": [len(history)],
                "day_of_week": [next_date.dayofweek],
                "lag_1": [history["cost"].iloc[-1]],
                "lag_7": [history["cost"].iloc[-7] if len(history) >= 7 else history["cost"].mean()],
                "rolling_mean_7": [history["cost"].tail(7).mean()],
                "rolling_mean_14": [history["cost"].tail(14).mean()],
            }
        )

        predicted_cost = float(model.predict(next_features[FEATURE_COLUMNS])[0])
        predicted_cost = max(predicted_cost, 0.0)

        # Widen the confidence band with the forecast horizon, since
        # recursive multi-step forecasts compound uncertainty.
        band_width = residual_std * (1 + 0.15 * step)

        forecasts.append(
            {
                "date": next_date,
                "cost": predicted_cost,
                "lower_bound": max(predicted_cost - band_width, 0.0),
                "upper_bound": predicted_cost + band_width,
            }
        )

        history = pd.concat(
            [history, pd.DataFrame({"date": [next_date], "cost": [predicted_cost]})],
            ignore_index=True,
        )

    return pd.DataFrame(forecasts)


def save_forecast_artifacts(model: XGBRegressor, path: Path) -> None:
    import joblib

    path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, path)


def load_forecast_model(path: Path) -> XGBRegressor:
    import joblib

    return joblib.load(path)
