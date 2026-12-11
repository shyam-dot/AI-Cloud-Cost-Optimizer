import {
  type ColumnDef,
  flexRender,
  getCoreRowModel,
  useReactTable,
} from "@tanstack/react-table";

import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from "@/components/ui/table";
import { UtilizationBadge } from "@/components/UtilizationBadge";
import type { TopResourceItem } from "@/lib/api";
import { formatCurrency } from "@/lib/format";

const columns: ColumnDef<TopResourceItem>[] = [
  { accessorKey: "resource_id", header: "Resource" },
  { accessorKey: "service", header: "Service" },
  { accessorKey: "region", header: "Region" },
  { accessorKey: "instance_type", header: "Instance type" },
  {
    accessorKey: "avg_cpu_utilization",
    header: "Avg CPU",
    cell: ({ row }) => `${row.original.avg_cpu_utilization.toFixed(1)}%`,
  },
  {
    accessorKey: "avg_memory_utilization",
    header: "Avg memory",
    cell: ({ row }) => `${row.original.avg_memory_utilization.toFixed(1)}%`,
  },
  {
    id: "utilization",
    header: "Status",
    cell: ({ row }) => <UtilizationBadge avgCpu={row.original.avg_cpu_utilization} />,
  },
  {
    accessorKey: "total_cost",
    header: () => <div className="text-right">Total cost</div>,
    cell: ({ row }) => (
      <div className="text-right font-medium tabular-nums">
        {formatCurrency(row.original.total_cost)}
      </div>
    ),
  },
];

export function TopResourcesTable({ data }: { data: TopResourceItem[] }) {
  const table = useReactTable({
    data,
    columns,
    getCoreRowModel: getCoreRowModel(),
  });

  return (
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
              No resources found.
            </TableCell>
          </TableRow>
        ) : (
          table.getRowModel().rows.map((row) => (
            <TableRow key={row.id}>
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
  );
}
