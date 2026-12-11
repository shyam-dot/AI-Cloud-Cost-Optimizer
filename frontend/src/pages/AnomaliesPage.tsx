import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, ShieldAlert, ShieldCheck } from "lucide-react";
import { useMemo } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { AnomaliesTable } from "@/components/AnomaliesTable";
import { ModelNotTrainedNotice } from "@/components/ModelNotTrainedNotice";
import { StatCard } from "@/components/StatCard";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fetchAnomalies, fetchModelMetrics, getApiErrorMessage } from "@/lib/api";
import { formatNumber } from "@/lib/format";

export function AnomaliesPage() {
  const anomaliesQuery = useQuery({
    queryKey: ["anomalies", 100],
    queryFn: () => fetchAnomalies(100),
    retry: false,
  });

  const modelMetricsQuery = useQuery({
    queryKey: ["model-metrics"],
    queryFn: fetchModelMetrics,
  });

  const byDay = useMemo(() => {
    if (!anomaliesQuery.data) return [];
    const counts = new Map<string, number>();
    for (const a of anomaliesQuery.data) {
      counts.set(a.timestamp, (counts.get(a.timestamp) ?? 0) + 1);
    }
    return Array.from(counts.entries())
      .map(([date, count]) => ({ date, count }))
      .sort((a, b) => a.date.localeCompare(b.date));
  }, [anomaliesQuery.data]);

  const criticalCount =
    anomaliesQuery.data?.filter((a) => a.severity === "critical").length ?? 0;

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Anomalies</h1>
        <p className="text-sm text-muted-foreground">
          Isolation Forest flags resource-days whose cost, CPU, memory,
          network or request volume deviates sharply from that resource's own
          baseline.
        </p>
      </div>

      {anomaliesQuery.isError ? (
        <ModelNotTrainedNotice
          message={getApiErrorMessage(
            anomaliesQuery.error,
            "Train the anomaly detection model to see flagged events here."
          )}
        />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <StatCard
              icon={AlertTriangle}
              label="Anomalies flagged (model)"
              value={
                modelMetricsQuery.isLoading
                  ? null
                  : formatNumber(modelMetricsQuery.data?.anomaly?.anomalies_flagged ?? 0)
              }
            />
            <StatCard
              icon={ShieldAlert}
              label="Critical (shown)"
              value={anomaliesQuery.isLoading ? null : formatNumber(criticalCount)}
            />
            <StatCard
              icon={ShieldCheck}
              label="Contamination rate"
              value={
                modelMetricsQuery.isLoading
                  ? null
                  : `${((modelMetricsQuery.data?.anomaly?.contamination ?? 0) * 100).toFixed(1)}%`
              }
            />
          </div>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Anomalies over time</CardTitle>
            </CardHeader>
            <CardContent>
              {anomaliesQuery.isLoading ? (
                <div className="flex h-56 items-center justify-center text-sm text-muted-foreground">
                  Loading...
                </div>
              ) : byDay.length === 0 ? (
                <p className="py-8 text-center text-sm text-muted-foreground">
                  No anomalies detected.
                </p>
              ) : (
                <ResponsiveContainer width="100%" height={220}>
                  <BarChart data={byDay} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                    <CartesianGrid vertical={false} stroke="var(--chart-grid)" />
                    <XAxis
                      dataKey="date"
                      tick={{ fill: "var(--chart-ink-muted)", fontSize: 11 }}
                      axisLine={{ stroke: "var(--chart-axis)" }}
                      tickLine={false}
                      minTickGap={24}
                    />
                    <YAxis
                      allowDecimals={false}
                      tick={{ fill: "var(--chart-ink-muted)", fontSize: 12 }}
                      axisLine={false}
                      tickLine={false}
                      width={32}
                    />
                    <Tooltip
                      cursor={{ fill: "var(--muted)" }}
                      contentStyle={{
                        background: "var(--popover)",
                        border: "1px solid var(--border)",
                        borderRadius: 6,
                        fontSize: 12,
                      }}
                    />
                    <Bar dataKey="count" fill="var(--chart-1)" radius={[4, 4, 0, 0]} maxBarSize={24} />
                  </BarChart>
                </ResponsiveContainer>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="text-base">Flagged resource-days</CardTitle>
            </CardHeader>
            <CardContent>
              <AnomaliesTable data={anomaliesQuery.data ?? []} />
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
