"""
DataDome slider solver — validated end-to-end this session (clears the challenge;
the downstream organic XHR then returns live data).

The three things that make it work:
1. Adaptive distance: the target is a DOM element (.sliderTarget), randomized per
   challenge → read sliderTarget.x - slider.x each time.
2. Organic mouse movement before the drag (DataDome counts session pointer activity).
3. Replay our RECORDED human motion (human_drag.json) scaled to the measured distance,
   with entropy + overshoot/settle/hold.
Then extract the granted `datadome` cookie from the /captcha/check 200 response and
apply it to the context. Verify success via the page's ORGANIC XHR, never a scripted
fetch (DataDome 403s scripted gated calls even when solved).
"""
from __future__ import annotations
import json
import random
import re
import time
from pathlib import Path

_TRACE = json.loads((Path(__file__).parent / "human_drag.json").read_text())
rand = random.uniform


def _safe(fn, default=None):
    """Run a frame/element op; DataDome swaps the captcha iframe, so a stale handle
    raises 'Frame was detached' — treat that as a soft miss, never a crash."""
    try:
        return fn()
    except Exception:
        return default


def _extract_drag():
    cur = best = None
    for e in _TRACE:
        if e["type"] == "down":
            cur = {"down": e, "moves": []}
        elif e["type"] == "move" and cur:
            cur["moves"].append(e)
        elif e["type"] == "up" and cur:
            cur["up"] = e
            cur["dx"] = e["cx"] - cur["down"]["cx"]
            if not best or abs(cur["dx"]) > abs(best["dx"]):
                best = cur
            cur = None
    return best


DRAG = _extract_drag()


def _captcha_frame(page):
    for f in page.frames:
        u = _safe(lambda f=f: f.url, "")
        if u and re.search(r"captcha-delivery|datadome", u, re.I):
            return f
    return None


def _wander(page, n=8):
    x, y = rand(200, 1000), rand(200, 700)
    for _ in range(n):
        tx, ty = rand(200, 1000), rand(200, 700)
        steps = random.randint(12, 22)
        for s in range(1, steps + 1):
            k = s / steps
            page.mouse.move(x + (tx - x) * k + rand(-1, 1), y + (ty - y) * k + rand(-1, 1))
            time.sleep(rand(0.003, 0.012))
        x, y = tx, ty
        time.sleep(rand(0.12, 0.42))


def _adaptive_drag(page, frame):
    h = _safe(lambda: frame.query_selector(".slider"))
    t = _safe(lambda: frame.query_selector(".sliderTarget"))
    hb = _safe(lambda: h.bounding_box()) if h else None
    if not hb:
        return None
    tb = _safe(lambda: t.bounding_box()) if t else None
    hx, hy = hb["x"] + hb["width"] / 2, hb["y"] + hb["height"] / 2
    D = (tb["x"] - hb["x"]) if tb else 220
    cx0, cy0 = DRAG["down"]["cx"], DRAG["down"]["cy"]
    scale = D / (DRAG["up"]["cx"] - cx0)
    ax, ay = rand(2, 40), rand(700, 860)
    page.mouse.move(ax, ay)
    for s in range(1, 25):
        k = s / 24
        page.mouse.move(ax + (hx - ax) * k + rand(-1, 1), ay + (hy - ay) * k + rand(-1, 1))
        time.sleep(rand(0.002, 0.007))
    time.sleep(rand(0.09, 0.19))
    page.mouse.down()
    time.sleep(rand(0.045, 0.095))
    prev = DRAG["down"]["t"]
    for m in DRAG["moves"]:
        page.mouse.move(hx + (m["cx"] - cx0) * scale + rand(-0.3, 0.3), hy + (m["cy"] - cy0) + rand(-0.25, 0.25))
        time.sleep(max(0, min(0.06, (m["t"] - prev) * scale / 1000)))
        prev = m["t"]
    page.mouse.move(hx + D + rand(3, 7), hy)
    time.sleep(rand(0.04, 0.09))
    page.mouse.move(hx + D, hy)
    time.sleep(rand(0.15, 0.34))
    page.mouse.up()
    time.sleep(rand(2.6, 3.6))
    return D


def solve(page, target_domain: str, attempts: int = 3) -> dict:
    """Solve a DataDome slider on `page` if present. On success applies the granted
    cookie to the context (scoped to target_domain). Returns {solved, cookie, distance}."""
    state = {"cookie": None}

    def on_resp(r):
        if "captcha/check" not in r.url:
            return
        try:
            body = r.text()
            try:
                cs = json.loads(body).get("cookie", body)
            except Exception:
                cs = body
            m = re.search(r"datadome=([^;]+)", cs)
            if m:
                state["cookie"] = m.group(1)
        except Exception:
            pass

    page.on("response", on_resp)
    distance = None
    try:
        _wander(page)
        for _ in range(attempts):
            frame = _captcha_frame(page)
            if not frame:
                time.sleep(2)
                continue
            if not _safe(lambda: frame.query_selector(".slider")):
                break  # block page (or detached), not a solvable slider
            distance = _safe(lambda: _adaptive_drag(page, frame))
            time.sleep(3)
            if state["cookie"]:
                break
        if state["cookie"]:
            _safe(lambda: page.context.add_cookies([{
                "name": "datadome", "value": state["cookie"],
                "domain": "." + target_domain, "path": "/", "secure": True, "sameSite": "Lax",
            }]))
        return {"solved": bool(state["cookie"]), "cookie": state["cookie"], "distance": distance}
    finally:
        _safe(lambda: page.remove_listener("response", on_resp))
