"""
Transport with the JA4 guard.

Open APIs (no network-fingerprinting) → plain HTTP (fast). Protected endpoints
behind Cloudflare/Akamai/DataDome → must go through the Firefox browser
(`Browser.fetch_json`), whose TLS (JA4) + HTTP/2 (JA4H) read as a real browser.
A python-requests JA4 with a browser UA is an instant flag, so `http_json` refuses
`protected=True`.
"""
from __future__ import annotations
import json
import urllib.request
import urllib.error


class Ja4GuardError(RuntimeError):
    pass


def http_json(url: str, method: str = "GET", headers: dict | None = None,
              body: bytes | None = None, protected: bool = False, timeout: int = 30):
    """Plain-HTTP JSON fetch — OPEN APIs only. Raises if used for a protected endpoint."""
    if protected:
        raise Ja4GuardError(
            f"Refusing protected request over plain HTTP (non-browser JA4): {url}. "
            f"Use Browser.fetch_json so it carries real Firefox's TLS fingerprint."
        )
    req = urllib.request.Request(url, method=method, headers=headers or {}, data=body)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return {"status": r.status, "data": json.loads(r.read().decode("utf-8"))}
    except urllib.error.HTTPError as e:
        return {"status": e.code, "data": None, "detail": e.read().decode("utf-8", "ignore")[:200]}
    except Exception as e:  # noqa
        return {"status": 0, "data": None, "detail": str(e)}
