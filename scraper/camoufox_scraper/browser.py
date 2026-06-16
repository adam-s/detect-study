"""
Camoufox browser wrapper — the validated stealth substrate.

Encodes what we proved this session:
- Camoufox (Firefox, C++-engine fingerprint) passes WAFs far more than Chrome and
  doesn't leak SwiftShader headless. Ephemeral by default — each launch a FRESH
  persona — which is the "clear profile + start fresh" recovery for a flagged
  DataDome session (AutoZone). For Cloudflare-gated origins (NAPA) use a PERSISTENT
  profile instead: pass `profile=<name>`. The first run solves the Turnstile once;
  cf_clearance is saved to the profile and REUSED on later runs, so the challenge
  never reappears (this is exactly what the validated patchright `.profile` did).
  Persistence REQUIRES a stable UA — cf_clearance is UA-bound — so a profiled
  Browser pins `persona_os` (default macos) to keep the User-Agent identical across
  launches; without the pin Camoufox randomizes the OS and the saved cookie is
  rejected on the next run.
- Headless trips Cloudflare regardless of browser → never run true headless. On
  Linux use `headless="virtual"` (built-in Xvfb); on macOS dev run headed.
- `humanize=False` so OUR recorded-human motion drives the DataDome slider precisely.
- Optional: pin a captured real-Firefox WebGL (must match the persona OS).
- In-page `fetch()` is JA4/JA4H-clean (real Firefox TLS), for protected endpoints.
"""
from __future__ import annotations
import json
import platform
import random
import time
from pathlib import Path
from typing import Optional

from camoufox.sync_api import Camoufox

_HERE = Path(__file__).parent
WEBGL_FINGERPRINT = json.loads((_HERE / "antibot" / "webgl_fingerprint.json").read_text())

# Persistent personas live here (cf_clearance + cookies survive across runs).
PROFILE_ROOT = Path.home() / ".camoufox_scraper" / "profiles"

NEUTRAL_WARM = [
    "https://en.wikipedia.org/wiki/Disc_brake",
    "https://www.reddit.com/r/MechanicAdvice/",
    "https://www.bing.com/search?q=auto+parts",
]


def _default_headless() -> object:
    # Xvfb virtual display on Linux servers; headed on Mac/Win dev (no Xvfb).
    return "virtual" if platform.system() == "Linux" else False


class Browser:
    """Context manager around a fresh Camoufox persona.

    with Browser() as b:
        b.warm()                       # neutral history so the persona looks established
        b.page.goto("https://...")
        data = b.fetch_json(url)       # JA4-clean in-page fetch (protected endpoints)
    """

    def __init__(
        self,
        headless: object = "auto",
        warm: bool = False,
        pin_webgl: bool = False,
        proxy: Optional[dict] = None,
        geoip: bool = False,
        profile: Optional[str] = None,
        persona_os: str = "macos",
    ):
        self.headless = _default_headless() if headless == "auto" else headless
        self._warm_on_enter = warm
        self.pin_webgl = pin_webgl
        self.proxy = proxy
        self.geoip = geoip
        # profile -> a persistent, pinned persona (cf_clearance reuse). None -> ephemeral.
        self.profile = profile
        self.persona_os = persona_os
        self._cm = None
        self.browser = None      # Browser (ephemeral) or BrowserContext (persistent)
        self.context = None      # the BrowserContext (set in both modes)
        self.page = None

    def __enter__(self) -> "Browser":
        kwargs: dict = {"headless": self.headless, "humanize": False}
        if self.pin_webgl:
            # NB: only pin WebGL if it matches the persona OS; else let Camoufox
            # auto-generate consistent WebGL (its default is already real + WAF-safe).
            kwargs["config"] = dict(WEBGL_FINGERPRINT)
            kwargs["i_know_what_im_doing"] = True
        if self.proxy:
            kwargs["proxy"] = self.proxy
        if self.geoip:
            kwargs["geoip"] = True
        if self.profile:
            # Persistent persona: stable on-disk profile + pinned OS so the UA stays
            # identical across launches (cf_clearance is UA-bound). Solve the
            # Turnstile once; every later run arrives already-cleared.
            prof_dir = PROFILE_ROOT / self.profile
            prof_dir.mkdir(parents=True, exist_ok=True)
            kwargs["persistent_context"] = True
            kwargs["user_data_dir"] = str(prof_dir)
            kwargs["os"] = self.persona_os
        self._cm = Camoufox(**kwargs)
        handle = self._cm.__enter__()
        if self.profile:
            self.context = handle  # launch_persistent_context yields a BrowserContext
            self.page = self.context.pages[0] if self.context.pages else self.context.new_page()
        else:
            self.browser = handle
            self.context = self.browser
            self.page = self.browser.new_page()
        self.page.on("pageerror", lambda e: None)  # Firefox emits location-less errors
        if self._warm_on_enter:
            self.warm()
        return self

    def warm(self, urls: list[str] = NEUTRAL_WARM) -> None:
        """Browse neutral pages so a fresh persona looks like it has history."""
        for u in urls:
            try:
                self.page.goto(u, wait_until="domcontentloaded", timeout=60000)
            except Exception:
                pass
            time.sleep(random.uniform(0.8, 1.8))

    def fetch_json(self, url: str, method: str = "GET", headers: Optional[dict] = None,
                   body: Optional[str] = None, credentials: str = "include"):
        """JA4-clean JSON fetch run INSIDE Firefox (carries real Firefox TLS/HTTP2).
        The current page must be on the right origin for cookies/Origin to apply."""
        return self.page.evaluate(
            """async ({url, method, headers, body, credentials}) => {
                try {
                    const r = await fetch(url, {method, headers, body, credentials});
                    let data = null; try { data = await r.json(); } catch(e) {}
                    return {status: r.status, data};
                } catch(e) { return {status: 0, data: null}; }
            }""",
            {"url": url, "method": method, "headers": headers or {}, "body": body, "credentials": credentials},
        )

    def fetch_text(self, url: str, credentials: str = "include"):
        """In-page fetch returning the RAW response text (for HTML docs like the
        NAPA PDP, where the price lives in the server payload, not the rendered DOM)."""
        return self.page.evaluate(
            """async ({url, credentials}) => {
                try { const r = await fetch(url, {credentials});
                      return {status: r.status, text: await r.text()}; }
                catch (e) { return {status: 0, text: ''}; }
            }""",
            {"url": url, "credentials": credentials},
        )

    def __exit__(self, *exc):
        if self._cm:
            self._cm.__exit__(*exc)
