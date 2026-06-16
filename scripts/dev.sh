#!/usr/bin/env bash
#
# detect-study dev preflight — bring the whole stack up and verify the models.
#
# Checks each piece, starts what's down (idempotent — safe to re-run), warms the
# Modal Qwen endpoint, then runs an end-to-end verification of the real models.
#
#   scripts/dev.sh            # ensure everything is up + verify
#   scripts/dev.sh --check    # check only, don't start anything
#   scripts/dev.sh --restart  # kill + restart backend & fake-site (after code changes)
#   scripts/dev.sh --full     # also run the (slow) sound-model check via /sound/upload
#
set -uo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

BACKEND_PORT=8000
SITE_PORT=5173
BACKEND_URL="http://localhost:${BACKEND_PORT}"
SITE_URL="http://localhost:${SITE_PORT}"
BACKEND_LOG=/tmp/detect-backend.log
SITE_LOG=/tmp/detect-fakesite.log

CHECK_ONLY=0; RESTART=0; FULL=0
for a in "$@"; do case "$a" in
  --check) CHECK_ONLY=1 ;; --restart) RESTART=1 ;; --full) FULL=1 ;;
  -h|--help) sed -n '2,14p' "$0"; exit 0 ;;
  *) echo "unknown flag: $a"; exit 2 ;;
esac; done

# ── output helpers ──────────────────────────────────────────────────────────
if [ -t 1 ]; then G='\033[32m'; Y='\033[33m'; R='\033[31m'; D='\033[2m'; B='\033[1m'; X='\033[0m'; else G=''; Y=''; R=''; D=''; B=''; X=''; fi
ok()   { printf "  ${G}✓${X} %s\n" "$*"; }
warn() { printf "  ${Y}!${X} %s\n" "$*"; }
bad()  { printf "  ${R}✗${X} %s\n" "$*"; FAILED=1; }
sec()  { printf "\n${B}%s${X}\n" "$*"; }
FAILED=0

http() { curl -sf -m "${2:-5}" -o /dev/null "$1"; }                 # http <url> [timeout]
wait_for() { local n="${1:-30}"; shift; for _ in $(seq 1 "$n"); do "$@" >/dev/null 2>&1 && return 0; sleep 1; done; return 1; }

# ── toolchain (prefer nvm node so pnpm/vite use a recent, rollup-happy node) ──
[ -s "$HOME/.nvm/nvm.sh" ] && . "$HOME/.nvm/nvm.sh" && nvm use 24 >/dev/null 2>&1
need() { command -v "$1" >/dev/null 2>&1 || { bad "$1 not found on PATH"; MISSING=1; }; }
MISSING=0; need uv; need pnpm; need curl; need python3
[ "$MISSING" = 1 ] && { echo; echo "Install the missing tools and re-run."; exit 1; }

printf "${B}detect-study preflight${X}  ${D}(%s)${X}\n" "$ROOT"

# ── 1. Database (SQLite) ─────────────────────────────────────────────────────
sec "1 · Database (SQLite)"
DB_FILE="$ROOT/detect.db"                       # both backends point here (file:../detect.db)
if [ "$CHECK_ONLY" = 1 ]; then
  [ -f "$DB_FILE" ] && ok "SQLite db present ($DB_FILE)" || bad "SQLite db missing — run without --check to create + seed it"
else
  fresh=0; [ -f "$DB_FILE" ] || fresh=1
  if ( cd backend && uv run alembic upgrade head ) >/dev/null 2>&1; then ok "schema at head"; else bad "alembic upgrade failed (see: cd backend && uv run alembic upgrade head)"; fi
  if [ "$fresh" = 1 ]; then
    warn "fresh db — seeding…"
    if ( cd backend && uv run python -m app.seed ) >/dev/null 2>&1; then ok "seeded 5 cars"; else bad "seed failed (see: cd backend && uv run python -m app.seed)"; fi
  else
    ok "SQLite db present ($DB_FILE)"
  fi
fi

# ── 2. Backend (FastAPI / uvicorn) ──────────────────────────────────────────
sec "2 · Backend (uvicorn :${BACKEND_PORT})"
start_backend() {
  ( cd backend && nohup uv run uvicorn app.main:app --port "$BACKEND_PORT" >"$BACKEND_LOG" 2>&1 & )
}
if [ "$RESTART" = 1 ]; then warn "restarting backend…"; pkill -f "uvicorn app.main" 2>/dev/null; sleep 2; fi
if http "$BACKEND_URL/health" && [ "$RESTART" = 0 ]; then
  ok "backend up ($BACKEND_URL/health)"
elif [ "$CHECK_ONLY" = 1 ]; then
  bad "backend down"
else
  start_backend
  if wait_for 30 http "$BACKEND_URL/health"; then ok "backend started"; else bad "backend failed (see: $BACKEND_LOG)"; fi
fi

# ── 3. Fake shop site (Vite) ────────────────────────────────────────────────
sec "3 · Fake site (vite :${SITE_PORT})"
start_site() { ( cd fake-site && nohup pnpm dev --port "$SITE_PORT" --strictPort >"$SITE_LOG" 2>&1 & ); }
if [ "$RESTART" = 1 ]; then warn "restarting fake-site…"; pkill -f "vite" 2>/dev/null; sleep 2; fi
if http "$SITE_URL" && [ "$RESTART" = 0 ]; then
  ok "fake-site up ($SITE_URL)"
elif [ "$CHECK_ONLY" = 1 ]; then
  bad "fake-site down"
else
  start_site
  if wait_for 30 http "$SITE_URL"; then ok "fake-site started"; else bad "fake-site failed (see: $SITE_LOG)"; fi
fi

# ── 4. Modal Qwen (the LLM) ─────────────────────────────────────────────────
sec "4 · Qwen LLM (Modal)"
QWEN_BASE="$(grep -E '^QWEN_BASE_URL=' backend/.env 2>/dev/null | cut -d= -f2-)"
if [ -z "$QWEN_BASE" ]; then
  warn "QWEN_BASE_URL not set in backend/.env — agent runs keyless (canned questions)"
else
  printf "  ${D}warming %s (cold start can take a few min)…${X}\n" "$QWEN_BASE"
  MODELS="$(curl -s -m 360 "${QWEN_BASE}/models")"
  if echo "$MODELS" | grep -q '"id"'; then
    ok "Qwen alive — $(echo "$MODELS" | python3 -c 'import sys,json;print(json.load(sys.stdin)["data"][0]["id"])' 2>/dev/null || echo 'model serving')"
  else
    bad "Qwen endpoint did not respond (deploy: cd sound-diagnostics && uv run --with modal modal deploy modal/serve_qwen.py)"
  fi
fi

# ── 5. Verification (the real models, end to end) ───────────────────────────
sec "5 · Verification"
http "$BACKEND_URL/health" && ok "/health" || bad "/health"

N_CARS="$(curl -s -m 5 "$BACKEND_URL/repair-orders" | python3 -c 'import sys,json;print(len(json.load(sys.stdin)))' 2>/dev/null || echo 0)"
[ "$N_CARS" -ge 1 ] 2>/dev/null && ok "/repair-orders → $N_CARS cars (db seeded)" || bad "/repair-orders returned no cars (seed: cd backend && uv run python -m app.seed)"

http "$BACKEND_URL/parts/disc-brake-rotor.jpg" && ok "/parts/*.jpg (estimate photos)" || bad "/parts photos not served"

# real agent turn — proves the workflow + Qwen actually generate a question
printf "  ${D}running a real chat turn…${X}\n"
SID="$(curl -s -m 10 -X POST "$BACKEND_URL/chat/sessions" -H 'Content-Type: application/json' -d '{"repair_order_id":1}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["session_id"])' 2>/dev/null)"
if [ -n "${SID:-}" ]; then
  Q="$(curl -s -m 120 -N -X POST "$BACKEND_URL/chat/$SID/turn" -H 'Content-Type: application/json' -d '{}' \
       | python3 -c 'import sys,json
t=""
for l in sys.stdin:
    if l.startswith("data:"):
        a=json.loads(l[5:].strip())
        if a.get("type")=="token": t+=a["text"]
print(t.strip()[:80])' 2>/dev/null)"
  [ -n "$Q" ] && ok "agent question: “$Q…”" || bad "agent produced no question"
  curl -s -o /dev/null -X POST "$BACKEND_URL/chat/$SID/cancel"   # tidy up the test session
else
  bad "could not create a chat session"
fi

if [ "$FULL" = 1 ]; then
  printf "  ${D}running the sound model (predict.py, slow first run)…${X}\n"
  V="$(curl -s -m 200 -F "file=@backend/app/seed_clips/civic_brakes.wav" -F "repair_order_id=1" "$BACKEND_URL/sound/upload" \
       | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d["verdict"], round(d["fault_probability"],2), d["top_causes"][0]["part"])' 2>/dev/null)"
  [ -n "$V" ] && ok "sound model: $V" || bad "sound model / upload failed"
fi

# ── summary ─────────────────────────────────────────────────────────────────
echo
if [ "$FAILED" = 0 ]; then
  printf "${G}${B}✓ stack is up and verified${X}\n"
  printf "  ${D}site %s · api %s · panel: reload the extension in chrome://extensions${X}\n" "$SITE_URL" "$BACKEND_URL"
else
  printf "${R}${B}✗ some checks failed${X} — see notes above\n"
  exit 1
fi
