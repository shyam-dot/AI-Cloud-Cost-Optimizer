import { useQuery } from "@tanstack/react-query";
import { useState } from "react";

import { CostBreakdownChart } from "@/components/charts/CostBreakdownChart";
import { CostTrendChart } from "@/components/charts/CostTrendChart";
import { TopResourcesTable } from "@/components/TopResourcesTable";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import {
  type BreakdownDimension,
  type Granularity,
  fetchCostBreakdown,
  fetchCostTrend,
  fetchTopResources,
} from "@/lib/api";

const GRANULARITY_OPTIONS: { value: Granularity; label: string }[] = [
  { value: "daily", label: "Daily" },
  { value: "weekly", label: "Weekly" },
  { value: "monthly", label: "Monthly" },
];

const DIMENSION_OPTIONS: { value: BreakdownDimension; label: string }[] = [
  { value: "service", label: "Service" },
  { value: "region", label: "Region" },
  { value: "resource_type", label: "Resource type" },
];

export function CostAnalysisPage() {
  const [granularity, setGranularity] = useState<Granularity>("daily");
  const [dimension, setDimension] = useState<BreakdownDimension>("service");

  const trendQuery = useQuery({
    queryKey: ["cost-trend", granularity],
    queryFn: () => fetchCostTrend(granularity),
  });

  const breakdownQuery = useQuery({
    queryKey: ["cost-breakdown", dimension],
    queryFn: () => fetchCostBreakdown(dimension),
  });

  const topResourcesQuery = useQuery({
    queryKey: ["top-resources", 10],
    queryFn: () => fetchTopResources(10),
  });

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Cost Analysis</h1>
        <p className="text-sm text-muted-foreground">
          Spend trends and breakdowns computed live from ingested usage data.
        </p>
      </div>

      <div className="flex items-center gap-3">
        <Select value={granularity} onValueChange={(v) => setGranularity(v as Granularity)}>
          <SelectTrigger className="w-36">
            <SelectValue />
          </SelectTrigger>
          <SelectContent>
            {GRANULARITY_OPTIONS.map((opt) => (
              <SelectItem key={opt.value} value={opt.value}>
                {opt.label}
              </SelectItem>
            ))}
          </SelectContent>
        </Select>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Cost trend</CardTitle>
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
          <CardTitle className="text-base">Cost breakdown</CardTitle>
          <Select value={dimension} onValueChange={(v) => setDimension(v as BreakdownDimension)}>
            <SelectTrigger className="w-44">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              {DIMENSION_OPTIONS.map((opt) => (
                <SelectItem key={opt.value} value={opt.value}>
                  {opt.label}
                </SelectItem>
              ))}
            </SelectContent>
          </Select>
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

      <Card>
        <CardHeader>
          <CardTitle className="text-base">Top expensive resources</CardTitle>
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
