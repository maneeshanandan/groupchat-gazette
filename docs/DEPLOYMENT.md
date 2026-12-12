# Deployment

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
- `DATA_DIR=/var/lib/your-chat-universe` (persistent volume), `COOKIE_SECURE=true`, `ALLOWED_ORIGINS=https://your-domain`.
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
