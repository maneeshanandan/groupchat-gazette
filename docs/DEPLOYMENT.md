# Deployment

## Live site: Azure (full app, always on)
**https://groupchat-gazette.indiasouthcentral.cloudapp.azure.com** runs the full app on a small Ubuntu VM paid for by the owner's Azure for Students subscription. The Mac can be off.

```bash
.tools/azure/bin/az login              # once; the CLI is a pip install of azure-cli in .tools/azure
./deploy/azure/create-server.sh        # once; already done
./deploy/azure/deploy.sh               # publish the current code; chats on the server are kept
```

- **Server:** `Standard_B2ats_v2`, 64 GB disk, resource group `gazette`, region `indiasouthcentral` (the subscription allows only five regions). Ports 22 (key only), 80 and 443 are open; the app ports are not.
- **On the server:** `/opt/gazette` (code), `/var/lib/gazette` (encrypted data), `/etc/gazette.env` (settings, root only). `gazette-api`, `gazette-web` and `caddy` are systemd services that restart after a crash or reboot. Caddy gets and renews the HTTPS certificate.
- **Public mode:** no access code; AI and uploads are capped (see below). Caddy drops `CF-Connecting-IP` and sets the visitor's address itself, so the caps can't be dodged with forged headers.
- **Secrets:** `deploy.sh` copies the `GEMINI_*` settings from `backend/.env` over SSH. The server made its own `DATA_ENCRYPTION_KEY`. There is no backup of it or of the data.
- **Logs:** `ssh -i ~/.ssh/gazette_azure azureuser@<address> sudo journalctl -u gazette-api -n 50`
- **Cost:** check the remaining credit in the Azure portal. When the credit or the 12 months run out, Azure disables the server unless the subscription is renewed.
- **Remove everything:** `az group delete --name gazette`

## Static showcase on Cloudflare (free, always on)

```bash
cd frontend && npm run deploy:showcase
```

Publishes the sample chat as a static site at `https://groupchat-gazette.<your-subdomain>.workers.dev`. The first run opens a browser to sign in to Cloudflare and asks you to pick the subdomain. The address stays the same on later deploys. It needs no Mac, server, key or paid plan: static asset requests are free and unlimited on Workers.

It shows only the sample chat. Uploads, new AI runs and new questions need the full app (below). After `scripts.build_sample`, run `python -m scripts.export_showcase` in `backend/` and deploy again. How it works: `frontend/src/lib/showcase.ts`.

**Full app on Cloudflare** needs Containers, which require the Workers Paid plan ($5/month, checked 2026-12-16), plus replicating SQLite to R2 because container disks are ephemeral.

## Host from your Mac (Cloudflare Quick Tunnel), the current setup

```bash
./scripts/host.sh            # visitors need the access code
./scripts/host.sh --public   # anyone with the link; usage is capped
```

This prints a public `https://….trycloudflare.com` link. What it does:
- Refuses to go public without an `ACCESS_CODE` in `backend/.env`, and creates a random one on first run. Visitors enter it once; the API rejects everything else with `401 access_required`.
- `--public` (or `PUBLIC_MODE=true` in `backend/.env`) skips the code. Instead, each visitor (by Cloudflare's `CF-Connecting-IP`) gets 10 uploads and 6 AI runs (analysis, Ask, image) per hour, and all visitors together get 40 AI runs per day; over a cap the API returns `429 rate_limited`. The caps are in memory, so restarting resets them. Each AI run spends your Gemini credit, so tune `PUBLIC_AI_PER_DAY` to your budget.
- Builds and runs a **separate production copy** on ports 3100 (web) and 8100 (backend), with its own data in `data/hosted/`. Your dev servers on 3000/8000 are unaffected.
- Runs `.tools/cloudflared` (Cloudflare's official binary, checksum-verified, git-ignored) as a Quick Tunnel: no Cloudflare account and no domain needed.
- Keeps the Mac awake while running (`caffeinate`). Ctrl-C stops everything. Logs go to `data/hosted/logs/`.

Recovering chats after a restart: the new link is a new site to browsers, so visitors no longer see their chats. A visitor who copied a chat's **Recovery link** opens `/recover` on the new address and pastes it. As the owner you can also print one:
```bash
cd backend
.venv/bin/python -m scripts.recovery_link --data-dir data/hosted list
.venv/bin/python -m scripts.recovery_link --data-dir data/hosted link chat_… --base https://<new>.trycloudflare.com
```
Whoever opens a recovery link takes the chat over, so send each one only to the person who uploaded that chat.

Limits: the link changes on every restart; it only works while the Mac is on and the script is running; Quick Tunnels are meant for testing and personal use; Cloudflare drops requests that take longer than about 100s (only Ask AI is synchronous, and it normally answers in seconds).

To reinstall cloudflared: download `cloudflared-darwin-arm64.tgz` from <https://github.com/cloudflare/cloudflared/releases>, check its SHA-256 against the release, and extract it to `.tools/cloudflared`.

**Upgrade path:** buy a domain on Cloudflare (about $10/year), then use a named tunnel (`cloudflared tunnel create`) for a stable hostname, and optionally Cloudflare Access for email login in front of the access code.

Fully on Cloudflare (Workers + Containers) is not supported as written: container disk is ephemeral ("All disk is ephemeral by default"), so SQLite and the encrypted files would be lost whenever the container sleeps. That would need a storage migration to D1/R2.

## Server deployment (VPS or PaaS)

The app is two processes: the FastAPI backend and the Next.js frontend. The backend keeps state in `DATA_DIR` (SQLite + encrypted images), so it needs a persistent disk and **exactly one instance**, because the job runner and chat cache live in-process.

## Backend
```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn --factory app.main:app_factory --host 127.0.0.1 --port 8000 --workers 1
```
Environment (set in the host's secret manager, not a committed file):
- `ENVIRONMENT=production`
- `DATA_ENCRYPTION_KEY`: generate once (`python -m scripts.generate_key` or `python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"`) and back it up securely.
- `GEMINI_API_KEY`: use a **paid-tier** project in production, so user chats aren't used for model improvement under free-tier terms, and to get higher rate limits.
- `DATA_DIR=/var/lib/groupchat-gazette` (persistent volume), `COOKIE_SECURE=true`, `ALLOWED_ORIGINS=https://your-domain`.
- Optional: `RETENTION_HOURS`, `MAX_UPLOAD_MB`, `GEMINI_MAX_CONCURRENCY`.

## Frontend
```bash
cd frontend
npm ci && npm run build
BACKEND_URL=http://127.0.0.1:8000 npm start      # port 3000
```
`BACKEND_URL` is used by the `/api/*` rewrite. Keep the backend off the public internet when possible and expose only the frontend.

## Reverse proxy
Put both behind HTTPS (Caddy, nginx or a platform load balancer):
- Route everything to the frontend (`:3000`). The frontend proxies `/api/*` to the backend.
- Allow request bodies of `MAX_UPLOAD_MB` (default 50 MB).
- Set the upstream read timeout ≥ 180s; Ask AI is synchronous.
- Add per-IP rate limits on `/api/chats` (uploads), `/api/chats/*/analysis` and `/api/chats/*/ask`.

## Platforms
Any host with a persistent volume works: a small VM, Fly.io or Railway with a volume, or Render with a disk. Serverless platforms without a persistent disk are **not** suitable for the backend as written. To go multi-instance, move jobs to a queue and storage to Postgres; the SQL is isolated in `app/db.py` and `app/services/store.py`.

## Operations
- Health: `GET /api/health` (database, encryption, ai_configured).
- Backups: back up `DATA_DIR` **and** the encryption key separately. Since data is short-lived (72h default), backups are optional.
- Cost: `GET /api/chats/{id}/usage` per chat. Model prices are in `app/ai/pricing.py`; update them when Google changes pricing.
- Upgrading prompts: bump the prompt `version` front-matter, and cached artifacts regenerate on next request.
