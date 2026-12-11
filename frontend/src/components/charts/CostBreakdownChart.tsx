import {
  Bar,
  BarChart,
  Cell,
  LabelList,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import type { CostBreakdownItem } from "@/lib/api";
import { colorForCategory } from "@/lib/chartColors";
import { formatCurrency } from "@/lib/format";

function BreakdownTooltip({
  active,
  payload,
}: {
  active?: boolean;
  payload?: { payload: CostBreakdownItem }[];
}) {
  if (!active || !payload?.length) return null;
  const item = payload[0].payload;
  return (
    <div className="rounded-md border border-border bg-popover px-3 py-2 text-xs shadow-md">
      <div className="font-semibold text-popover-foreground">
        {formatCurrency(item.cost)}
      </div>
      <div className="text-muted-foreground">
        {item.name} &middot; {item.percentage}%
      </div>
    </div>
  );
}

export function CostBreakdownChart({ data }: { data: CostBreakdownItem[] }) {
  if (data.length === 0) {
    return (
      <div className="flex h-64 items-center justify-center text-sm text-muted-foreground">
        No usage data available.
      </div>
    );
  }

  const height = Math.max(180, data.length * 44);

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart
        data={data}
        layout="vertical"
        margin={{ top: 4, right: 48, left: 0, bottom: 4 }}
        barCategoryGap={10}
      >
        <XAxis type="number" hide />
        <YAxis
          type="category"
          dataKey="name"
          width={140}
          tick={{ fill: "var(--chart-ink-muted)", fontSize: 12 }}
          axisLine={false}
          tickLine={false}
        />
        <Tooltip content={<BreakdownTooltip />} cursor={{ fill: "var(--muted)" }} />
        <Bar dataKey="cost" radius={[0, 4, 4, 0]} maxBarSize={24}>
          {data.map((item) => (
            <Cell key={item.name} fill={colorForCategory(item.name)} />
          ))}
          <LabelList
            dataKey="cost"
            position="right"
            formatter={(value: unknown) => formatCurrency(Number(value))}
            className="fill-foreground text-xs"
          />
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  );
}
