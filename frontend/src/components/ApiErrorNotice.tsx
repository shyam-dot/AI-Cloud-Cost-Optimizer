import { AlertCircle } from "lucide-react";
import type { ComponentType } from "react";

import { Card, CardContent } from "@/components/ui/card";

export function ApiErrorNotice({
  title = "Something went wrong",
  message,
  icon: Icon = AlertCircle,
  hint,
}: {
  title?: string;
  message: string;
  icon?: ComponentType<{ className?: string }>;
  hint?: string;
}) {
  return (
    <Card className="border-dashed">
      <CardContent className="flex flex-col items-center gap-3 py-12 text-center">
        <Icon className="h-8 w-8 text-muted-foreground" />
        <div className="text-sm font-medium">{title}</div>
        <p className="max-w-md text-sm text-muted-foreground">{message}</p>
        {hint && <code className="rounded bg-muted px-2 py-1 text-xs">{hint}</code>}
      </CardContent>
    </Card>
  );
}
