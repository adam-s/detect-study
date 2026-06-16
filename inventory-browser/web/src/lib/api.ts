// Typed API client — every response is runtime-validated with zod schemas that mirror
// the FastAPI Pydantic contract (api/app/schemas.py), itself ported from the reference
// inventory-browser. If the backend shape drifts, the parse throws here. One source of truth.
import { z } from "zod";

export const SOURCES = ["napa", "autozone"] as const;
export const SORTS = ["vehicle", "part", "rp_low", "rp_high", "napa", "az"] as const;

const num = z.number().nullable();
const str = z.string().nullable();

/** One inventory row = a (vehicle, part) with the RepairPal range + best NAPA/AutoZone offer. */
export const InventoryRow = z.object({
  base_vehicle: z.number(),
  year: z.number(),
  make: z.string(),
  model: z.string(),
  part_name: z.string(),
  category: str,
  rp_low: num,
  rp_high: num,
  qty: z.number().nullable(),
  napa_price: num,
  napa_part_number: str,
  napa_brand: str,
  napa_bv: num,
  az_price: num,
  az_part_number: str,
  az_brand: str,
  az_bv: num,
});
export type InventoryRow = z.infer<typeof InventoryRow>;

export const PartsResponse = z.object({
  total: z.number(),
  page: z.number(),
  limit: z.number(),
  rows: z.array(InventoryRow),
});
export type PartsResponse = z.infer<typeof PartsResponse>;

export const Facets = z.object({
  makes: z.array(z.string()),
  years: z.array(z.number()),
  categories: z.array(z.string()),
  models: z.array(z.string()),
  sources: z.array(z.string()),
});
export type Facets = z.infer<typeof Facets>;

export const Vehicle = z.object({
  base_vehicle: z.number(),
  year: z.number(),
  make: z.string(),
  model: z.string(),
});
export type Vehicle = z.infer<typeof Vehicle>;

export const Offer = z.object({
  source: z.string(),
  base_vehicle: z.number(),
  product_id: str,
  part_number: str,
  brand: str,
  title: str,
  price: num,
  list_price: num,
  product_line: str,
  per_car_qty: str,
  universal: str,
  part_type: str,
  description: str,
  features: str,
  specification_attributes: str,
  url: str,
  match_confidence: num,
  match_status: str,
  image_file: str,
  has_image: z.coerce.boolean(),
});
export type Offer = z.infer<typeof Offer>;

export const EstimateLine = z.object({
  operation: z.string(),
  category: str,
  position: str,
  labor_low: num,
  labor_high: num,
  variant_total_low: num,
  variant_total_high: num,
  footnotes: str,
  part_position: str,
  quantity: z.number().nullable(),
  price_low: num,
  price_high: num,
});
export type EstimateLine = z.infer<typeof EstimateLine>;

export const PartDetail = z.object({
  vehicle: Vehicle,
  part_name: z.string(),
  estimate: z.array(EstimateLine),
  offers: z.array(Offer),
  fits_vehicle_count: z.number(),
});
export type PartDetail = z.infer<typeof PartDetail>;

export type QueryBag = Record<string, string | number | undefined | null>;
export function partsQueryToSearch(q: QueryBag): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(q)) {
    if (v !== undefined && v !== null && v !== "") sp.set(k, String(v));
  }
  return sp.toString();
}

async function getJson<T>(url: string, schema: { parse: (d: unknown) => T }): Promise<T> {
  const r = await fetch(url);
  if (!r.ok) throw new Error(`${r.status} ${r.statusText} — ${url}`);
  return schema.parse(await r.json());
}

export const api = {
  facets: (q: QueryBag = {}) => getJson(`/api/facets?${partsQueryToSearch(q)}`, Facets),
  parts: (q: QueryBag) => getJson(`/api/parts?${partsQueryToSearch(q)}`, PartsResponse),
  part: (base_vehicle: number, part_name: string) =>
    getJson(`/api/part?base_vehicle=${base_vehicle}&part_name=${encodeURIComponent(part_name)}`, PartDetail),
  offerImageUrl: (part_name: string, source: string, base_vehicle: number) =>
    `/api/offer-image?part_name=${encodeURIComponent(part_name)}&source=${source}&base_vehicle=${base_vehicle}`,
};
