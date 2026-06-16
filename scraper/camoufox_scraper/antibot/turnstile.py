"""
Cloudflare Turnstile solver — validated end-to-end against napaonline.com.

napaonline serves the INTERACTIVE managed challenge: a full-page "Just a moment..."
interstitial embedding a Turnstile "Verify you are human" checkbox (the
`challenges.cloudflare.com/.../turnstile/f/ov2` iframe). It does NOT auto-solve —
`__cf_bm` gets set but `cf_clearance` never does until the checkbox is CLICKED.

Firefox (Camoufox) fires trusted input events, so a human-style click on the
checkbox clears it. We locate the widget iframe's bounding box, organically move
the mouse to the checkbox (left-center, ~28px in), click, and wait for
`cf_clearance`. Same playbook as the DataDome slider: detect → human interaction.
"""
from __future__ import annotations
import random
import time

rand = random.uniform


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def _wander(page, n=5):
    x, y = rand(200, 1000), rand(200, 600)
    for _ in range(n):
        tx, ty = rand(200, 1100), rand(150, 650)
        steps = random.randint(10, 18)
        for s in range(1, steps + 1):
            k = s / steps
            page.mouse.move(x + (tx - x) * k + rand(-1, 1), y + (ty - y) * k + rand(-1, 1))
            time.sleep(rand(0.003, 0.011))
        x, y = tx, ty
        time.sleep(rand(0.1, 0.35))


def _widget_box(page):
    """Bounding box (CSS px) of the Turnstile widget iframe, via its frame element."""
    for f in page.frames:
        u = _safe(lambda f=f: f.url, "")
        if u and "challenges.cloudflare.com" in u:
            el = _safe(lambda f=f: f.frame_element())
            box = _safe(lambda el=el: el.bounding_box()) if el else None
            if box and box.get("width", 0) > 0:
                return box
    return None


def is_challenged(page) -> bool:
    """True if the page is currently showing the Cloudflare interstitial."""
    t = (_safe(lambda: page.title(), "") or "").lower()
    return "just a moment" in t or _widget_box(page) is not None


def cleared(page) -> bool:
    """True once Cloudflare has granted cf_clearance and left the interstitial."""
    names = {c["name"] for c in _safe(lambda: page.context.cookies(), []) or []}
    t = (_safe(lambda: page.title(), "") or "").lower()
    return ("cf_clearance" in names) and ("just a moment" not in t)


def solve(page, attempts: int = 4) -> bool:
    """Clear a Cloudflare Turnstile interstitial on the current page by clicking the
    checkbox like a human. Returns True once cf_clearance is granted (or if the page
    was never challenged). Safe to call unconditionally before a protected fetch."""
    for attempt in range(attempts):
        box = None
        for _ in range(12):
            if cleared(page):
                return True
            box = _widget_box(page)
            if box:
                break
            time.sleep(1.0)
        if cleared(page):
            return True
        if not box:
            time.sleep(2)
            continue

        # checkbox sits at the left-center of the widget (~28px in)
        cx = box["x"] + rand(24, 34)
        cy = box["y"] + box["height"] / 2 + rand(-3, 3)
        _wander(page, 4)
        sx, sy = rand(cx - 250, cx - 120), rand(cy - 140, cy + 140)
        page.mouse.move(sx, sy)
        for s in range(1, 22):
            k = s / 21
            page.mouse.move(sx + (cx - sx) * k + rand(-0.8, 0.8),
                            sy + (cy - sy) * k + rand(-0.8, 0.8))
            time.sleep(rand(0.004, 0.013))
        time.sleep(rand(0.12, 0.28))
        _safe(lambda: page.mouse.click(cx, cy, delay=int(rand(45, 110))))

        for _ in range(16):
            if cleared(page):
                return True
            time.sleep(1.0)
    return cleared(page)
