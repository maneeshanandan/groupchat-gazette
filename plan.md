# plan.md — phased development plan

Statuses: NOT STARTED / IN PROGRESS / COMPLETED / BLOCKED.
The owner asked for the whole product end to end in one run, with no per-phase approval stops. Phases were still built in order and verified one by one.

| # | Phase | Objective | Key deliverables | Acceptance criteria | Depends on | Status |
|---|---|---|---|---|---|---|
| 0 | Inspection & architecture | Understand repo, choose stack, document | goal.md, ARCHITECTURE.md, EXTERNAL_DEPENDENCIES.md, plan | Docs accurate; risks and external needs listed | — | COMPLETED |
| 1 | Foundation | Backend + frontend skeletons, config, DB, health, logging, errors, tests | `app/main.py`, `config.py`, `db.py`, `crypto.py`, `.env.example`, `.gitignore`, Next app | `/api/health` ok; tests run; no secrets in repo | 0 | COMPLETED |
| 2 | WhatsApp parser | Real upload and parsing of Android/iOS formats | `parsing/`, upload endpoint, fixtures, parser tests | Multiline, system, media, deleted, ambiguous dates, malformed and empty files handled; stable ids | 1 | COMPLETED |
| 3 | Gemini integration | Provider abstraction, structured output, retries, usage | `ai/`, `scripts/verify_gemini.py`, live test | Unit tests pass; a **real call succeeds with the user's key** | 1, **Gemini key** | BLOCKED (code COMPLETED; live verification awaits key) |
| 4 | Intelligence & analytics | Deterministic stats; chunked intelligence with evidence; caching | `analytics/`, `pipeline/chunking.py`, `intelligence.py`, `engine.py` | Stats correct on fixtures; chunks cover every message; cache reuse | 2, 3 | COMPLETED |
| 5 | Individual analysis | Behaviour → QA → personality, roasts, matches, config | `pipeline/people.py`, prompts, People UI | Evidence validated; config changes reuse upstream artifacts | 4 | COMPLETED |
| 6 | Group analysis | Group profile, roles, awards, pairs | `pipeline/group.py`, Group UI, pair explorer | Evidence-backed; pairs on demand | 4 | COMPLETED |
| 7 | Fictional universe | Ensemble casting, chemistry, season, custom universes | `pipeline/universe.py`, Universe UI | Every eligible person cast once; switching universe reuses intelligence | 4–6 | COMPLETED |
| 8 | Character visuals | Portraits, poster, episode covers | `pipeline/images.py`, image endpoints, ImageSlot UI | Opt-in; encrypted at rest; errors per slot | 7 | COMPLETED (live image generation unverified, needs key + billing) |
| 9 | Wrapped & Lore | Group/individual Wrapped, eras, museum, constitution | `pipeline/recap.py`, Wrapped and Lore UI | Numbers from code only; first appearances computed deterministically | 4 | COMPLETED |
| 10 | Ask AI | Retrieval-grounded Q&A | `pipeline/ask.py`, Ask UI | Answers cite retrieved ids; insufficient-evidence mode | 4 | COMPLETED |
| 11 | Frontend & UX | Full journey, progress, errors, empty states, responsive | `frontend/src/**` | All pages render without errors; lint, types and build clean | 1–10 | COMPLETED |
| 12 | Integration & readiness | End-to-end, security, large chats, docs | Smoke tests, 30k-message run, security review, docs | All automated checks green; real Gemini verified | all, **Gemini key** | IN PROGRESS (everything except real-Gemini verification done) |

## Remaining to close Phase 3 and Phase 12
1. User configures `GEMINI_API_KEY` locally (see docs/EXTERNAL_DEPENDENCIES.md).
2. `scripts.verify_gemini` and `pytest -m live` pass.
3. A real export is analysed end to end. Prompts are reviewed and tuned against real output.

The external dependency checklist is in [docs/EXTERNAL_DEPENDENCIES.md](docs/EXTERNAL_DEPENDENCIES.md).
