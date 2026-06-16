"""
Raw zone writer + image sidecar fetch — the toy that MIRRORS production S3.

Local directories are laid out exactly like the future S3 prefixes, so the only
prod diff is `file://` -> `s3://` and SQLite -> Postgres:

    data/raw/source=<src>/dt=<YYYY-MM-DD>/<kind>-<runid>.jsonl   # = s3://…/raw/
    data/images/<source>/<asset>.<ext>                          # = s3://…/images/
    data/curated/inventory.db                                   # built by load.py

Design rules (data-lake / medallion):
- Raw is IMMUTABLE, APPEND-ONLY, and SOURCE-PURE — one JSON document per line
  (JSONL). Never one-file-per-document (millions of tiny objects) and never a
  merged blob. Each line is self-describing (source/kind/scraped_at + a natural
  key) so the loader is idempotent with no external context.
- Images are SIDECAR OBJECTS, content-addressed by asset id — the row carries an
  `image_key`, never the bytes. The loader inlines them (toy) or stores the S3
  URL (prod).
- MERGE happens in load.py (the S3->DB job), never here.
"""
from __future__ import annotations
import hashlib
import json
import os
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

DATA_ROOT = Path(os.environ.get("SCRAPER_DATA", Path(__file__).resolve().parent.parent / "data"))
RAW = DATA_ROOT / "raw"
IMAGES = DATA_ROOT / "images"
CURATED = DATA_ROOT / "curated"


def _utc(fmt: str) -> str:
    return datetime.now(timezone.utc).strftime(fmt)


class RawWriter:
    """Append-only JSONL writer, partitioned `source=<src>/dt=<date>`. One instance
    per scrape run; `runid` stamps the batch file so concurrent/!repeat runs don't
    clobber each other (immutable batches)."""

    def __init__(self, runid: Optional[str] = None):
        self.runid = runid or _utc("%H%M%S")
        self.dt = _utc("%Y-%m-%d")
        self._files: dict = {}
        self.counts: dict = {}

    def _fh(self, source: str, kind: str):
        key = (source, kind)
        if key not in self._files:
            d = RAW / f"source={source}" / f"dt={self.dt}"
            d.mkdir(parents=True, exist_ok=True)
            self._files[key] = open(d / f"{kind}-{self.runid}.jsonl", "a")
        return self._files[key]

    def write(self, source: str, kind: str, record: dict) -> None:
        """Append one self-describing envelope (source/kind/scraped_at + record)."""
        env = {"source": source, "kind": kind, "scraped_at": _utc("%Y-%m-%dT%H:%M:%SZ"), **record}
        self._fh(source, kind).write(json.dumps(env, separators=(",", ":")) + "\n")
        self.counts[(source, kind)] = self.counts.get((source, kind), 0) + 1

    def close(self) -> None:
        for f in self._files.values():
            f.close()
        self._files.clear()

    def __enter__(self) -> "RawWriter":
        return self

    def __exit__(self, *exc) -> None:
        self.close()


_CT_EXT = {"image/webp": ".webp", "image/jpeg": ".jpg", "image/jpg": ".jpg",
           "image/png": ".png", "image/gif": ".gif", "image/avif": ".avif", "image/svg+xml": ".svg"}


def _ext_for(content_type: Optional[str], url: str) -> str:
    """Real extension from the response Content-Type (the URL path is unreliable —
    NAPA's Scene7 URLs carry no extension and serve WebP)."""
    ct = (content_type or "").split(";")[0].strip().lower()
    if ct in _CT_EXT:
        return _CT_EXT[ct]
    return os.path.splitext(urllib.parse.urlparse(url).path)[1].lower() or ".img"


def fetch_image(source: str, image_url: Optional[str], asset_id: Optional[str] = None) -> Optional[str]:
    """Download an image into the sidecar object store, content-addressed by asset id.
    The extension comes from the response Content-Type (so Scene7 WebP -> .webp, not
    .img). Returns the `image_key` (path relative to images/), or None. Idempotent:
    if the asset already exists under ANY extension, reuse it (no re-fetch)."""
    if not image_url:
        return None
    stem = str(asset_id) if asset_id else hashlib.sha1(image_url.encode()).hexdigest()[:16]
    src_dir = IMAGES / source
    existing = next(iter(sorted(src_dir.glob(stem + ".*"))), None) if src_dir.exists() else None
    if existing:
        return f"{source}/{existing.name}"
    try:
        req = urllib.request.Request(image_url, headers={"User-Agent": "Mozilla/5.0"})
        resp = urllib.request.urlopen(req, timeout=30)
        data = resp.read()
        ext = _ext_for(resp.headers.get("Content-Type"), image_url)
    except Exception:
        return None
    name = stem + ext
    src_dir.mkdir(parents=True, exist_ok=True)
    (src_dir / name).write_bytes(data)
    return f"{source}/{name}"


# ---- envelope builders (dataclass -> raw record) --------------------------

def _jsonify(v):
    """Stringify a dict/list value for a flat envelope field; pass scalars through."""
    if v is not None and not isinstance(v, (str, int, float)):
        return json.dumps(v, separators=(",", ":"))
    return v


def offer_record(offer, vehicle, fetch_images: bool = True) -> dict:
    """Build an `offer` envelope from an Offer dataclass.

    The vehicle is keyed by canonical YMM (year/make/model) PLUS the SOURCE-NATIVE id
    (NAPA application_id / AutoZone {makeId,...}) — never a RepairPal `base_vehicle`
    borrowed across sources. The full source payload is kept under `raw`, so the raw
    zone loses nothing; the flat fields are convenience. Downloads the image sidecar
    and embeds its `image_key`. Fitment natural key = source | YMM | part_number;
    part identity natural key = source | part_number."""
    raw = offer.raw or {}
    asset = raw.get("primary_image") or raw.get("itemId") or offer.part_number
    image_key = fetch_image(offer.source, offer.image_url, asset) if fetch_images else None
    source_vehicle_id = {
        "napa": vehicle.application_id,
        "autozone": vehicle.az_ids,
        "repairpal": vehicle.base_vehicle,
    }.get(offer.source)
    return {
        "year": vehicle.year, "make": vehicle.make, "model": vehicle.model,
        "source_vehicle_id": _jsonify(source_vehicle_id),
        "part_name": offer.part_name,
        "part_number": offer.part_number,
        "pid": offer.pid,
        "brand": offer.brand,
        "title": offer.title,
        "description": offer.description,
        "attributes": offer.attributes,
        "price": offer.price,
        "list_price": offer.list_price,
        "core_price": offer.core_price,
        "url": offer.url,
        "fitment": _jsonify(offer.fitment),
        "position": offer.position,
        "image_url": offer.image_url,
        "image_key": image_key,
        "raw": raw,
    }


def estimate_record(vehicle, est, operation: Optional[dict] = None,
                    zip_code: Optional[str] = None) -> dict:
    """Build an `estimate` envelope from a RepairPal Estimate variant (one per
    vehicle+operation+position), with itemized parts nested in the same document.
    `operation` is the RepairPal operation dict ({id, name, category}) that names
    the service — the Estimate dataclass itself only carries position/labor/parts."""
    op = operation or {}
    return {
        "base_vehicle": vehicle.base_vehicle,
        "year": vehicle.year, "make": vehicle.make, "model": vehicle.model,
        "operation_id": op.get("id"),
        "operation": op.get("name"),
        "category": op.get("category"),
        "position": est.position,
        "labor_low": est.labor_low, "labor_high": est.labor_high,
        "total_low": est.total_low, "total_high": est.total_high,
        "zip": zip_code,
        "parts": [{"part_name": p.name, "quantity": p.quantity,
                   "price_low": p.price_low, "price_high": p.price_high}
                  for p in (est.parts or [])],
    }
