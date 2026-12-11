import { AlertCircle, AlertTriangle, CheckCircle2 } from "lucide-react";

function classify(avgCpu: number) {
  if (avgCpu < 10) {
    return { label: "Idle", icon: AlertCircle, color: "var(--status-critical)" };
  }
  if (avgCpu < 30) {
    return { label: "Underutilized", icon: AlertTriangle, color: "var(--status-warning)" };
  }
  return { label: "Healthy", icon: CheckCircle2, color: "var(--status-good)" };
}

export function UtilizationBadge({ avgCpu }: { avgCpu: number }) {
  const { label, icon: Icon, color } = classify(avgCpu);
  return (
    <span
      className="inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs font-medium"
      style={{ borderColor: color, color }}
    >
      <Icon className="h-3.5 w-3.5" />
      {label}
    </span>
  );
}
