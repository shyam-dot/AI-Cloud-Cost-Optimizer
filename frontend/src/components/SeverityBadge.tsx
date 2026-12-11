import { AlertCircle, AlertTriangle, Info } from "lucide-react";

import type { AnomalyRecord } from "@/lib/api";

const SEVERITY_CONFIG: Record<
  AnomalyRecord["severity"],
  { label: string; icon: typeof AlertCircle; color: string }
> = {
  critical: { label: "Critical", icon: AlertCircle, color: "var(--status-critical)" },
  serious: { label: "Serious", icon: AlertTriangle, color: "var(--status-serious)" },
  warning: { label: "Warning", icon: Info, color: "var(--status-warning)" },
};

export function SeverityBadge({ severity }: { severity: AnomalyRecord["severity"] }) {
  const { label, icon: Icon, color } = SEVERITY_CONFIG[severity];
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
