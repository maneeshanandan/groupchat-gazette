#!/usr/bin/env bash
# Build the app on this Mac and install it on the Azure server. Run again to publish an update.
#
#   ./deploy/azure/deploy.sh
#
# Chats on the server are kept between deploys. The Gemini settings are copied from backend/.env over SSH and never
# printed. The server gets its own encryption key, so chats on this Mac and on the server are separate.
set -euo pipefail

REPO="$(cd "$(dirname "$0")/../.." && pwd)"
KEY="$HOME/.ssh/gazette_azure"
HOST="$(cat "$REPO/data/azure-server")"
SSH=(ssh -i "$KEY" -o StrictHostKeyChecking=accept-new -o ServerAliveInterval=20 "azureuser@$HOST")
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

echo "Building the website…"
# A copy, because building in place would replace the .next folder that host.sh serves.
rsync -a --exclude .next --exclude node_modules --exclude out-showcase --exclude '.env*' "$REPO/frontend/" "$TMP/frontend/"
(cd "$TMP/frontend" && npm ci --silent && BACKEND_URL=http://127.0.0.1:8000 npm run build >"$TMP/build.log" 2>&1) \
  || { tail -20 "$TMP/build.log"; exit 1; }
rm -rf "$TMP/frontend/node_modules" "$TMP/frontend/.next/cache"
rsync -a --exclude .venv --exclude .env --exclude '__pycache__' --exclude '.*_cache' --exclude data/ \
  --include 'app/data/***' "$REPO/backend/" "$TMP/backend/"
rsync -a "$REPO/backend/app/data" "$TMP/backend/app/"
grep -E '^GEMINI_[A-Z_]+=' "$REPO/backend/.env" >"$TMP/gemini.env"
cp "$REPO"/deploy/azure/{install.sh,gazette-api.service,gazette-web.service,Caddyfile} "$TMP/"
echo "$HOST" >"$TMP/host"

echo "Copying to ${HOST}..."
"${SSH[@]}" 'mkdir -p ~/release && chmod 700 ~/release'
rsync -az --delete -e "ssh -i $KEY" --exclude build.log "$TMP/" "azureuser@$HOST:release/"
"${SSH[@]}" 'sudo bash ~/release/install.sh; code=$?; rm -f ~/release/gemini.env; exit $code'

echo "Checking the public address…"
for _ in $(seq 1 30); do
  if curl -sf -m 10 "https://$HOST/api/health"; then
    printf '\n\nLive: https://%s\n' "$HOST"
    exit 0
  fi
  sleep 4
done
echo "The server is installed but https://$HOST didn't answer. Check: ssh -i $KEY azureuser@$HOST sudo journalctl -u caddy -n 50" >&2
exit 1
