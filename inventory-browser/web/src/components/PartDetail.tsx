import * as React from "react";
import { useQuery } from "@tanstack/react-query";
import { ExternalLink, ImageOff } from "lucide-react";
import type { InventoryRow, Offer } from "@/lib/api";
import { api } from "@/lib/api";
import { money, range, cn, cleanType, parseSpecs, parseFeatures, offerUrl } from "@/lib/utils";
import { Sheet, SheetContent, SheetHeader, SheetTitle, SheetDescription } from "@/components/ui/sheet";
import { Badge } from "@/components/ui/badge";
import { Separator } from "@/components/ui/separator";
import { Skeleton } from "@/components/ui/skeleton";

const SOURCE_LABEL: Record<string, string> = { napa: "NAPA", napa_fitment: "NAPA", autozone: "AutoZone" };

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-2">
      <Separator />
      <h3 className="text-label font-semibold uppercase tracking-wide text-muted-foreground">{title}</h3>
      {children}
    </section>
  );
}

function OfferCard({ offer, partName }: { offer: Offer; partName: string }) {
  const vehicleSpecific = offer.base_vehicle > 0;
  const url = offerUrl(offer);
  const hasDiscount = offer.list_price != null && offer.price != null && offer.list_price > offer.price;
  return (
    <div className={cn("flex gap-3 rounded-lg border p-3", vehicleSpecific ? "border-surface-accent-border bg-surface-accent/40" : "bg-card")}>
      <div className="flex size-20 shrink-0 items-center justify-center overflow-hidden rounded-md border bg-secondary/40">
        {offer.has_image ? (
          <img src={api.offerImageUrl(partName, offer.source, offer.base_vehicle)} alt={offer.title ?? ""} className="size-full object-contain" loading="lazy" />
        ) : <ImageOff className="size-6 text-muted-foreground/50" />}
      </div>
      <div className="flex min-w-0 flex-1 flex-col gap-1">
        <div className="flex items-center gap-2">
          <span className="text-label font-semibold">{SOURCE_LABEL[offer.source] ?? offer.source}</span>
          {vehicleSpecific && <Badge variant="accent">fits this vehicle</Badge>}
          {offer.universal === "F" && !vehicleSpecific && <Badge variant="outline">exact fit</Badge>}
          {offer.match_status === "review" && <Badge variant="warn">review</Badge>}
        </div>
        <div className="truncate text-body" title={offer.title ?? ""}>{offer.title ?? "—"}</div>
        <div className="flex flex-wrap items-center gap-x-3 gap-y-0.5 text-micro text-muted-foreground">
          {offer.brand && <span className="font-medium text-foreground/80">{offer.brand}</span>}
          {offer.part_number && <span>Part# <span className="font-mono text-foreground">{offer.part_number}</span></span>}
          {offer.product_line && <span>{offer.product_line}</span>}
          {cleanType(offer.part_type) && <span>{cleanType(offer.part_type)}</span>}
          {offer.per_car_qty && <span>{offer.per_car_qty}/vehicle</span>}
        </div>
      </div>
      <div className="flex flex-col items-end justify-between text-right">
        <div>
          <div className="text-title font-semibold tabular-nums leading-none">{money(offer.price)}</div>
          {hasDiscount && <div className="text-micro text-muted-foreground line-through tabular-nums">{money(offer.list_price)}</div>}
        </div>
        {url && (
          <a href={url} target="_blank" rel="noreferrer"
            className="inline-flex items-center gap-1 rounded-md border px-2 py-1 text-micro font-medium text-primary transition-colors hover:bg-surface-accent">
            view <ExternalLink className="size-3" />
          </a>
        )}
      </div>
    </div>
  );
}

export function PartDetail({ selected, onClose }: { selected: InventoryRow | null; onClose: () => void }) {
  const { data, isLoading } = useQuery({
    queryKey: ["part", selected?.base_vehicle, selected?.part_name],
    queryFn: () => api.part(selected!.base_vehicle, selected!.part_name),
    enabled: !!selected,
  });

  const specOffer = data?.offers.map((o) => ({ o, specs: parseSpecs(o.specification_attributes) })).filter((x) => x.specs.length).sort((a, b) => b.specs.length - a.specs.length)[0];
  const featOffer = data?.offers.map((o) => ({ o, feats: parseFeatures(o.features) })).filter((x) => x.feats.length).sort((a, b) => b.feats.length - a.feats.length)[0];
  const descOffer = data?.offers.find((o) => o.description);
  const footnotes = Array.from(new Set(
    (data?.estimate ?? []).flatMap((e) => {
      try { return JSON.parse(e.footnotes ?? "[]") as string[]; } catch { return []; }
    }).filter(Boolean),
  ));

  return (
    <Sheet open={!!selected} onOpenChange={(o) => !o && onClose()}>
      <SheetContent className="overflow-y-auto">
        {selected && (
          <>
            <SheetHeader>
              <SheetTitle>{selected.part_name}</SheetTitle>
              <SheetDescription>
                {selected.year} {selected.make} {selected.model}
                {data && <> · {selected.category} · fits {data.fits_vehicle_count} vehicles in catalog</>}
              </SheetDescription>
            </SheetHeader>

            <div className="flex flex-col gap-5 p-6">
              <section className="flex flex-col gap-2">
                <h3 className="text-label font-semibold uppercase tracking-wide text-muted-foreground">Retailer offers</h3>
                {isLoading && <Skeleton className="h-24 w-full" />}
                {data?.offers.length === 0 && <p className="text-body text-muted-foreground">No matched retailer offers for this part.</p>}
                {data?.offers.map((o, i) => <OfferCard key={i} offer={o} partName={selected.part_name} />)}
              </section>

              {descOffer?.description && (
                <Section title="Description">
                  <p className="whitespace-pre-line text-body text-muted-foreground">{descOffer.description}</p>
                </Section>
              )}

              {specOffer && (
                <Section title={`Specifications · ${SOURCE_LABEL[specOffer.o.source] ?? specOffer.o.source}`}>
                  <dl className="grid grid-cols-1 gap-x-6 gap-y-0 sm:grid-cols-2">
                    {specOffer.specs.map(([k, v], i) => (
                      <div key={i} className="flex justify-between gap-3 border-b border-border/60 py-1.5">
                        <dt className="text-micro text-muted-foreground">{k}</dt>
                        <dd className="text-right text-micro font-medium">{v}</dd>
                      </div>
                    ))}
                  </dl>
                </Section>
              )}

              {featOffer && (
                <Section title="Features">
                  <ul className="flex list-disc flex-col gap-1 pl-5 text-body text-muted-foreground marker:text-primary">
                    {featOffer.feats.map((f, i) => <li key={i}>{f}</li>)}
                  </ul>
                </Section>
              )}

              {data && data.estimate.length > 0 && (
                <Section title="RepairPal estimate">
                  <div className="overflow-hidden rounded-lg border">
                    {data.estimate.map((e, i) => (
                      <div key={i} className="flex items-center justify-between gap-3 border-b px-3 py-2 last:border-0 even:bg-surface-sunk/40">
                        <div className="min-w-0">
                          <div className="truncate text-body font-medium">{e.operation}</div>
                          <div className="text-micro text-muted-foreground">
                            {e.position ?? "—"}{e.part_position && e.part_position !== "N/A" ? ` · part: ${e.part_position}` : ""}
                            {e.quantity ? ` · qty ${e.quantity}` : ""}
                          </div>
                        </div>
                        <div className="text-right">
                          <div className="text-body tabular-nums">{range(e.price_low, e.price_high)}</div>
                          <div className="text-micro text-muted-foreground">labor {range(e.labor_low, e.labor_high)}</div>
                        </div>
                      </div>
                    ))}
                  </div>
                  {footnotes.length > 0 && (
                    <ul className="mt-1 flex flex-col gap-1">
                      {footnotes.map((f, i) => (
                        <li key={i} className="text-micro leading-snug text-muted-foreground">{f}</li>
                      ))}
                    </ul>
                  )}
                </Section>
              )}
            </div>
          </>
        )}
      </SheetContent>
    </Sheet>
  );
}
