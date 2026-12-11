import {
  type ColumnDef,
  flexRender,
  getCoreRowModel,
  getPaginationRowModel,
  useReactTable,
} from "@tanstack/react-table";
import { ChevronLeft, ChevronRight, Sparkles } from "lucide-react";
import { useMemo } from "react";

import { ActionBadge } from "@/components/ActionBadge";
import { Button } from "@/components/ui/button";
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import type { Recommendation } from "@/lib/api";
import { formatCurrency } from "@/lib/format";

function buildColumns(onExplain: (resourceId: string) => void): ColumnDef<Recommendation>[] {
  return [
  { accessorKey: "resource_id", header: "Resource" },
  { accessorKey: "service", header: "Service" },
  {
    id: "configuration",
    header: "Configuration",
    cell: ({ row }) => {
      const { current_instance_type, recommended_instance_type } = row.original;
      return recommended_instance_type ? (
        <span>
          {current_instance_type} <span className="text-muted-foreground">&rarr;</span>{" "}
          {recommended_instance_type}
        </span>
      ) : (
        <span>{current_instance_type}</span>
      );
    },
  },
  {
    id: "utilization",
    header: "CPU / Mem",
    cell: ({ row }) => (
      <span className="tabular-nums">
        {row.original.cpu_utilization.toFixed(1)}% / {row.original.memory_utilization.toFixed(1)}%
      </span>
    ),
  },
  {
    accessorKey: "action",
    header: "Action",
    cell: ({ row }) => <ActionBadge action={row.original.action} />,
  },
  {
    accessorKey: "current_monthly_cost",
    header: () => <div className="text-right">Current</div>,
    cell: ({ row }) => (
      <div className="text-right tabular-nums text-muted-foreground">
        {formatCurrency(row.original.current_monthly_cost)}
      </div>
    ),
  },
  {
    accessorKey: "optimized_monthly_cost",
    header: () => <div className="text-right">Optimized</div>,
    cell: ({ row }) => (
      <div className="text-right tabular-nums">
        {formatCurrency(row.original.optimized_monthly_cost)}
      </div>
    ),
  },
  {
    accessorKey: "monthly_savings",
    header: () => <div className="text-right">Monthly savings</div>,
    cell: ({ row }) => (
      <div className="text-right font-medium tabular-nums text-status-good">
        {formatCurrency(row.original.monthly_savings)}
      </div>
    ),
  },
  {
    accessorKey: "confidence",
    header: () => <div className="text-right">Confidence</div>,
    cell: ({ row }) => (
      <div className="text-right tabular-nums">{row.original.confidence}%</div>
    ),
  },
  {
    id: "explain",
    header: "",
    cell: ({ row }) => (
      <Button
        variant="ghost"
        size="sm"
        onClick={(e) => {
          e.stopPropagation();
          onExplain(row.original.resource_id);
        }}
      >
        <Sparkles className="h-3.5 w-3.5" />
        Explain
      </Button>
    ),
  },
  ];
}

export function RecommendationsTable({
  data,
  onExplain,
}: {
  data: Recommendation[];
  onExplain: (resourceId: string) => void;
}) {
  const columns = useMemo(() => buildColumns(onExplain), [onExplain]);

  const table = useReactTable({
    data,
    columns,
    getCoreRowModel: getCoreRowModel(),
    getPaginationRowModel: getPaginationRowModel(),
    initialState: { pagination: { pageSize: 10 } },
  });

  return (
    <div className="flex flex-col gap-3">
      <Table>
        <TableHeader>
          {table.getHeaderGroups().map((headerGroup) => (
            <TableRow key={headerGroup.id}>
              {headerGroup.headers.map((header) => (
                <TableHead key={header.id}>
                  {header.isPlaceholder
                    ? null
                    : flexRender(header.column.columnDef.header, header.getContext())}
                </TableHead>
              ))}
            </TableRow>
          ))}
        </TableHeader>
        <TableBody>
          {table.getRowModel().rows.length === 0 ? (
            <TableRow>
              <TableCell colSpan={columns.length} className="text-center text-muted-foreground">
                No recommendations for this filter.
              </TableCell>
            </TableRow>
          ) : (
            table.getRowModel().rows.map((row) => (
              <TableRow key={row.id} title={row.original.reason}>
                {row.getVisibleCells().map((cell) => (
                  <TableCell key={cell.id}>
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </TableCell>
                ))}
              </TableRow>
            ))
          )}
        </TableBody>
      </Table>

      {table.getPageCount() > 1 && (
        <div className="flex items-center justify-between text-sm text-muted-foreground">
          <span>
            Page {table.getState().pagination.pageIndex + 1} of {table.getPageCount()}
          </span>
          <div className="flex gap-2">
            <Button
              variant="outline"
              size="sm"
              onClick={() => table.previousPage()}
              disabled={!table.getCanPreviousPage()}
            >
              <ChevronLeft className="h-4 w-4" />
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => table.nextPage()}
              disabled={!table.getCanNextPage()}
            >
              Next
              <ChevronRight className="h-4 w-4" />
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}
