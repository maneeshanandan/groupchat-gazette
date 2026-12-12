# Groupchat Gazette

Upload a WhatsApp chat export and get evidence-backed personality profiles, group dynamics, a Chat Wrapped, a lore archive, an "ask your chat" assistant — and your whole friend group recast as an anime, sitcom, fantasy kingdom, superhero universe, horror movie, school drama or a world you describe.

Every AI claim links back to the messages it came from. Every number is counted by code, never by the model.

> Entertainment, not psychology. Reports describe chat behaviour only — never a whole person.

## Features

| Module | What it does |
|---|---|
| **Overview** | Deterministic stats: activity over time, hour × weekday heatmap, who talks, streaks, emojis, recurring phrases. |
| **People** | Per-person profile (archetype, communication fingerprint, humour, roles, contradictions, strengths, blind spots), verified evidence file, roasts at three intensities, fictional-character matches from a curated catalogue. Configurable tone / depth / roast level / matching style. |
| **Group** | Group archetype, awards, roles, collective humour, inside jokes, traditions, dynamics, notable pairs, and a "pick any two" pair explorer. |
| **Universe** | The flagship: the group as one ensemble cast in a chosen universe and story tone — roles, powers, weaknesses, arcs, chemistry, a season with episodes. Optional AI artwork (portraits, poster, episode covers). |
| **Wrapped** | Group and individual recap slides built on real statistics, eras, moments. |
| **Lore** | Inside Joke Museum (with first appearances), timeline, constitution, unwritten rules, nicknames, phrasebook. |
| **Ask AI** | Questions answered only from retrieved messages, with citations and an honest "not enough evidence" mode. |

Input can be English, Hindi, Hinglish or mixed; output is always English.

## Technology

- **Backend:** Python 3.12+ (tested on 3.14), FastAPI, Pydantic v2, Google Gen AI SDK (`google-genai`), SQLite, Fernet encryption.
- **Frontend:** Next.js 16 (App Router), React 19, Tailwind CSS 4, TypeScript.
- **AI:** Gemini (`gemini-3.8-flash` for analysis, `gemini-3.5-flash-lite` for fast passes, `gemini-3.1-flash-image` for optional artwork) — all configurable.

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the design.

## Prerequisites

- Python ≥ 3.12
- Node.js ≥ 20 and npm
- A Google Gemini API key (the free tier works with the lighter `gemini-3.5-flash-lite` model; artwork needs a billing-enabled project)

## Installation

```bash
# Backend
cd backend
python3 -m venv .venv
.venv/bin/pip install -r requirements-dev.txt     # or requirements.txt for runtime only
.venv/bin/python -m scripts.generate_key           # creates backend/.env with a fresh DATA_ENCRYPTION_KEY

# Frontend
cd ../frontend
npm install
```

## Configuration

All configuration is via environment variables in `backend/.env` (never committed). See [backend/.env.example](backend/.env.example).

| Variable | Required | Purpose |
|---|---|---|
| `DATA_ENCRYPTION_KEY` | yes | Encrypts chats, analyses and images at rest. Losing it makes stored data unreadable. |
| `GEMINI_API_KEY` | for AI features | Create at <https://aistudio.google.com/apikey>. Without it uploads and statistics work and AI features report that they're not configured. **Free tier:** `gemini-3.8-flash` allows only about 20 requests/day — not enough for a full chat — so on the free tier set `GEMINI_MODEL_ANALYSIS=gemini-3.5-flash-lite`, or enable billing. |
| `GEMINI_MODEL_*` | no | Override model ids. |
| `RETENTION_HOURS` | no | Auto-delete chats after this many hours (default 72). |
| `MAX_UPLOAD_MB` | no | Upload size limit (default 50). |
| `ACCESS_CODE` | hosted use | Shared code visitors must enter. Empty means no gate (local use). |
| `PUBLIC_MODE` | no | `true` removes the access code but caps uploads and AI runs: `PUBLIC_AI_PER_CLIENT_HOUR` (6), `PUBLIC_AI_PER_DAY` (40, all visitors), `PUBLIC_UPLOADS_PER_CLIENT_HOUR` (10). Same as `./scripts/host.sh --public`. |
| `COOKIE_SECURE` | production | Set `true` behind HTTPS. |

Frontend: `BACKEND_URL` (default `http://127.0.0.1:8000`) — see [frontend/.env.example](frontend/.env.example).

Check the Gemini setup with a real call:

```bash
cd backend && .venv/bin/python -m scripts.verify_gemini           # text models
cd backend && .venv/bin/python -m scripts.verify_gemini --image   # also one image (billed)
```

## Running locally

```bash
# terminal 1
cd backend && .venv/bin/uvicorn --factory app.main:app_factory --reload --port 8000
# terminal 2
cd frontend && npm run dev
```

Open <http://localhost:3000>.

## Hosting from your Mac

`./scripts/host.sh` publishes the app through a free Cloudflare Quick Tunnel, protected by an access code, and prints the link. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Analysing a WhatsApp chat

1. In WhatsApp, open the chat → ⋮ / contact name → **More → Export chat → Without media**.
2. Upload the `.txt` (or the `.zip` WhatsApp creates) on the home page and confirm you have permission from the people in it.
3. Statistics appear immediately. Open People, Group, Universe, Wrapped, Lore or Ask AI and generate each analysis when you want it — each shows real progress and caches its result.
4. Delete a chat any time, or "Delete all my data". Chats auto-delete after the retention period.

## Testing

```bash
cd backend
.venv/bin/pytest                    # unit + API tests (AI replaced by a test-only fake provider)
.venv/bin/pytest -m live -s         # real Gemini calls (needs GEMINI_API_KEY; skipped otherwise)
.venv/bin/ruff check app tests scripts && .venv/bin/mypy app

cd ../frontend
npx tsc --noEmit && npm run lint && npm run build
```

Details in [docs/TESTING.md](docs/TESTING.md).

## Privacy

- The raw upload is parsed in memory and never written to disk.
- Messages, analyses, questions and images are encrypted at rest; access is restricted to the anonymous browser session that uploaded them.
- Chat contents are not logged. Messages are sent to Google Gemini only when you ask for an AI analysis.
- Chats expire automatically. See [docs/SECURITY_AND_PRIVACY.md](docs/SECURITY_AND_PRIVACY.md).

## Status

Feature-complete and verified end to end, including against the real Gemini API (structured outputs on both text models plus a live end-to-end pipeline test). AI artwork generation is implemented but not yet verified against the live image model (it needs a billing-enabled project). See [plan.md](plan.md). Deployment notes: [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md).

## Contributing

Read [AGENTS.md](AGENTS.md) first — it holds the conventions, commands and rules (no hardcoded secrets, no fake success paths, tests must pass honestly). Keep `memory.md`, `plan.md` and `CHANGELOG.md` current with every change.

## Licence

[MIT](LICENSE) © 2026 Maneesha
