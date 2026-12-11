import { useQuery } from "@tanstack/react-query";
import { AlertCircle, Sparkles } from "lucide-react";

import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { explainRecommendation } from "@/lib/api";

export function ExplainDialog({
  resourceId,
  onOpenChange,
}: {
  resourceId: string | null;
  onOpenChange: (open: boolean) => void;
}) {
  const query = useQuery({
    queryKey: ["explain", resourceId],
    queryFn: () => explainRecommendation(resourceId as string),
    enabled: !!resourceId,
    retry: false,
  });

  return (
    <Dialog open={!!resourceId} onOpenChange={onOpenChange}>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-primary" />
            AI Explanation
          </DialogTitle>
          <DialogDescription>{resourceId}</DialogDescription>
        </DialogHeader>

        {query.isLoading ? (
          <p className="text-sm text-muted-foreground">
            Asking the local model... this can take up to a minute on CPU.
          </p>
        ) : query.isError ? (
          <div className="flex items-start gap-2 text-sm text-destructive">
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
            <span>{query.error instanceof Error ? query.error.message : "Could not generate an explanation."}</span>
          </div>
        ) : (
          <p className="text-sm leading-relaxed">{query.data?.explanation}</p>
        )}
      </DialogContent>
    </Dialog>
  );
}
