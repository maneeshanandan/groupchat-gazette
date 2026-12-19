# External Dependencies Checklist

| # | Dependency | Purpose | Phase | Responsible | Setup | Verification | Status |
|---|---|---|---|---|---|---|---|
| 1 | Python ≥ 3.12 (3.14.5 found) | Backend runtime | 1 | AGENT | Already installed on machine | `python3 --version` | VERIFIED |
| 2 | Node.js ≥ 20 (26.15.0 found) + npm | Frontend runtime/build | 1 | AGENT | Already installed | `node --version` | VERIFIED |
| 3 | Python packages (FastAPI, Pydantic, google-genai, cryptography …) | Backend | 1 | AGENT | `backend/.venv`, `pip install -r backend/requirements.txt` | import + tests pass | VERIFIED |
| 4 | npm packages (Next.js, React, Tailwind) | Frontend | 1 | AGENT | `cd frontend && npm install` | `npm run build` | VERIFIED |
| 5 | SQLite | Database | 1 | AGENT | Built into Python; file at `data/app.db` | backend health check reports DB ok | VERIFIED |
| 6 | `DATA_ENCRYPTION_KEY` | Encrypt stored chats/artifacts | 1 | AGENT (local dev) / USER (production) | `backend/scripts/generate_key.py` writes a key to `backend/.env` | health check `encryption: ok` | VERIFIED (local dev key generated) |
| 7 | **Gemini API key** (`GEMINI_API_KEY`) | All AI analysis, Ask AI, images | 3 | **USER** | See README "Gemini API key" — create in Google AI Studio, paste into `backend/.env` locally (never in chat) | `backend/.venv/bin/python -m scripts.verify_gemini` performs a real structured call | VERIFIED 2026-12-12 (both text tiers; live end-to-end test passed) |
| 8 | Gemini billing (paid tier) | Image generation (`gemini-3.1-flash-image` has no free tier); higher rate limits for large chats | 8 | **USER** (optional) | Enable billing on the AI Studio project | `scripts.verify_gemini --image` | AWAITING USER (optional) |
| 9 | Hosting (backend + frontend) | Production deployment | 12 | USER | See docs/DEPLOYMENT.md | — | VERIFIED (Azure for Students, 2026-12-19) |

## Free-tier limits (measured 2026-12-12)
- `gemini-3.8-flash`: **20 requests/day** per project on the free tier (resets at midnight Pacific). A full analysis of one group chat needs more than that.
- `gemini-3.5-flash-lite`: much higher allowance; a full run on a 1,900-message, 28-person chat (all group modules, two profiles, Ask) completed without hitting a limit. The owner's local config uses it for both tiers (`GEMINI_MODEL_ANALYSIS=gemini-3.5-flash-lite`).
- The app reports a daily-limit error naming the model and the time until reset.

## Cost notes (Gemini paid tier prices as published Dec 2026)
- `gemini-3.8-flash`: $0.75 / 1M input, $3.75 / 1M output (doubles from 1 Jan 2027). Free tier available with lower rate limits.
- `gemini-3.5-flash-lite`: $0.30 / 1M input, $2.50 / 1M output. Free tier available.
- `gemini-3.1-flash-image`: ≈ $0.067 per 1K image. **No free tier.**
- Rough estimate: a 5,000-message group chat with 6 participants, full analysis + one universe ≈ 0.6–1.2M tokens ≈ $1–3 on paid tier. Each portrait/poster ≈ $0.07. The app tracks real token usage per chat (`/api/chats/{id}/usage`).
