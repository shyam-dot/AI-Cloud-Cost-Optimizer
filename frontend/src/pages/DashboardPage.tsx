import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, DollarSign, PiggyBank, TrendingUp } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";

import { ActionBadge } from "@/components/ActionBadge";
import { ApiErrorNotice } from "@/components/ApiErrorNotice";
import { CostBreakdownChart } from "@/components/charts/CostBreakdownChart";
import { CostTrendChart } from "@/components/charts/CostTrendChart";
import { ForecastChart } from "@/components/charts/ForecastChart";
import { ModelNotTrainedNotice } from "@/components/ModelNotTrainedNotice";
import { SeverityBadge } from "@/components/SeverityBadge";
import { StatCard } from "@/components/StatCard";
import { TopResourcesTable } from "@/components/TopResourcesTable";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Tabs, TabsList, TabsTrigger } from "@/components/ui/tabs";
import {
  type BreakdownDimension,
  fetchAnomalies,
  fetchCostBreakdown,
  fetchCostTrend,
  fetchDatasetSummary,
  fetchForecast,
  fetchModelMetrics,
  fetchRecommendations,
  fetchTopResources,
  getApiErrorMessage,
} from "@/lib/api";
import { formatCurrency, formatNumber } from "@/lib/format";

export function DashboardPage() {
  const [breakdownDimension, setBreakdownDimension] = useState<BreakdownDimension>("service");

  const summaryQuery = useQuery({
    queryKey: ["dataset-summary"],
    queryFn: fetchDatasetSummary,
  });

  const trendQuery = useQuery({
    queryKey: ["cost-trend", "daily"],
    queryFn: () => fetchCostTrend("daily"),
  });

  const breakdownQuery = useQuery({
    queryKey: ["cost-breakdown", breakdownDimension],
    queryFn: () => fetchCostBreakdown(breakdownDimension),
  });

  const topResourcesQuery = useQuery({
    queryKey: ["top-resources", 5],
    queryFn: () => fetchTopResources(5),
  });

  const forecastQuery = useQuery({
    queryKey: ["forecast", 30],
    queryFn: () => fetchForecast(30),
    retry: false,
  });

  const anomaliesQuery = useQuery({
    queryKey: ["anomalies", 5],
    queryFn: () => fetchAnomalies(5),
    retry: false,
  });

  const modelMetricsQuery = useQuery({
    queryKey: ["model-metrics"],
    queryFn: fetchModelMetrics,
  });

  const recommendationsQuery = useQuery({
    queryKey: ["recommendations", 5],
    queryFn: () => fetchRecommendations({ limit: 5 }),
    retry: false,
  });

  const isLoading = summaryQuery.isLoading;
  const forecastedNext30Days = forecastQuery.data?.points
    .filter((p) => p.actual_cost == null && p.forecast_cost != null)
    .reduce((sum, p) => sum + (p.forecast_cost ?? 0), 0);

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Dashboard</h1>
        <p className="text-sm text-muted-foreground">
          Live cost analytics, forecasting, anomaly detection and
          optimization recommendations computed from ingested usage data.
        </p>
      </div>

      {summaryQuery.isError && (
        <Card className="border-destructive/50">
          <CardContent className="pt-6 text-sm text-destructive">
            Could not reach the backend API. Make sure the FastAPI server is
            running on port 8020.
          </CardContent>
        </Card>
      )}

      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard
          icon={DollarSign}
          label="Total Ingested Cost"
          value={isLoading ? null : formatCurrency(summaryQuery.data?.total_cost ?? 0)}
        />
        <StatCard
          icon={TrendingUp}
          label="Forecasted Cost (30d)"
          value={
            forecastQuery.isLoading
              ? null
              : forecastQuery.isError
                ? "—"
                : formatCurrency(forecastedNext30Days ?? 0)
          }
        />
        <StatCard
          icon={AlertTriangle}
          label="Anomalies Detected"
          value={
            modelMetricsQuery.isLoading
              ? null
              : formatNumber(modelMetricsQuery.data?.anomaly?.anomalies_flagged ?? 0)
          }
        />
        <StatCard
          icon={PiggyBank}
          label="Potential Monthly Savings"
          value={
            recommendationsQuery.isLoading
              ? null
              : recommendationsQuery.isError
                ? "—"
                : formatCurrency(recommendationsQuery.data?.summary.total_monthly_savings ?? 0)
          }
        />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-base">Cost trend (daily)</CardTitle>
          </CardHeader>
          <CardContent>
            {trendQuery.isLoading ? (
              <div className="flex h-64 items-center justify-center text-sm text-muted-foreground">
                Loading...
              </div>
            ) : (
              <CostTrendChart data={trendQuery.data ?? []} />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="flex flex-row items-center justify-between space-y-0">
            <CardTitle className="text-base">
              Cost by {breakdownDimension === "service" ? "service" : "region"}
            </CardTitle>
            <Tabs
              value={breakdownDimension}
              onValueChange={(v) => setBreakdownDimension(v as BreakdownDimension)}
            >
              <TabsList>
                <TabsTrigger value="service">Service</TabsTrigger>
                <TabsTrigger value="region">Region</TabsTrigger>
              </TabsList>
            </Tabs>
          </CardHeader>
          <CardContent>
            {breakdownQuery.isLoading ? (
              <div className="flex h-64 items-center justify-center text-sm text-muted-foreground">
                Loading...
              </div>
            ) : (
              <CostBreakdownChart data={breakdownQuery.data ?? []} />
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardHeader>
            <CardTitle className="text-base">30-day cost forecast</CardTitle>
          </CardHeader>
          <CardContent>
            {forecastQuery.isLoading ? (
              <div className="flex h-72 items-center justify-center text-sm text-muted-foreground">
                Loading...
              </div>
            ) : forecastQuery.isError ? (
              <ModelNotTrainedNotice
                message={getApiErrorMessage(forecastQuery.error, "Forecast unavailable.")}
              />
            ) : (
              <ForecastChart points={forecastQuery.data?.points ?? []} />
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Recent anomalies</CardTitle>
          </CardHeader>
          <CardContent>
            {anomaliesQuery.isLoading ? (
              <div className="flex h-64 items-center justify-center text-sm text-muted-foreground">
                Loading...
              </div>
            ) : anomaliesQuery.isError ? (
              <ModelNotTrainedNotice
                message={getApiErrorMessage(anomaliesQuery.error, "Anomaly detection unavailable.")}
              />
            ) : anomaliesQuery.data?.length === 0 ? (
              <p className="py-8 text-center text-sm text-muted-foreground">
                No anomalies detected.
              </p>
            ) : (
              <ul className="flex flex-col gap-3">
                {anomaliesQuery.data?.map((a) => (
                  <li
                    key={`${a.resource_id}-${a.timestamp}`}
                    className="flex items-center justify-between gap-2 border-b border-border pb-3 last:border-0 last:pb-0"
                  >
                    <div className="min-w-0">
                      <div className="truncate text-sm font-medium">{a.resource_id}</div>
                      <div className="text-xs text-muted-foreground">
                        {a.timestamp} &middot; {formatCurrency(a.cost)}
                      </div>
                    </div>
                    <SeverityBadge severity={a.severity} />
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0">
          <CardTitle className="text-base">Top recommendations</CardTitle>
          <Link
            to="/recommendations"
            className="text-sm text-primary hover:underline"
          >
            View all
          </Link>
        </CardHeader>
        <CardContent>
          {recommendationsQuery.isLoading ? (
            <div className="flex h-40 items-center justify-center text-sm text-muted-foreground">
              Loading...
            </div>
          ) : recommendationsQuery.isError ? (
            <ApiErrorNotice
              title="Couldn't load recommendations"
              message={getApiErrorMessage(
                recommendationsQuery.error,
                "Could not reach the backend API. Make sure the FastAPI server is running on port 8020."
              )}
            />
          ) : recommendationsQuery.data?.recommendations.length === 0 ? (
            <p className="py-8 text-center text-sm text-muted-foreground">
              No recommendations — every resource is within a healthy utilization band.
            </p>
          ) : (
            <ul className="flex flex-col gap-3">
              {recommendationsQuery.data?.recommendations.map((r) => (
                <li
                  key={r.resource_id}
                  className="flex items-center justify-between gap-3 border-b border-border pb-3 last:border-0 last:pb-0"
                >
                  <div className="min-w-0">
                    <div className="flex items-center gap-2">
                      <span className="truncate text-sm font-medium">{r.resource_id}</span>
                      <ActionBadge action={r.action} />
                    </div>
                    <div className="text-xs text-muted-foreground">{r.reason}</div>
                  </div>
                  <div className="shrink-0 text-right text-sm font-medium text-status-good">
                    {formatCurrency(r.monthly_savings)}/mo
                  </div>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Most expensive resources</CardTitle>
        </CardHeader>
        <CardContent>
          {topResourcesQuery.isLoading ? (
            <div className="flex h-40 items-center justify-center text-sm text-muted-foreground">
              Loading...
            </div>
          ) : (
            <TopResourcesTable data={topResourcesQuery.data ?? []} />
          )}
        </CardContent>
      </Card>
    </div>
  );
}
