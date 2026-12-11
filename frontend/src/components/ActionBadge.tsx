import {
  ArrowDownWideNarrow,
  DatabaseZap,
  HardDriveDownload,
  PowerOff,
  Trash2,
} from "lucide-react";

import type { RecommendationAction } from "@/lib/api";
import { colorForCategory } from "@/lib/chartColors";

const ACTION_CONFIG: Record<RecommendationAction, { label: string; icon: typeof PowerOff }> = {
  stop: { label: "Stop", icon: PowerOff },
  rightsize: { label: "Rightsize", icon: ArrowDownWideNarrow },
  downgrade_storage: { label: "Downgrade storage", icon: HardDriveDownload },
  downgrade_database: { label: "Downgrade database", icon: DatabaseZap },
  delete: { label: "Delete", icon: Trash2 },
};

export function ActionBadge({ action }: { action: RecommendationAction }) {
  const config = ACTION_CONFIG[action] ?? { label: action, icon: PowerOff };
  const { label, icon: Icon } = config;
  const color = colorForCategory(action);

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
