"""
AutoZone — by-vehicle offers + prices. PROTECTED (Akamai on the shelf API,
DataDome on the price endpoint), so it runs through the Firefox `Browser`:
- VCFG resolve + product shelf via JA4-clean in-page fetch (Akamai).
- Price via the ORGANIC XHR fired by navigating the product page (DataDome). If a
  slider is served, solve it first. Contract: napa/docs/AUTOZONE.md.
"""
from __future__ import annotations
import json
import re
import time
from ..browser import Browser
from ..antibot import datadome
from ..models import Vehicle, Offer

SEARCH = "https://external-api.autozone.com/sls/pd/product-browse-search/v1/products/search"
SHELF = "https://external-api.autozone.com/sls/pd/product-browse-search/v1/product-shelves"


def _settle(page, tries: int = 10) -> None:
    """Wait out an Akamai/DataDome interstitial after a `commit` navigation."""
    for _ in range(tries):
        t = (page.title() or "").lower()
        if "just a moment" not in t and "access denied" not in t:
            return
        time.sleep(2)

VCFG = ("https://external-api.autozone.com/sls/pd/"
        "product-discovery-vehicle-configuration-lookup-bs/v1")
COMMON = ("country=USA&customerType=B2C&salesChannel=ECOMM&type=Car%20%26%20Truck"
          "&isPartProOnlyVehicle=false&preview=false")
H = {"accept": "application/json", "x-requested-by": "MF", "sales-channel": "AZRMFWEB"}


def resolve(b: Browser, vehicle: Vehicle) -> Vehicle:
    """YMM -> AutoZone {makeId, modelId, vehicleTypeId} via the (Akamai) VCFG API."""
    try:
        b.page.goto("https://www.autozone.com/brakes-and-traction-control/brake-pads",
                    wait_until="commit", timeout=90000)
    except Exception:
        pass
    _settle(b.page)
    time.sleep(2)
    mk = b.fetch_json(f"{VCFG}/vehicle-makes?{COMMON}&year={vehicle.year}", headers=H, credentials="omit")
    makes = []
    if mk["data"]:
        makes = (mk["data"].get("popularMakes") or []) + (mk["data"].get("otherMakes") or [])
    m = next((x for x in makes if x["makeName"].lower() == vehicle.make.lower()), None)
    if not m:
        return vehicle
    md = b.fetch_json(f"{VCFG}/vehicle-models?{COMMON}&year={vehicle.year}&makeId={m['makeId']}&transitionPhase=false",
                      headers=H, credentials="omit")
    models = []
    if md["data"]:
        models = (md["data"].get("models") or md["data"].get("popularModels") or []) + (md["data"].get("otherModels") or [])
    mo = next((x for x in models if (x.get("modelName") or "").lower() == vehicle.model.lower()), None)
    if mo:
        vehicle.az_ids = {"makeId": m["makeId"], "modelId": mo.get("modelId") or mo.get("id"),
                          "vehicleTypeId": mo.get("vehicleTypeId")}
    return vehicle


def offers(b: Browser, vehicle: Vehicle, query: str, rows: int = 12) -> list[Offer]:
    """By-vehicle AutoZone offers (shelf API): search -> seoUrl -> partGroupId -> shelf."""
    if not vehicle.az_ids:
        resolve(b, vehicle)
    if not vehicle.az_ids:
        return []
    s = b.fetch_json(SEARCH, method="POST", headers={**H, "content-type": "application/json"},
                     body=json.dumps({"country": "USA", "customerType": "B2C", "salesChannel": "ECOMM",
                                      "pageNumber": 1, "recordsPerPage": 6, "storeId": "6997",
                                      "preview": False, "searchText": query}), credentials="omit")
    seo = (s["data"] or {}).get("redirectUrl")
    if not seo:
        return []
    try:
        b.page.goto("https://www.autozone.com" + seo, wait_until="commit", timeout=90000)
    except Exception:
        pass
    _settle(b.page)
    time.sleep(2)
    pgid = b.page.evaluate(
        """() => { try {
            const d = JSON.parse(document.getElementById('__NEXT_DATA__').textContent);
            for (const q of d.props.pageProps.dehydratedState.queries)
                if (q.queryKey && q.queryKey[0] === 'productshelf-results') return q.queryKey[1].partGroupId;
            return null; } catch (e) { return null; } }"""
    )
    if not pgid:
        return []
    az = vehicle.az_ids
    url = (f"{SHELF}?country=USA&customerType=B2C&salesChannel=ECOMM&preview=false"
           f"&experimentId=elasticsearch&seoUrl={seo}&partGroupId={pgid}&storeId=6997&recordsPerPage={rows}"
           f"&year={vehicle.year}&makeId={az['makeId']}&modelId={az['modelId']}&vehicleTypeId={az['vehicleTypeId']}")
    sh = b.fetch_json(url, headers=H, credentials="omit")
    recs = ((sh["data"] or {}).get("productShelfResults") or {}).get("skuRecords") or []
    out = []
    for r in recs:
        attrs = r.get("productAttributes") or r.get("topAttributes")
        out.append(Offer(
            source="autozone", part_name=query, part_number=r.get("partNumber"),
            pid=str(r["itemId"]) if r.get("itemId") is not None else None,
            brand=r.get("brandName"), title=r.get("itemDescription"),
            # shelf carries specs (productAttributes); the marketing bullets
            # (featuresAndBenefits) live on the PDP — see details().
            attributes=json.dumps(attrs, separators=(",", ":")) if attrs else None,
            url=r.get("productDetailsPageUrl"), fitment=r.get("vehicleFitment"),
            position=r.get("location"), image_url=r.get("productImageUrl"), raw=r))
    return out


def prices(b: Browser, item_ids: list, store: str = "6997") -> dict:
    """Batch-fetch displayed prices for MANY SKUs in ONE DataDome-gated call. Returns
    `{itemId: {retailPrice, totalPrice, corePrice}}`. The current page must already be
    on autozone.com (its nav set the DataDome cookie). One call per category prices
    every offer — far cheaper than one PDP visit per SKU."""
    ids = ",".join(str(i) for i in item_ids if i)
    if not ids:
        return {}
    direct = b.fetch_json(
        f"https://www.autozone.com/ecomm/b2c/v1/browse/skus/price/{ids}?storeNumber={store}",
        headers={**H, "useinventoryqohservice": "true"}, credentials="include")
    data = direct.get("data") if isinstance(direct.get("data"), list) else None
    return {str(x.get("skuId")): {"retailPrice": x.get("retailPrice"),
                                  "totalPrice": x.get("totalPrice"),
                                  "corePrice": x.get("corePrice")}
            for x in (data or []) if x.get("skuId") is not None}


def details(b: Browser, product_url: str) -> dict:
    """Navigate a PDP and pull the marketing description the shelf omits:
    `featuresAndBenefits` (+ productAttributes/warranty) from the embedded
    `productDetailsAces` query. One page nav per SKU — use sparingly (DataDome)."""
    url = product_url if product_url.startswith("http") else "https://www.autozone.com" + product_url
    try:
        b.page.goto(url, wait_until="commit", timeout=90000)
    except Exception:
        pass
    _settle(b.page)
    time.sleep(1.5)
    return b.page.evaluate(
        """() => { try {
            const d = JSON.parse(document.getElementById('__NEXT_DATA__').textContent);
            const q = d.props.pageProps.dehydratedState.queries.find(
                q => q.queryKey && q.queryKey[0] === 'productDetailsAces');
            const p = q && q.state && q.state.data && q.state.data.product;
            if (!p) return {};
            return {featuresAndBenefits: p.featuresAndBenefits || null,
                    productAttributes: p.productAttributes || null,
                    warranty: p.warranty || null};
        } catch (e) { return {}; } }""") or {}


def price(b: Browser, product_url: str, item_id: str, solve_slider: bool = True) -> Offer | None:
    """Navigate a product page and capture the organic DataDome-gated price XHR,
    solving the slider first if one is served. `item_id` is the AutoZone SKU/price
    id (shelf `itemId`), `product_url` a /p/... path or full URL.

    The response body is parsed INSIDE the handler (it's only buffered while the
    response is live); we never store the Response object. Organic mouse wander
    before reading helps DataDome's behavioral signal even without a slider.
    """
    captured: dict = {}

    def _on_resp(r):
        if "/browse/skus/price/" in r.url:
            try:
                captured["data"] = json.loads(r.text())
            except Exception:
                pass

    def _scroll():
        # the related-SKU price XHR is LAZY — scrolling triggers it
        for _ in range(2):
            b.page.mouse.wheel(0, 1500)
            time.sleep(2.5)

    b.page.on("response", _on_resp)
    try:
        url = product_url if product_url.startswith("http") else "https://www.autozone.com" + product_url
        try:
            b.page.goto(url, wait_until="commit", timeout=90000)  # commit: survive interstitial/redirect aborts
        except Exception:
            pass
        _settle(b.page)
        datadome._wander(b.page, 4)
        _scroll()

        if solve_slider:
            frame = None
            for _ in range(5):
                frame = datadome._captcha_frame(b.page)
                if frame:
                    break
                time.sleep(1.2)
            if frame and datadome._safe(lambda: frame.query_selector(".slider")):
                if datadome.solve(b.page, target_domain="autozone.com")["solved"]:
                    captured.clear()
                    try:
                        b.page.goto(url, wait_until="commit", timeout=60000)
                    except Exception:
                        pass
                    _settle(b.page)
                    _scroll()

        # PRIMARY: direct price fetch — the page nav set the DataDome cookie, so the
        # scripted call with credentials:include now succeeds (validated autozone_scrape.cjs).
        # Falls back to the organically-captured XHR if the direct call is blocked.
        direct = b.fetch_json(
            f"https://www.autozone.com/ecomm/b2c/v1/browse/skus/price/{item_id}?storeNumber=6997",
            headers={**H, "useinventoryqohservice": "true"}, credentials="include")
        ddata = direct.get("data") if isinstance(direct.get("data"), list) else None
        data = ddata or captured.get("data")
        if not data:
            return None
        rec = next((x for x in data if str(x.get("skuId")) == str(item_id)), None)
        if not rec:
            return None  # itemId not in the batch — don't return a wrong SKU's price
        return Offer(source="autozone", part_number=str(item_id),
                     price=rec.get("retailPrice") or rec.get("totalPrice"),
                     list_price=rec.get("totalPrice"), url=url, raw=rec)
    finally:
        b.page.remove_listener("response", _on_resp)
