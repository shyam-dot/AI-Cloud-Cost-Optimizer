const CATEGORICAL_SLOTS = [
  "var(--chart-1)",
  "var(--chart-2)",
  "var(--chart-3)",
  "var(--chart-4)",
  "var(--chart-5)",
  "var(--chart-6)",
  "var(--chart-7)",
  "var(--chart-8)",
];

const OVERFLOW_COLOR = "var(--chart-ink-muted)";

const assignedColors = new Map<string, string>();
let nextSlot = 0;

export function colorForCategory(name: string): string {
  const existing = assignedColors.get(name);
  if (existing) return existing;

  const color = nextSlot < CATEGORICAL_SLOTS.length ? CATEGORICAL_SLOTS[nextSlot] : OVERFLOW_COLOR;
  nextSlot += 1;
  assignedColors.set(name, color);
  return color;
}
