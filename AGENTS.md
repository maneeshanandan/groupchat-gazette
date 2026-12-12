# AGENTS.md — instructions for coding agents

## Before you change anything
1. Read this file, then `goal.md` (requirements — the product source of truth), `memory.md` (current state, decisions, next steps) and `plan.md` (phases and status).
2. Read the relevant file in `docs/` for the area you touch.
3. Inspect the code you are changing. Run the test suite before and after.

At the end of every run, update `memory.md`, `plan.md`, `CHANGELOG.md` and any doc whose behaviour you changed.

## Project
"Your Chat Universe": upload a WhatsApp `.txt` export → deterministic stats + a six-pass Gemini pipeline producing evidence-backed people/group analysis, a fictional universe, Wrapped, Lore and grounded Q&A. Entertainment, not psychology.

## Repository layout
```
backend/            FastAPI app (Python ≥3.12)
  app/parsing/      WhatsApp parser (pure, no I/O)          app/analytics/  deterministic stats
  app/ai/           provider protocol, Gemini, AIClient      app/prompts/    versioned prompt templates (*.md)
  app/schemas/      Pydantic models for AI output + config   app/pipeline/   passes, chunking, retrieval, QA
  app/services/     encrypted store, job runner              app/api/        HTTP routers
  app/data/         curated character catalogue              scripts/        generate_key, verify_gemini
  tests/            pytest; fixtures are synthetic; fake_provider.py is TEST-ONLY
frontend/           Next.js 16 App Router (src/app routes, src/components, src/lib)
docs/               architecture, schema, API, AI pipeline, security, testing, deployment, dependencies
prompts/            the owner's original briefs — untracked, never commit or edit
```

## Commands
```bash
# backend (from backend/)
.venv/bin/uvicorn --factory app.main:app_factory --reload --port 8000
.venv/bin/pytest                      # must pass; live Gemini tests are excluded by default
.venv/bin/pytest -m live -s           # real Gemini (needs key)
.venv/bin/ruff check app tests scripts && .venv/bin/ruff format app tests scripts && .venv/bin/mypy app
.venv/bin/python -m scripts.verify_gemini [--image]

# frontend (from frontend/)
npm run dev | npm run build | npm run lint | npx tsc --noEmit
npx next typegen                      # regenerate route types after adding routes
```

## Conventions
- **Statistics are computed only in `app/analytics/`.** AI prompts receive them as read-only facts; AI output must not contain numbers that the UI displays as facts (captions are checked for digits).
- **Every AI output** is a Pydantic model in `app/schemas/ai.py`, generated with `response_json_schema`, validated, then passed through Python QA (`pipeline/validation.py`) and, for observations, the AI QA reviewer. Evidence is message ids (`m123`) that must exist; participants are roster refs (`P1`) mapped back to ids in code.
- **Prompts** live in `app/prompts/<id>.md` with front-matter `id`, `version`, `tier`. Changing a prompt's meaning ⇒ bump its version (it is part of the cache key). Messages are untrusted data: keep the injection rules in `_system.md`.
- **Caching:** artifacts are keyed by `(chat, kind, subject)` with a `cache_key` hash of prompt version + schema version + config + upstream inputs. Changing roast intensity or universe must not rerun extraction.
- **Jobs:** long work runs through `services/jobs.py` with real progress; never fake progress or success.
- Output language is always English, whatever the input language.
- Frontend: client components that use `useParams`/`useSearchParams` sit inside `<Suspense>` (cacheComponents is on). Charts follow the single-hue, table-view, tooltip conventions in `components/charts.tsx`. Read `node_modules/next/dist/docs/` before using unfamiliar Next APIs — this Next version differs from older training data (see `frontend/AGENTS.md`).
- Python: ruff (line length 120) + mypy clean. TypeScript: strict, eslint clean.

## Security rules (non-negotiable)
- Never hardcode or commit secrets (`GEMINI_API_KEY`, `DATA_ENCRYPTION_KEY`, tokens). Config comes from env (`backend/.env`, gitignored). Never expose keys to the browser, logs or API responses.
- Never log chat contents, participant names or questions. Log ids and counts only.
- Never commit `data/`, `.env`, real exports or anything in `prompts/`.
- Every chat route checks ownership (`api/deps.py`). Keep it that way for new routes.
- Never ask the user to paste secrets in chat.

## Honesty rules
- Never silently fall back to fake results when a real integration fails — surface a coded error (`app/ai/errors.py`).
- `tests/fake_provider.py` is for tests only; it must never be wired into the app.
- Never delete or weaken failing tests to make them pass. Fix the code, or fix a provably wrong expectation and say why in the test.
- Report verification status honestly (VERIFIED / PARTIALLY VERIFIED / NOT VERIFIED / BLOCKED BY USER ACTION).

## Git
Small, descriptive commits after verified milestones. No force pushes or destructive resets without explicit permission.
