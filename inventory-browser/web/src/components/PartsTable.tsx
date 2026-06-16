import { useQuery, keepPreviousData } from "@tanstack/react-query";
import { ArrowUpDown, ChevronLeft, ChevronRight } from "lucide-react";
import type { InventoryRow } from "@/lib/api";
import { api } from "@/lib/api";
import { useQueryParams } from "@/hooks/useQueryParams";
import { cn, money, range } from "@/lib/utils";
import { Table, THead, TBody, TR, TH, TD } from "@/components/ui/table";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";

const LIMIT = 50;

function SortHeader({ label, col, active, onSort, className }: {
  label: string; col: string; active: string; className?: string; onSort: (c: string) => void;
}) {
  return (
    <TH className={className}>
      <button onClick={() => onSort(col)} className="inline-flex items-center gap-1 hover:text-foreground transition-colors">
        {label}
        <ArrowUpDown className={cn("size-3", active === col ? "text-primary" : "opacity-40")} />
      </button>
    </TH>
  );
}

function OfferCell({ price, part, brand }: { price: number | null; part: string | null; brand: string | null }) {
  if (price == null && !part) return <span className="text-muted-foreground">—</span>;
  return (
    <div className="flex flex-col leading-tight">
      <span className="font-medium tabular-nums">{money(price)}</span>
      {part && <span className="text-micro text-muted-foreground">{brand ? `${brand} · ` : ""}{part}</span>}
    </div>
  );
}

export function PartsTable({ onSelect }: { onSelect: (r: InventoryRow) => void }) {
  const { params, set } = useQueryParams();
  const page = Math.max(Number(params.page) || 1, 1);
  const sort = params.sort ?? "vehicle";

  const { data, isFetching, isError } = useQuery({
    queryKey: ["parts", params],
    queryFn: () => api.parts({ ...params, page, limit: LIMIT }),
    placeholderData: keepPreviousData,
  });

  const onSort = (c: string) => set({ sort: c }, { resetPage: true });
  const rows = data?.rows ?? [];
  const total = data?.total ?? 0;
  const from = total === 0 ? 0 : (page - 1) * LIMIT + 1;
  const to = Math.min(page * LIMIT, total);

  return (
    <div className="flex min-h-0 flex-1 flex-col rounded-lg border bg-card shadow-sm">
      <div className="min-h-0 flex-1 overflow-auto">
        <Table>
          <THead>
            <TR className="hover:bg-transparent">
              <SortHeader label="Vehicle" col="vehicle" active={sort} onSort={onSort} />
              <SortHeader label="Part" col="part" active={sort} onSort={onSort} />
              <TH className="text-right">Qty</TH>
              <SortHeader label="RepairPal est." col="rp_low" active={sort} onSort={onSort} />
              <SortHeader label="NAPA" col="napa" active={sort} onSort={onSort} />
              <SortHeader label="AutoZone" col="az" active={sort} onSort={onSort} />
            </TR>
          </THead>
          <TBody>
            {isError && (
              <TR><TD colSpan={6} className="py-10 text-center text-destructive">Failed to load. Is the API running on :8011?</TD></TR>
            )}
            {!isError && rows.length === 0 && !isFetching && (
              <TR><TD colSpan={6} className="py-16 text-center text-muted-foreground">No parts match these filters.</TD></TR>
            )}
            {!isError && rows.length === 0 && isFetching &&
              Array.from({ length: 12 }).map((_, i) => (
                <TR key={i}><TD colSpan={6}><Skeleton className="h-6 w-full" /></TD></TR>
              ))}
            {rows.map((r) => (
              <TR key={`${r.base_vehicle}|${r.part_name}`} onClick={() => onSelect(r)} className="cursor-pointer">
                <TD className="whitespace-nowrap">
                  <div className="font-medium">{r.year} {r.make}</div>
                  <div className="text-micro text-muted-foreground">{r.model}</div>
                </TD>
                <TD>
                  <div className="font-medium">{r.part_name}</div>
                  {r.category && <Badge variant="outline" className="mt-0.5">{r.category}</Badge>}
                </TD>
                <TD className="text-right tabular-nums text-muted-foreground">{r.qty ?? "—"}</TD>
                <TD className="whitespace-nowrap tabular-nums">{range(r.rp_low, r.rp_high)}</TD>
                <TD><OfferCell price={r.napa_price} part={r.napa_part_number} brand={r.napa_brand} /></TD>
                <TD><OfferCell price={r.az_price} part={r.az_part_number} brand={r.az_brand} /></TD>
              </TR>
            ))}
          </TBody>
        </Table>
      </div>

      <div className="flex items-center justify-between border-t px-4 py-2.5 text-label text-muted-foreground">
        <span className={cn(isFetching && "opacity-60")}>
          {total > 0 ? <>Showing <b className="text-foreground tabular-nums">{from}–{to}</b> of <b className="text-foreground tabular-nums">{total.toLocaleString()}</b></> : "No results"}
        </span>
        <div className="flex items-center gap-1">
          <Button variant="outline" size="sm" disabled={page <= 1} onClick={() => set({ page: String(page - 1) })}>
            <ChevronLeft /> Prev
          </Button>
          <span className="px-2 tabular-nums">Page {page} / {Math.max(Math.ceil(total / LIMIT), 1)}</span>
          <Button variant="outline" size="sm" disabled={to >= total} onClick={() => set({ page: String(page + 1) })}>
            Next <ChevronRight />
          </Button>
        </div>
      </div>
    </div>
  );
}
