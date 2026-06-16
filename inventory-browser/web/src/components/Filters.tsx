import { useQuery } from "@tanstack/react-query";
import { SearchIcon, XIcon } from "lucide-react";
import { api } from "@/lib/api";
import { useQueryParams, type Params } from "@/hooks/useQueryParams";
import { Input } from "@/components/ui/input";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from "@/components/ui/select";

const ANY = "__any__";

function FilterSelect({
  label, value, onChange, options, placeholder, disabled,
}: {
  label: string; value: string; placeholder: string; disabled?: boolean;
  options: { value: string; label: string }[];
  onChange: (v: string) => void;
}) {
  return (
    <div className="flex flex-col gap-1 min-w-0">
      <Label>{label}</Label>
      <Select value={value || ANY} onValueChange={(v) => onChange(v === ANY ? "" : v)} disabled={disabled}>
        <SelectTrigger className="w-full"><SelectValue placeholder={placeholder} /></SelectTrigger>
        <SelectContent>
          <SelectItem value={ANY}>{placeholder}</SelectItem>
          {options.map((o) => <SelectItem key={o.value} value={o.value}>{o.label}</SelectItem>)}
        </SelectContent>
      </Select>
    </div>
  );
}

export function Filters() {
  const { params, set } = useQueryParams();
  // facets are context-aware: refetch as the filter context changes so each dropdown
  // only offers values that still return rows.
  const { data: facets } = useQuery({
    queryKey: ["facets", params.make, params.model, params.year, params.category, params.q],
    queryFn: () => api.facets(params),
    placeholderData: (prev) => prev,
  });

  const setP = (patch: Params) => set(patch, { resetPage: true });
  const models = facets?.models ?? [];
  const hasFilters = ["make", "model", "year", "category", "source", "q"].some((k) => params[k]);

  return (
    <div className="flex flex-col gap-3">
      <div className="relative">
        <SearchIcon className="pointer-events-none absolute left-3 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
        <Input
          value={params.q ?? ""}
          onChange={(e) => setP({ q: e.target.value })}
          placeholder="Search part name, brand, or part number…"
          className="pl-9 h-10"
        />
      </div>
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-6">
        <FilterSelect label="Make" placeholder="Any make" value={params.make ?? ""}
          options={(facets?.makes ?? []).map((m) => ({ value: m, label: m }))}
          onChange={(v) => setP({ make: v, model: "" })} />
        <FilterSelect label="Model" placeholder="Any model" value={params.model ?? ""} disabled={!params.make}
          options={models.map((m) => ({ value: m, label: m }))}
          onChange={(v) => setP({ model: v })} />
        <FilterSelect label="Year" placeholder="Any year" value={params.year ?? ""}
          options={(facets?.years ?? []).map((y) => ({ value: String(y), label: String(y) }))}
          onChange={(v) => setP({ year: v })} />
        <FilterSelect label="Category" placeholder="Any category" value={params.category ?? ""}
          options={(facets?.categories ?? []).map((c) => ({ value: c, label: c }))}
          onChange={(v) => setP({ category: v })} />
        <FilterSelect label="Has offer" placeholder="Any source" value={params.source ?? ""}
          options={(facets?.sources ?? []).map((s) => ({ value: s, label: s === "napa" ? "NAPA" : s === "autozone" ? "AutoZone" : s }))}
          onChange={(v) => setP({ source: v })} />
        <div className="flex items-end">
          <Button variant="outline" className="w-full" disabled={!hasFilters}
            onClick={() => set({ make: "", model: "", year: "", category: "", source: "", q: "" }, { resetPage: true })}>
            <XIcon /> Clear
          </Button>
        </div>
      </div>
    </div>
  );
}
