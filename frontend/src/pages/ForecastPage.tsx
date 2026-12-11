import { useQuery } from "@tanstack/react-query";
import { Activity, Gauge, Percent, Target } from "lucide-react";
import { useState } from "react";

import { ForecastChart } from "@/components/charts/ForecastChart";
import { ModelNotTrainedNotice } from "@/components/ModelNotTrainedNotice";
import { StatCard } from "@/components/StatCard";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { fetchForecast, getApiErrorMessage } from "@/lib/api";
import { formatCurrency } from "@/lib/format";

const HORIZON_OPTIONS = [7, 14, 30, 60];

export function ForecastPage() {
  const [horizon, setHorizon] = useState(14);

  const forecastQuery = useQuery({
    queryKey: ["forecast", horizon],
    queryFn: () => fetchForecast(horizon),
    retry: false,
  });

  const metrics = forecastQuery.data?.metrics;

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Forecast</h1>
        <p className="text-sm text-muted-foreground">
          XGBoost regression over daily total cost, trained on historical
          usage and evaluated on a held-out tail of the series.
        </p>
      </div>

      <div className="flex items-center gap-3">
        <Select value={String(horizon)} onValueChange={(v) => setHorizon(Number(v))}>
          <SelectTrigger className="w-44">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {HORIZON_OPTIONS.map((h) => (
              <SelectItem key={h} value={String(h)}>
                {h}-day horizon
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      {forecastQuery.isError ? (
        <ModelNotTrainedNotice
          message={getApiErrorMessage(
            forecastQuery.error,
            "Train the forecasting model to see cost projections here."
          )}
        />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              icon={Target}
              label="MAE (holdout)"
              value={metrics ? formatCurrency(metrics.mae) : null}
            />
            <StatCard
              icon={Activity}
              label="RMSE (holdout)"
              value={metrics ? formatCurrency(metrics.rmse) : null}
            />
            <StatCard
              icon={Percent}
              label="MAPE (holdout)"
              value={metrics ? `${metrics.mape}%` : null}
            />
            <StatCard
              icon={Gauge}
              label="Training days used"
              value={metrics ? String(metrics.training_days) : null}
            />
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">
                Actual vs. forecasted cost ({horizon}-day horizon)
              </CardTitle>
            </CardHeader>
            <CardContent>
              {forecastQuery.isLoading ? (
                <div className="flex h-80 items-center justify-center text-sm text-muted-foreground">
                  Loading...
                </div>
              ) : (
                <ForecastChart points={forecastQuery.data?.points ?? []} />
              )}
            </CardContent>
          </Card>

          <p className="text-xs text-muted-foreground">
            The shaded band is a residual-based confidence interval derived
            from holdout error (&plusmn;{metrics ? formatCurrency(metrics.residual_std) : "…"}
            {" "}at the 1-day horizon, widening for each additional day of
            recursive forecasting).
          </p>
        </>
      )}
    </div>
  );
}
