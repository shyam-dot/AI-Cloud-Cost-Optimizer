import { Bar, BarChart, Cell, LabelList, ResponsiveContainer, XAxis, YAxis } from "recharts";

import { formatCurrency } from "@/lib/format";

export function SimulationComparisonChart({
  currentCost,
  optimizedCost,
}: {
  currentCost: number;
  optimizedCost: number;
}) {
  const data = [
    { name: "Current", cost: currentCost, color: "var(--chart-axis)" },
    { name: "Optimized", cost: optimizedCost, color: "var(--status-good)" },
  ];

  return (
    <ResponsiveContainer width="100%" height={120}>
      <BarChart
        data={data}
        layout="vertical"
        margin={{ top: 4, right: 56, left: 0, bottom: 4 }}
        barCategoryGap={16}
      >
        <XAxis type="number" hide domain={[0, Math.max(currentCost, optimizedCost) * 1.05]} />
        <YAxis
          type="category"
          dataKey="name"
          width={80}
          tick={{ fill: "var(--chart-ink-muted)", fontSize: 12 }}
          axisLine={false}
          tickLine={false}
        />
        <Bar dataKey="cost" radius={[0, 4, 4, 0]} maxBarSize={28}>
          {data.map((item) => (
            <Cell key={item.name} fill={item.color} />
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
