"""
NAPA — by-vehicle fitment offers + PDP true price.

- YMM resolve + fitment offers run on NAPA's BloomReach/genpt API (api.genpt.com):
  header-gated but NOT anti-bot/JA4-protected, so they use plain HTTP.
- The DISPLAYED price is NOT the genpt `sale_price` (a wholesale figure ~25-40% low);
  the real price is the PDP `actualPrice`, behind Cloudflare → fetched via Firefox.
Contracts: napa/docs/FITMENT.md, ENDPOINTS.md, DATA_SHAPE.md.
"""
from __future__ import annotations
import re
import time
import urllib.parse
from ..transport import http_json
from ..browser import Browser
from ..antibot import turnstile
from ..models import Vehicle, Offer

GENPT = "https://api.genpt.com/discovery/api/v1/core/"
# Adobe Scene7 image CDN (unprotected, no rate limit) — keyed by the `primary_image` asset id.
SCENE7 = "https://media.napaonline.com/is/image/GenuinePartsCompany/{}?wid=400&hei=400&fit=constrain"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/149.0.0.0 Safari/537.36")
_BASE_HEADERS = {
    "User-Agent": UA, "Accept": "*/*", "Origin": "https://www.napaonline.com",
    "x-gpc-clientid": "NOL", "x-gpc-experimentid": "NO_EXPERIMENT", "x-gpc-storeid": "Store900001025",
}
SEARCH_HEADERS = {**_BASE_HEADERS, "x-gpc-requestid": "scraper", "x-gpc-service": "SEARCH",
                  "Referer": "https://www.napaonline.com/en/search?referer=v2"}
YMM_HEADERS = {**_BASE_HEADERS, "X-GPC-Service": "YMM", "Referer": "https://www.napaonline.com/"}

FIT_FL = ("pid,title,brand,sale_price,part_number,field_sku,product_line,universal,part_type,"
          "priced_from,priced_to,primary_image,url,engine,sub_model,application_title,"
          "description,features,specification_attributes")


def _norm(s) -> str:
    """Alnum-only lowercase — matches the validated ymm_resolve normalizer so
    'F-150' == 'F150' and 'Mercedes-Benz' == 'Mercedes Benz'."""
    return "".join(c for c in (s or "").lower() if c.isalnum())


def _q(s) -> str:
    return urllib.parse.quote(str(s), safe="")


def _fq(s) -> str:
    """Encode an fq/efq VALUE the way genpt expects: encode ':' '"' space; keep | ( ) OR literal."""
    return str(s).replace(":", "%3A").replace('"', "%22").replace(" ", "%20")


# ---- YMM resolve (genpt YMM index, GET) -----------------------------------

def _ymm(efq: str, facet_field: str | None, rows: int, fl: str):
    params = {
        "domain_key": "napaonline_en_cpb", "account_id": "6480", "request_id": "ymm",
        "_br_uid_2": "_br_uid_2_unavailable", "url": "https://www.napaonline.com/",
        "request_type": "search", "search_type": "keyword", "rows": str(rows), "start": "0",
        "fl": fl, "q": "*", "efq": efq, "sort": "rank+asc",
    }
    if facet_field is not None:
        params["facet.field"] = facet_field
        params[f"f.{facet_field or 'model'}.facet.limit"] = "999"
    url = GENPT + "?" + urllib.parse.urlencode(params)
    return http_json(url, headers=YMM_HEADERS)["data"] or {}


def resolve(vehicle: Vehicle) -> Vehicle:
    """(year, make, model) -> application_id via the genpt YMM facet cascade."""
    makes_resp = _ymm(f'year:"{vehicle.year}"', "make", 0, "pid")
    facet = (makes_resp.get("facet_counts") or {}).get("facet_fields") or {}
    make_names = [m["name"] for m in (facet.get("make") or [])]
    nm = _norm(vehicle.make)
    mk = next((c for c in make_names if _norm(c) == nm), None)
    if not mk:
        mk = next((c for c in make_names if _norm(c).startswith(nm) or nm.startswith(_norm(c))), None)
    if not mk:
        return vehicle
    fl = "item_id,year,make,make_id,model,model_id,vehicle_type,vehicle_type_id"
    docs = (_ymm(f'year:"{vehicle.year}" AND make:"{mk}"', "", 99, fl).get("response") or {}).get("docs") or []
    nmod = _norm(vehicle.model)
    best = next((d for d in docs if _norm(d.get("model")) == nmod), None)
    if not best:
        best = next((d for d in docs if _norm(d.get("model")).startswith(nmod) or nmod.startswith(_norm(d.get("model")))), None)
    if best:
        vehicle.application_id = best.get("item_id")
        vehicle.napa_make = mk            # resolved NAPA make/model (for fq fidelity)
        vehicle.napa_model = best.get("model")
    return vehicle


# ---- by-vehicle fitment offers (genpt product index, POST) ----------------

def offers(vehicle: Vehicle, query: str, rows: int = 12, exact_only: bool = True) -> list[Offer]:
    """Fit-confirmed NAPA offers for a vehicle + part-type query. Price is genpt
    sale_price (NOT the displayed price — use price() for that)."""
    if vehicle.application_id is None:
        resolve(vehicle)
    app = vehicle.application_id
    if not app:
        return []
    parts = [
        "site=us", f"fl={_q(FIT_FL)}", "_br_uid_2=_br_uid_2_unavailable", "request_id=fitment",
        "request_type=search", "search_type=keyword", "domain_key=napaonline",
        f"url={_q('https://www.napaonline.com/en/search?referer=v2')}", f"q={_q(query)}",
        "efq=" + _fq(f"applications:{app} OR applications:0_0_0_0"),
        "fq=" + _fq(f'make:"{vehicle.napa_make or vehicle.make}" OR "All"'),
        "fq=" + _fq(f'year:"{vehicle.year}" OR "All"'),
        "fq=" + _fq(f'model:"{vehicle.napa_model or vehicle.model}" OR "All"'),
    ]
    if exact_only:
        parts.append("fq=" + _fq('universal|Fitment|||:("Exact Fit")'))
    parts += ["view_id=FRE", 'efq=dc:"FRE"', f"rows={rows}", "start=0", "sort=relevance+asc"]
    url = GENPT + "?" + "&".join(parts)
    resp = http_json(url, method="POST", headers=SEARCH_HEADERS, body=b"")
    docs = ((resp.get("data") or {}).get("response") or {}).get("docs") or []
    out = []
    for d in docs:
        pt = d.get("part_type")
        asset = d.get("primary_image")
        pid = d.get("pid")
        desc = "\n\n".join(x for x in (d.get("description"), d.get("features")) if x) or None
        out.append(Offer(
            source="napa", part_name=query, part_number=d.get("part_number"), pid=pid,
            brand=d.get("brand"), title=d.get("title"),
            description=desc, attributes=d.get("specification_attributes"),
            # genpt sale_price is WHOLESALE -> list_price; the real displayed price is the
            # PDP actualPrice, filled in by price() during the browser phase.
            list_price=d.get("sale_price") or d.get("priced_from"), price=None,
            # genpt returns url=null; the PDP URL is deterministic from the pid.
            url=d.get("url") or (f"https://www.napaonline.com/en/p/{pid}" if pid else None),
            fitment=(pt[0] if isinstance(pt, list) and pt else pt),
            image_url=(SCENE7.format(asset) if asset else None), raw=d,
        ))
    return out


# ---- PDP true price (Cloudflare → Firefox) --------------------------------

def price(b: Browser, pid: str) -> float | None:
    """The DISPLAYED price from the PDP (actualPrice), via Firefox.

    Navigates the PDP DIRECTLY (so Cloudflare clears on the PDP itself, not just
    the home page), waits out the challenge, then reads the price from the rendered
    page HTML with a regex tolerant of escaped quotes and {"amount":N} nesting.
    """
    # Clear Cloudflare on the napaonline.com origin first (validated path), then
    # in-page fetch the RAW PDP document — the price keys live in the server
    # payload, NOT the post-hydration DOM (page.content()).
    if "napaonline.com" not in (b.page.url or ""):
        try:
            b.page.goto("https://www.napaonline.com/", wait_until="commit", timeout=90000)
        except Exception:
            pass
    # Clear the Cloudflare interstitial if one is served (Turnstile checkbox). This
    # grants cf_clearance for the origin, so the in-page PDP fetch below returns the
    # real document instead of a 403 challenge. No-op if not challenged.
    turnstile.solve(b.page)
    res = b.fetch_text("/en/p/" + pid, credentials="include")
    if res.get("status") != 200:
        return None
    html = res.get("text") or ""
    # validated FLAT pattern (reprice_napa.cjs, produced 90 real prices):
    #   "actualPrice":188.99  or  "actualPrice":"188.99"
    for key in ("actualPrice", "sellingPrice", "basePrice"):
        m = re.search(r'"' + key + r'"\s*:\s*"?([0-9][0-9.]*)', html)
        if m:
            return float(m.group(1))
    return None
