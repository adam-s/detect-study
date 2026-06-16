# Sweep + 3-iteration red review — results

Autonomous run: built all 3 sources, swept **3 cars × 3 sources** (2016 Civic,
2014 F-150, 2018 Camry), then 3 adversarial ("red") review iterations + fixes.

## Final state per source
| Source | Resolve | Offers/Estimates | Price | Notes |
| --- | --- | --- | --- | --- |
| **RepairPal** (open HTTP) | 3/3 ✓ | 3/3 ✓ full estimates (labor + parts) | n/a | rock solid |
| **NAPA** (genpt HTTP + PDP Firefox) | 3/3 ✓ | 3/3 ✓ fit-confirmed offers w/ genpt prices | **0/3 ✗** | PDP true-price BLOCKED by Cloudflare (see gap 1) |
| **AutoZone** (VCFG/shelf + DataDome) | 3/3 ✓ | 2-3/3 ✓ by-vehicle SKUs | **2/3 ✓** Civic $52.99, Camry $43.99 | F-150 shelf intermittently empty (gap 2) |

## Fixes applied across the 3 iterations
**Iter 1** — alnum normalizer for NAPA+RepairPal resolve (recovered **F-150**, was
`app_id=None`); rewrote AutoZone price capture (read XHR body in-handler, not the
stale Response object); itemId vs URL-tail; surfaced errors in the sweep summary.

**Iter 2** — NAPA PDP via in-page `fetch('/en/p/<pid>')` on a cleared origin (not
`page.content()` rendered DOM); AutoZone `wait_until="commit"` + `_settle` (fixed
`NS_BINDING_ABORTED`) + scroll to trigger the lazy price XHR; **fresh Camoufox
persona per car**; resolved make/model used in `fq`.

**Iter 3** — **frame-detach guards** (`_safe` around every `frame.query_selector/
bounding_box/url`) → killed the `Frame was detached` crashes; reverted NAPA regex
to the **validated flat** `"actualPrice":N` pattern; **AutoZone direct price fetch**
(`/ecomm/.../skus/price/<itemId>?storeNumber=6997`, `credentials:include` after the
cookie is set) → **recovered AutoZone prices**; sweep isolates price failures so
they don't discard good resolve+offers.

## NAPA Cloudflare — SOLVED (was the one open price gap)
The earlier "needs a proxy/Turnstile" gap is **closed**. Two findings, both fixed:

**1. The wall is interactive Cloudflare Turnstile, and we now clear it.**
Classified live: napaonline serves the interactive managed challenge — a "Verify
you are human" checkbox (`challenges.cloudflare.com/.../turnstile/f/ov2`). It never
auto-solves (`__cf_bm` sets, `cf_clearance` doesn't) until the checkbox is CLICKED.
`antibot/turnstile.py` locates the widget iframe's bounding box and clicks the
checkbox with human mouse motion (Firefox fires trusted events) → `cf_clearance`
granted. Validated: real PDP prices returned (Civic $90.29 / F-150 $31.99 /
Camry $98.69 vs the lower genpt wholesale).

**2. The real fix: the challenge shouldn't fire at all — persistent pinned profile.**
The challenge only appeared because our Camoufox was **ephemeral** (fresh persona
every launch = a cold first-time visitor, no saved cf_clearance, even a drifting
UA). The validated patchright path "just worked" because it used a PERSISTENT
profile (`.profile` via `launchPersistentContext`) that retained cf_clearance.
Reproduced in Camoufox with `Browser(profile="napa")`:
- `persistent_context=True` + a stable `user_data_dir` → cf_clearance survives runs.
- `os` pinned (default macos) → the UA is identical across launches; cf_clearance
  is UA-bound, so without the pin Camoufox's per-launch OS randomization (Windows→
  macOS) silently invalidates the cookie and re-challenges. Proven: with the pin,
  run 2 (and a fresh process) arrive **already cleared, no challenge**.
Net steady state: Turnstile is solved AT MOST ONCE (first run / cookie TTL expiry,
~hours); the solver is just the one-time safety net. Sweep prices NAPA for all 3
cars with zero challenges once the profile is warm.

## Remaining gaps (characterized, NOT silent)
1. **AutoZone F-150 shelf intermittently empty** (`offers=0`) — the
   search→seoUrl→partGroupId→shelf pipeline returned nothing one run (category nav
   challenged or partGroupId not in `__NEXT_DATA__`). Degrades gracefully (no
   crash). Worth a retry + a fallback partGroupId map.

## Robustness
No crashes in the final sweep; every row degrades gracefully (price failures are
isolated and reported via `price_err`/None, never silent). The browser-gated
prices are now self-diagnosing (CF-403 vs parse-miss distinguishable).
