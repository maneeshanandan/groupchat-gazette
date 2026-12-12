#!/usr/bin/env bash
# Host Groupchat Gazette from this Mac through a Cloudflare Quick Tunnel.
#
#   ./scripts/host.sh            # visitors need the ACCESS_CODE from backend/.env
#   ./scripts/host.sh --public   # no code; uploads and AI runs are capped per visitor and per day
#
# Runs a production build on its own ports and data folder (separate from `npm run dev` on 3000 / backend on 8000),
# keeps the Mac awake while it runs, and prints a public https://….trycloudflare.com link. Ctrl-C stops everything.
# The link changes every time you start it. PUBLIC_MODE=true in backend/.env has the same effect as --public.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/.." && pwd)"
BACKEND_PORT="${BACKEND_PORT:-8100}"
WEB_PORT="${WEB_PORT:-3100}"
ENV_FILE="$REPO/backend/.env"
CLOUDFLARED="$REPO/.tools/cloudflared"
LOG_DIR="$REPO/data/hosted/logs"

die() { echo "error: $*" >&2; exit 1; }

PUBLIC=false
case "${1:-}" in
  --public) PUBLIC=true ;;
  "") ;;
  *) die "unknown option: $1 (use --public or nothing)" ;;
esac

[[ -f "$ENV_FILE" ]] || die "backend/.env not found. Run: cd backend && .venv/bin/python -m scripts.generate_key"
[[ -x "$CLOUDFLARED" ]] || die "cloudflared not found at .tools/cloudflared (see docs/DEPLOYMENT.md)"
[[ -x "$REPO/backend/.venv/bin/uvicorn" ]] || die "backend virtualenv missing (see README)"
for port in "$BACKEND_PORT" "$WEB_PORT"; do
  if lsof -nP -iTCP:"$port" -sTCP:LISTEN >/dev/null 2>&1; then die "port $port is already in use"; fi
done

if grep -qiE '^PUBLIC_MODE=(true|1|yes)[[:space:]]*$' "$ENV_FILE"; then PUBLIC=true; fi

# Without public mode a link must never be open: require an access code, creating one on first run.
if [[ "$PUBLIC" == false ]] && ! grep -qE '^ACCESS_CODE=.+' "$ENV_FILE"; then
  code="$("$REPO/backend/.venv/bin/python" -c 'import secrets; print(secrets.token_urlsafe(9))')"
  if grep -qE '^ACCESS_CODE=' "$ENV_FILE"; then
    sed -i '' "s|^ACCESS_CODE=.*|ACCESS_CODE=$code|" "$ENV_FILE"
  else
    printf '\n# Shared code visitors must enter on the hosted app\nACCESS_CODE=%s\n' "$code" >> "$ENV_FILE"
  fi
  echo "Created an access code in backend/.env (ACCESS_CODE). Share it only with people you trust."
fi

mkdir -p "$LOG_DIR"
pids=()
cleanup() {
  trap - EXIT INT TERM
  echo; echo "Stopping…"
  for pid in "${pids[@]:-}"; do kill "$pid" 2>/dev/null || true; done
  wait 2>/dev/null || true
}
trap cleanup EXIT INT TERM

echo "Building the frontend…"
(cd "$REPO/frontend" && BACKEND_URL="http://127.0.0.1:$BACKEND_PORT" npm run build >"$LOG_DIR/build.log" 2>&1) \
  || die "frontend build failed (see data/hosted/logs/build.log)"

echo "Starting the backend on :${BACKEND_PORT}…"
(cd "$REPO/backend" && ENVIRONMENT=production COOKIE_SECURE=true DATA_DIR=data/hosted PUBLIC_MODE="$PUBLIC" \
  exec .venv/bin/uvicorn --factory app.main:app_factory --host 127.0.0.1 --port "$BACKEND_PORT" \
  >"$LOG_DIR/backend.log" 2>&1) &
pids+=($!)

echo "Starting the web app on :${WEB_PORT}…"
(cd "$REPO/frontend" && BACKEND_URL="http://127.0.0.1:$BACKEND_PORT" \
  exec npx next start -H 127.0.0.1 -p "$WEB_PORT" >"$LOG_DIR/web.log" 2>&1) &
pids+=($!)

for _ in $(seq 1 60); do
  curl -sf "http://127.0.0.1:$WEB_PORT/api/health" >/dev/null && break
  sleep 1
done
curl -sf "http://127.0.0.1:$WEB_PORT/api/health" >/dev/null || die "app didn't start (see data/hosted/logs/)"

# Keep the Mac awake (display may sleep) for as long as this script runs.
caffeinate -i -s -w $$ &
pids+=($!)

echo "Opening the Cloudflare tunnel…"
"$CLOUDFLARED" tunnel --no-autoupdate --url "http://127.0.0.1:$WEB_PORT" >"$LOG_DIR/tunnel.log" 2>&1 &
pids+=($!)

url=""
for _ in $(seq 1 45); do
  url="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$LOG_DIR/tunnel.log" | head -1 || true)"
  [[ -n "$url" ]] && break
  sleep 1
done
[[ -n "$url" ]] || die "tunnel didn't come up (see data/hosted/logs/tunnel.log)"

cat <<EOF

  Groupchat Gazette is live:  $url

$(if [[ "$PUBLIC" == true ]]; then
    echo "  • PUBLIC: no access code. Each visitor gets a few uploads and AI runs per hour, with a daily total"
  else
    echo "  • Visitors need the access code: ACCESS_CODE in backend/.env (or restart with --public)"
  fi)
  • Works only while this Mac is on and this window stays open (Ctrl-C to stop)
  • The link changes every time you restart this script
  • Logs: data/hosted/logs/

EOF
wait
