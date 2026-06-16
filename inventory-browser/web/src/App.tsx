import { useState } from "react";
import { PackageSearch } from "lucide-react";
import type { InventoryRow } from "@/lib/api";
import { Filters } from "@/components/Filters";
import { PartsTable } from "@/components/PartsTable";
import { PartDetail } from "@/components/PartDetail";

export default function App() {
  const [selected, setSelected] = useState<InventoryRow | null>(null);

  return (
    <div className="mx-auto flex h-full max-w-[1400px] flex-col gap-4 p-4 sm:p-6">
      <header className="flex items-center gap-3">
        <div className="flex size-9 items-center justify-center rounded-lg bg-primary text-primary-foreground">
          <PackageSearch className="size-5" />
        </div>
        <div>
          <h1 className="text-title font-semibold leading-tight tracking-tight">Parts Inventory Browser</h1>
          <p className="text-label text-muted-foreground">
            RepairPal estimates vs NAPA &amp; AutoZone retail — by vehicle, searchable.
          </p>
        </div>
      </header>

      <Filters />
      <PartsTable onSelect={setSelected} />
      <PartDetail selected={selected} onClose={() => setSelected(null)} />
    </div>
  );
}
