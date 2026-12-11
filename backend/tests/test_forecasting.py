import numpy as np
import pandas as pd

from app.ml import forecasting

RNG = np.random.default_rng(0)


def _make_daily_series(n_days: int = 40) -> pd.DataFrame:
    dates = pd.date_range("2026-01-01", periods=n_days, freq="D")
    trend = np.linspace(1000, 1300, n_days)
    noise = RNG.normal(0, 15, n_days)
    cost = trend + noise
    return pd.DataFrame({"date": dates, "cost": cost})


def test_train_forecast_model_returns_metrics():
    daily = _make_daily_series()
    model, metrics = forecasting.train_forecast_model(daily)

    assert set(metrics) == {
        "mae",
        "rmse",
        "mape",
        "residual_std",
        "holdout_days",
        "training_days",
    }
    assert metrics["holdout_days"] == forecasting.HOLDOUT_DAYS
    assert metrics["mape"] < 50  # sane upper bound for a near-linear synthetic trend


def test_forecast_future_extends_dates_and_is_non_negative():
    daily = _make_daily_series()
    model, metrics = forecasting.train_forecast_model(daily)

    future = forecasting.forecast_future(model, daily, horizon=10, residual_std=metrics["residual_std"])

    assert len(future) == 10
    assert (future["date"] > daily["date"].max()).all()
    assert (future["cost"] >= 0).all()
    assert (future["upper_bound"] >= future["lower_bound"]).all()


def test_train_forecast_model_rejects_too_little_history():
    daily = _make_daily_series(n_days=10)
    try:
        forecasting.train_forecast_model(daily)
        assert False, "expected ValueError for insufficient history"
    except ValueError:
        pass
