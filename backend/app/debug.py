"""Unified DEBUG logging — mirrors backend-typescript/src/debug.ts exactly.

Writes to stderr (cyan) AND /tmp/detect-study-debug/debug-YYYY-MM-DD.log, the SAME
file the Node backend appends to, so logs from both worlds can be cat'd together and
sorted by the leading ISO timestamp:

    sort /tmp/detect-study-debug/debug-$(date -u +%F).log

CRITICAL: stdout is the data channel — predict.py emits its JSON there and the parent
parses it — so debug output goes to STDERR, never stdout.

Enabled in development; off in production + test. Override: DEBUG_LOGGING=true|false.
Data is computed LAZILY — pass a factory, not a dict, so disabled logging is free.
"""
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

DEBUG_DIR = Path("/tmp/detect-study-debug")


def _is_enabled() -> bool:
  flag = os.environ.get("DEBUG_LOGGING", "").lower()
  if flag == "true":
    return True
  if flag == "false":
    return False
  return os.environ.get("NODE_ENV", "").lower() not in ("production", "test")


def DEBUG(
  location: str,
  message: str = "debug",
  data: Callable[[], dict] | None = None,
) -> None:
  """Log a line to stderr + the shared file. `data` is a LAZY factory: () -> dict."""
  if not _is_enabled():
    return

  payload = None
  if data is not None:
    try:
      payload = data()
    except Exception as e:  # never let logging crash the caller
      payload = {"_error": str(e)}

  # UTC, to match JS new Date().toISOString() so the two sides sort together.
  timestamp = datetime.now(timezone.utc).isoformat()
  date = timestamp.split("T")[0]
  data_str = f" {json.dumps(payload)}" if payload is not None else ""
  line = f"[{timestamp}] [DEBUG] [{location}] {message}{data_str}"

  # stderr, NOT stdout — stdout is the JSON RPC channel the parent parses.
  print(f"\033[36m{line}\033[0m", file=sys.stderr, flush=True)

  try:
    DEBUG_DIR.mkdir(parents=True, exist_ok=True)
    with (DEBUG_DIR / f"debug-{date}.log").open("a") as f:
      f.write(line + "\n")
  except OSError:
    pass  # best-effort — never throw from a logger
