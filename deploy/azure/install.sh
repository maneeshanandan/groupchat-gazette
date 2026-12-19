#!/usr/bin/env bash
# Runs on the server as root, from the folder deploy.sh uploads. Safe to run again.
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
SRC="$(cd "$(dirname "$0")" && pwd)"
APP=/opt/gazette
DATA=/var/lib/gazette
ENV_FILE=/etc/gazette.env

# 1 GB of memory is enough to run the app; swap covers installs and spikes.
if [[ ! -f /swapfile ]]; then
  fallocate -l 2G /swapfile && chmod 600 /swapfile && mkswap -q /swapfile && swapon /swapfile
  echo '/swapfile none swap sw 0 0' >>/etc/fstab
fi

if ! command -v caddy >/dev/null || ! node --version 2>/dev/null | grep -qE '^v(2[2-9]|[3-9][0-9])'; then
  apt-get update -q
  apt-get install -yq python3-venv caddy rsync curl ca-certificates gnupg unattended-upgrades
  install -d -m 755 /etc/apt/keyrings
  curl -fsSL https://deb.nodesource.com/gpgkey/nodesource.gpg.key | gpg --dearmor --yes -o /etc/apt/keyrings/nodesource.gpg
  echo "deb [signed-by=/etc/apt/keyrings/nodesource.gpg] https://deb.nodesource.com/node_22.x nodistro main" \
    >/etc/apt/sources.list.d/nodesource.list
  apt-get update -q && apt-get install -yq nodejs
fi

id gazette >/dev/null 2>&1 || useradd --system --home-dir "$DATA" --shell /usr/sbin/nologin gazette
install -d -o gazette -g gazette -m 700 "$DATA"
install -d -m 755 "$APP"

# The encryption key is made once, here, and kept: losing it makes stored chats unreadable.
if [[ ! -f "$ENV_FILE" ]]; then
  key="$(python3 -c 'import base64, os; print(base64.urlsafe_b64encode(os.urandom(32)).decode())')"
  (umask 077; echo "DATA_ENCRYPTION_KEY=$key" >"$ENV_FILE")
fi
host="$(cat "$SRC/host")"
tmp="$(umask 077; mktemp)"
{
  grep '^DATA_ENCRYPTION_KEY=' "$ENV_FILE"
  cat "$SRC/gemini.env"
  echo "ENVIRONMENT=production"
  echo "DATA_DIR=$DATA"
  echo "COOKIE_SECURE=true"
  echo "PUBLIC_MODE=true"
  echo "ALLOWED_ORIGINS=https://$host"
} >"$tmp"
install -m 600 "$tmp" "$ENV_FILE"
rm -f "$tmp"

rsync -a --delete --exclude .venv "$SRC/backend/" "$APP/backend/"
[[ -x "$APP/backend/.venv/bin/python" ]] || python3 -m venv "$APP/backend/.venv"
"$APP/backend/.venv/bin/pip" install -q --disable-pip-version-check -r "$APP/backend/requirements.txt"
rsync -a --delete --exclude node_modules "$SRC/frontend/" "$APP/frontend/"
(cd "$APP/frontend" && npm ci --omit=dev --no-audit --no-fund --silent)
chown -R gazette:gazette "$APP/frontend/.next"

install -m 644 "$SRC/gazette-api.service" "$SRC/gazette-web.service" /etc/systemd/system/
sed "s/__HOST__/$host/" "$SRC/Caddyfile" >/etc/caddy/Caddyfile
systemctl daemon-reload
systemctl enable -q gazette-api gazette-web caddy
systemctl restart gazette-api gazette-web
systemctl reload-or-restart caddy

for _ in $(seq 1 45); do
  curl -sf http://127.0.0.1:3000/api/health >/dev/null && { echo "App is running on the server."; exit 0; }
  sleep 2
done
journalctl -u gazette-api -u gazette-web -n 30 --no-pager
exit 1
