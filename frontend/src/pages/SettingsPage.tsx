import { useMutation, useQueryClient } from "@tanstack/react-query";
import { AlertCircle, CheckCircle2, UploadCloud } from "lucide-react";
import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { type UploadResult, uploadUsageCsv } from "@/lib/api";
import { cn } from "@/lib/utils";

export function SettingsPage() {
  const queryClient = useQueryClient();
  const [mode, setMode] = useState<"append" | "replace">("append");

  const mutation = useMutation<UploadResult, Error, File>({
    mutationFn: (file) => uploadUsageCsv(file, mode),
    onSuccess: () => {
      queryClient.invalidateQueries();
    },
  });

  const onDrop = useCallback(
    (accepted: File[]) => {
      const file = accepted[0];
      if (file) mutation.mutate(file);
    },
    [mutation]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "text/csv": [".csv"] },
    maxFiles: 1,
  });

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Settings</h1>
        <p className="text-sm text-muted-foreground">
          Upload your own billing CSV, normalized to the platform's schema.
        </p>
      </div>

      <Card>
        <CardHeader className="flex flex-row items-center justify-between space-y-0">
          <CardTitle className="text-base">Upload usage/billing CSV</CardTitle>
          <Select value={mode} onValueChange={(v) => setMode(v as "append" | "replace")}>
            <SelectTrigger className="w-40">
              <SelectValue />
            </SelectTrigger>
            <SelectContent>
              <SelectItem value="append">Append</SelectItem>
              <SelectItem value="replace">Replace all</SelectItem>
            </SelectContent>
          </Select>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <div
            {...getRootProps()}
            className={cn(
              "flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border-2 border-dashed px-6 py-10 text-center transition-colors",
              isDragActive
                ? "border-primary bg-primary/5"
                : "border-border hover:bg-accent/40"
            )}
          >
            <input {...getInputProps()} />
            <UploadCloud className="h-8 w-8 text-muted-foreground" />
            <p className="text-sm font-medium">
              {isDragActive ? "Drop the CSV here" : "Drag & drop a CSV, or click to browse"}
            </p>
            <p className="text-xs text-muted-foreground">
              Required columns: timestamp, cloud_provider, region, service,
              resource_id, resource_type, instance_type, cpu_utilization,
              memory_utilization, network_in, network_out, storage_used,
              running_hours, request_count, cost
            </p>
            <p className="text-xs text-muted-foreground">
              Common aliases are accepted automatically — e.g.{" "}
              <code className="rounded bg-muted px-1 py-0.5">network_in_gb</code>,{" "}
              <code className="rounded bg-muted px-1 py-0.5">network_out_gb</code> and{" "}
              <code className="rounded bg-muted px-1 py-0.5">storage_used_gb</code>{" "}
              are normalized to network_in, network_out and storage_used — no
              need to rename your columns.
            </p>
          </div>

          {mutation.isPending && (
            <p className="text-sm text-muted-foreground">Uploading and validating...</p>
          )}

          {mutation.isSuccess && (
            <div className="flex items-start gap-2 rounded-md border border-status-good/40 bg-status-good/10 px-3 py-2 text-sm">
              <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-status-good" />
              <div>
                Ingested <strong>{mutation.data.rows_ingested}</strong> row(s) from{" "}
                {mutation.data.filename} ({mutation.data.mode}). Dataset now has{" "}
                {mutation.data.total_records_after} records.
              </div>
            </div>
          )}

          {mutation.isError && (
            <div className="flex items-start gap-2 rounded-md border border-destructive/40 bg-destructive/10 px-3 py-2 text-sm">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-destructive" />
              <div>{mutation.error.message}</div>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
