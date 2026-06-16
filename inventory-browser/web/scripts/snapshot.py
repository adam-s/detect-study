"""
Visual receipt for the inventory browser — screenshots key states so the UI can be
reviewed. Drives the live dev server (default :5182) with Camoufox (the scraper's
Firefox), saves PNGs to .snapshots/, and flags horizontal overflow + console errors.

Run (from inventory-browser/web), with the scraper venv that has camoufox/playwright:
    ../../scraper/.venv/bin/python scripts/snapshot.py
"""
from __future__ import annotations
import sys
from pathlib import Path

from camoufox.sync_api import Camoufox

BASE = "http://localhost:5182"
OUT = Path(__file__).resolve().parent.parent / ".snapshots"
OUT.mkdir(exist_ok=True)

SHOTS = [
    ("overview", "/"),
    ("filtered-civic-brakes", "/?make=Honda&model=Civic&year=2016&category=Brakes&sort=napa"),
    ("search-alternator", "/?q=alternator"),
]


def main() -> int:
    errors: list[str] = []
    with Camoufox(headless=True) as browser:
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.on("pageerror", lambda e: errors.append(f"PAGEERROR {e}"))

        for name, url in SHOTS:
            page.goto(BASE + url, wait_until="networkidle", timeout=30000)
            page.wait_for_timeout(1200)
            overflow = page.evaluate("document.documentElement.scrollWidth > window.innerWidth + 2")
            page.screenshot(path=str(OUT / f"{name}.png"))
            print(f"[shot] {name}{'  ⚠ H-OVERFLOW' if overflow else ''}")

        page.goto(BASE + "/?make=Honda&model=Civic&year=2016", wait_until="networkidle")
        page.wait_for_timeout(800)
        row = page.query_selector("tbody tr")
        if row:
            row.click()
            page.wait_for_timeout(1200)
            page.screenshot(path=str(OUT / "detail-panel.png"))
            print("[shot] detail-panel")
        else:
            print("[no rows to click]")

    print("console errors:", errors[:8] if errors else "none")
    return 0


if __name__ == "__main__":
    sys.exit(main())
