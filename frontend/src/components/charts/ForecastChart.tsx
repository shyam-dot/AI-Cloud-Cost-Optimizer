import {
  Area,
  CartesianGrid,
  ComposedChart,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { ForecastPoint } from "@/lib/api";
import { formatCurrency } from "@/lib/format";

interface ChartRow extends ForecastPoint {
  band?: [number, number];
}

function buildChartData(points: ForecastPoint[]): ChartRow[] {
  return points.map((point) => ({
    ...point,
    band:
      point.lower_bound != null && point.upper_bound != null
        ? [point.lower_bound, point.upper_bound]
        : undefined,
  }));
}

function ForecastTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: { dataKey: string; value: number; color: string }[];
  label?: string;
}) {
  if (!active || !payload?.length) return null;

  const rows = payload.filter((p) => p.dataKey === "actual_cost" || p.dataKey === "forecast_cost");
  if (rows.length === 0) return null;

  return (
    <div className="rounded-md border border-border bg-popover px-3 py-2 text-xs shadow-md">
      <div className="mb-1 text-muted-foreground">{label}</div>
      {rows.map((row) => (
        <div key={row.dataKey} className="flex items-center gap-2">
          <span
            className="inline-block h-0.5 w-3"
            style={{ backgroundColor: row.color }}
          />
          <span className="font-semibold text-popover-foreground">
            {formatCurrency(row.value)}
          </span>
          <span className="text-muted-foreground">
            {row.dataKey === "actual_cost" ? "Actual" : "Forecast"}
          </span>
        </div>
      ))}
    </div>
  );
}

export function ForecastChart({ points }: { points: ForecastPoint[] }) {
  if (points.length === 0) {
    return (
      <div className="flex h-72 items-center justify-center text-sm text-muted-foreground">
        No data available.
      </div>
    );
  }

  const data = buildChartData(points);

  return (
    <ResponsiveContainer width="100%" height={320}>
      <ComposedChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
        <CartesianGrid vertical={false} stroke="var(--chart-grid)" />
        <XAxis
          dataKey="period"
          tick={{ fill: "var(--chart-ink-muted)", fontSize: 12 }}
          axisLine={{ stroke: "var(--chart-axis)" }}
          tickLine={false}
          minTickGap={24}
        />
        <YAxis
          tick={{ fill: "var(--chart-ink-muted)", fontSize: 12 }}
          axisLine={false}
          tickLine={false}
          width={72}
          tickFormatter={(value: number) => formatCurrency(value)}
        />
        <Tooltip content={<ForecastTooltip />} cursor={{ stroke: "var(--chart-axis)" }} />
        <Legend
          formatter={(value) =>
            value === "actual_cost" ? "Actual" : value === "forecast_cost" ? "Forecast" : value
          }
          wrapperStyle={{ fontSize: 12, color: "var(--chart-ink-muted)" }}
        />
        <Area
          dataKey="band"
          stroke="none"
          fill="var(--chart-2)"
          fillOpacity={0.12}
          legendType="none"
          isAnimationActive={false}
        />
        <Line
          type="monotone"
          dataKey="actual_cost"
          stroke="var(--chart-1)"
          strokeWidth={2}
          dot={false}
          connectNulls={false}
        />
        <Line
          type="monotone"
          dataKey="forecast_cost"
          stroke="var(--chart-2)"
          strokeWidth={2}
          strokeDasharray="5 4"
          dot={false}
          connectNulls={false}
        />
      </ComposedChart>
    </ResponsiveContainer>
  );
}
