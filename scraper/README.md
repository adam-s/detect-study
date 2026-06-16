# camoufox_scraper

Python scraper for automotive **repair estimates + by-vehicle parts offers/prices**,
built on **Camoufox** (Firefox-based, C++-engine fingerprint). Encodes everything
validated this session against Cloudflare / Akamai / DataDome.

## Why this stack (validated)
- **Camoufox > Chrome/patchright** for these targets: engine-level fingerprint
  (undetectable by JS), passes WAFs far more often, and **never leaks SwiftShader
  headless**. Each launch is a **fresh persona** — which *is* the recovery for a
  flagged session (clear profile → fresh → warm history). No proxy needed at normal
  volume; proxies only when scaling to high concurrency.
- **Headless trips Cloudflare regardless of browser** → never run true headless.
  On Linux use `Browser(headless="virtual")` (built-in **Xvfb**); on macOS dev it
  runs headed. (`headless="auto"` picks the right one per OS.)
- **JA4 tiering:** open APIs (RepairPal, NAPA genpt) use plain HTTP; protected
  endpoints go through Firefox in-page `fetch()` (real Firefox TLS/JA4). The
  `Ja4GuardError` makes "protected over plain HTTP" a hard error.
- **DataDome slider:** solved with our **recorded human motion** scaled to the
  per-challenge DOM target (`humanize=False` so our trace drives it precisely).

## Layout
```
camoufox_scraper/
  browser.py        Camoufox wrapper: fresh persona, warm(), virtual-display headless,
                    optional pinned WebGL, JA4-clean fetch_json()
  transport.py      http_json() for open APIs + Ja4GuardError
  models.py         Vehicle / Offer / Estimate / Part
  antibot/
    datadome.py     validated slider solver (adaptive distance + recorded motion + cookie)
    human_drag.json        recorded human slider drag
    webgl_fingerprint.json captured real-Firefox WebGL (optional pin; must match persona OS)
  sources/
    repairpal.py    EMU estimates (open HTTP)
    autozone.py     VCFG resolve + shelf + DataDome-gated price (Firefox)
examples/scrape_civic.py
```

## Setup
```bash
python3 -m venv venv && source venv/bin/activate
pip install -r requirements.txt
python -m camoufox fetch          # downloads the ~200 MB Camoufox Firefox once
```

## Usage
```python
from camoufox_scraper import Browser, Vehicle, repairpal, autozone

veh = Vehicle(2016, "Honda", "Civic")
repairpal.resolve(veh)                       # open HTTP
print(repairpal.estimates(veh, operation=ops[0]["id"]))

with Browser(warm=True) as b:                # fresh Firefox persona + neutral history
    autozone.resolve(b, veh)                 # Akamai VCFG via JA4-clean fetch
    offer = autozone.price(b, "/p/.../1115958", sku="1115958")  # solves DataDome if served
```

## Server resources (measured)
- Disk: ~1 GB (Camoufox Firefox 611 MB + venv 245 MB; binary shared, not per-instance).
- RAM: ~1.4 GB per browser on a heavy page (less on light pages). Concurrency is RAM-bound.
- A **2–4 vCPU / 4–8 GB Linux box** handles normal volume: 1–2 Firefox instances for
  the protected work + the open-API HTTP tier (near-zero cost). Add **Xvfb** for
  `headless="virtual"`.

## Cracked-API contracts
The endpoint details live in `../napa/docs/` (API.md, ENDPOINTS.md, FITMENT.md,
AUTOZONE.md, DATA_SHAPE.md) and `../napa/docs/ANTIBOT_CONTROL.md`.
```
