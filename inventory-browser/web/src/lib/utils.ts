import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function money(v: number | null | undefined): string {
  if (v == null) return "—";
  return "$" + v.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
}

export function range(lo: number | null, hi: number | null): string {
  if (lo == null && hi == null) return "—";
  if (lo === hi || hi == null) return money(lo);
  if (lo == null) return money(hi);
  return `${money(lo)} – ${money(hi)}`;
}

/** NAPA part_type comes URL-encoded, possibly `Name|<id>` or `[["Name|id"]]`. */
export function cleanType(raw: string | null | undefined): string | null {
  if (!raw) return null;
  let s = raw.replace(/[[\]"']/g, "").split("|")[0].split(",")[0];
  try { s = decodeURIComponent(s); } catch { /* keep */ }
  s = s.trim();
  return s || null;
}

/** specification_attributes is a stringified array whose first item is a stringified
 *  object: `["{\"Material\":\"Aluminum\",…}"]`. -> [key,value][]. */
export function parseSpecs(raw: string | null | undefined): [string, string][] {
  if (!raw) return [];
  try {
    let v: unknown = JSON.parse(raw);
    if (Array.isArray(v)) v = v[0];
    if (typeof v === "string") v = JSON.parse(v);
    if (v && typeof v === "object") {
      return Object.entries(v as Record<string, unknown>)
        .filter(([, val]) => val != null && String(val).trim() && String(val) !== "N/A")
        .map(([k, val]) => [k, String(val)]);
    }
  } catch { /* ignore */ }
  return [];
}

/** features is a JSON array or a `;`-delimited string -> string[]. */
export function parseFeatures(raw: string | null | undefined): string[] {
  if (!raw) return [];
  try {
    const v = JSON.parse(raw);
    if (Array.isArray(v)) return v.map(String).map((s) => s.trim()).filter(Boolean);
  } catch { /* fall through */ }
  return String(raw).split(/;|•/).map((s) => s.trim()).filter(Boolean);
}

/** Best link to the retailer's product page (synthesizes a NAPA URL when the fitment
 *  offer didn't carry one). */
export function offerUrl(o: { url: string | null; source: string; product_id: string | null; part_number: string | null }): string | null {
  if (o.url) return o.url.startsWith("http") ? o.url : `https://www.autozone.com${o.url}`;
  if (o.source.startsWith("napa")) {
    if (o.product_id) return `https://www.napaonline.com/en/p/${o.product_id}`;
    if (o.part_number) return `https://www.napaonline.com/en/search?text=${encodeURIComponent(o.part_number)}`;
  }
  return null;
}
