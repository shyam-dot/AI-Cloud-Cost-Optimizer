import { useQuery } from "@tanstack/react-query";
import { PiggyBank, Sparkles, TrendingDown, Wallet } from "lucide-react";
import { useMemo, useState } from "react";

import { ActionBadge } from "@/components/ActionBadge";
import { ApiErrorNotice } from "@/components/ApiErrorNotice";
import { CostBreakdownChart } from "@/components/charts/CostBreakdownChart";
import { ExplainDialog } from "@/components/ExplainDialog";
import { RecommendationsTable } from "@/components/RecommendationsTable";
import { StatCard } from "@/components/StatCard";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { type RecommendationAction, fetchRecommendations, getApiErrorMessage } from "@/lib/api";
import { formatCurrency, formatNumber } from "@/lib/format";

const ACTION_OPTIONS: { value: RecommendationAction | "all"; label: string }[] = [
  { value: "all", label: "All actions" },
  { value: "stop", label: "Stop" },
  { value: "rightsize", label: "Rightsize" },
  { value: "downgrade_storage", label: "Downgrade storage" },
  { value: "downgrade_database", label: "Downgrade database" },
  { value: "delete", label: "Delete" },
];

export function RecommendationsPage() {
  const [actionFilter, setActionFilter] = useState<RecommendationAction | "all">("all");
  const [explainResourceId, setExplainResourceId] = useState<string | null>(null);

  const recommendationsQuery = useQuery({
    queryKey: ["recommendations", 500],
    queryFn: () => fetchRecommendations({ limit: 500 }),
    retry: false,
  });

  const allRecommendations = recommendationsQuery.data?.recommendations ?? [];
  const summary = recommendationsQuery.data?.summary;

  const filtered = useMemo(
    () =>
      actionFilter === "all"
        ? allRecommendations
        : allRecommendations.filter((r) => r.action === actionFilter),
    [allRecommendations, actionFilter]
  );

  const savingsByAction = useMemo(() => {
    const totals = new Map<string, { cost: number; count: number }>();
    for (const r of allRecommendations) {
      const existing = totals.get(r.action_label) ?? { cost: 0, count: 0 };
      existing.cost += r.monthly_savings;
      existing.count += 1;
      totals.set(r.action_label, existing);
    }
    const grandTotal = Array.from(totals.values()).reduce((sum, v) => sum + v.cost, 0);
    return Array.from(totals.entries())
      .map(([name, { cost, count }]) => ({
        name,
        cost: Math.round(cost * 100) / 100,
        percentage: grandTotal ? Math.round((cost / grandTotal) * 1000) / 10 : 0,
        record_count: count,
      }))
      .sort((a, b) => b.cost - a.cost);
  }, [allRecommendations]);

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Recommendations</h1>
        <p className="text-sm text-muted-foreground">
          Rule-based optimization engine: idle-resource, rightsizing, and
          storage/database tier recommendations computed entirely from
          ingested usage data and the local pricing catalog.
        </p>
      </div>

      {recommendationsQuery.isError ? (
        <ApiErrorNotice
          title="Couldn't load recommendations"
          message={getApiErrorMessage(
            recommendationsQuery.error,
            "Could not reach the backend API. Make sure the FastAPI server is running on port 8020."
          )}
        />
      ) : (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <StatCard
              icon={Wallet}
              label="Potential monthly savings"
              value={
                recommendationsQuery.isLoading
                  ? null
                  : formatCurrency(summary?.total_monthly_savings ?? 0)
              }
            />
            <StatCard
              icon={PiggyBank}
              label="Potential annual savings"
              value={
                recommendationsQuery.isLoading
                  ? null
                  : formatCurrency(summary?.total_annual_savings ?? 0)
              }
            />
            <StatCard
              icon={Sparkles}
              label="Recommendations"
              value={
                recommendationsQuery.isLoading
                  ? null
                  : formatNumber(summary?.total_recommendations ?? 0)
              }
            />
            <StatCard
              icon={TrendingDown}
              label="Resources analyzed"
              value={
                recommendationsQuery.isLoading
                  ? null
                  : formatNumber(summary?.total_resources_analyzed ?? 0)
              }
            />
          </div>

          <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
            <Card className="lg:col-span-2">
              <CardHeader className="flex flex-row items-center justify-between space-y-0">
                <CardTitle className="text-base">Recommendations</CardTitle>
                <Select
                  value={actionFilter}
                  onValueChange={(v) => setActionFilter(v as RecommendationAction | "all")}
                >
                  <SelectTrigger className="w-52">
                    <SelectValue />
                  </SelectTrigger>
                  <SelectContent>
                    {ACTION_OPTIONS.map((opt) => (
                      <SelectItem key={opt.value} value={opt.value}>
                        {opt.label}
                      </SelectItem>
                    ))}
                  </SelectContent>
                </Select>
              </CardHeader>
              <CardContent>
                {recommendationsQuery.isLoading ? (
                  <div className="flex h-64 items-center justify-center text-sm text-muted-foreground">
                    Loading...
                  </div>
                ) : (
                  <RecommendationsTable data={filtered} onExplain={setExplainResourceId} />
                )}
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <CardTitle className="text-base">Savings by action</CardTitle>
              </CardHeader>
              <CardContent>
                {recommendationsQuery.isLoading ? (
                  <div className="flex h-64 items-center justify-center text-sm text-muted-foreground">
                    Loading...
                  </div>
                ) : (
                  <CostBreakdownChart data={savingsByAction} />
                )}
              </CardContent>
            </Card>
          </div>

          {allRecommendations[0] && (
            <Card>
              <CardHeader>
                <CardTitle className="text-base">Example: top recommendation</CardTitle>
              </CardHeader>
              <CardContent className="flex flex-col gap-2 text-sm">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">{allRecommendations[0].resource_id}</span>
                  <ActionBadge action={allRecommendations[0].action} />
                  <span className="text-muted-foreground">
                    {formatCurrency(allRecommendations[0].current_monthly_cost)} &rarr;{" "}
                    {formatCurrency(allRecommendations[0].optimized_monthly_cost)}/mo
                  </span>
                </div>
                <p className="text-muted-foreground">{allRecommendations[0].reason}</p>
              </CardContent>
            </Card>
          )}
        </>
      )}

      <ExplainDialog
        resourceId={explainResourceId}
        onOpenChange={(open) => !open && setExplainResourceId(null)}
      />
    </div>
  );
}
