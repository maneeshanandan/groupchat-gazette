# plan.md — phased development plan

Statuses: NOT STARTED / IN PROGRESS / COMPLETED / BLOCKED.
The owner asked for the whole product end to end in one run, with no per-phase approval stops. Phases were still built in order and verified one by one.

| # | Phase | Objective | Key deliverables | Acceptance criteria | Depends on | Status |
|---|---|---|---|---|---|---|
| 0 | Inspection & architecture | Understand repo, choose stack, document | goal.md, ARCHITECTURE.md, EXTERNAL_DEPENDENCIES.md, plan | Docs accurate; risks and external needs listed | — | COMPLETED |
| 1 | Foundation | Backend + frontend skeletons, config, DB, health, logging, errors, tests | `app/main.py`, `config.py`, `db.py`, `crypto.py`, `.env.example`, `.gitignore`, Next app | `/api/health` ok; tests run; no secrets in repo | 0 | COMPLETED |
| 2 | WhatsApp parser | Real upload and parsing of Android/iOS formats | `parsing/`, upload endpoint, fixtures, parser tests | Multiline, system, media, deleted, ambiguous dates, malformed and empty files handled; stable ids | 1 | COMPLETED |
| 3 | Gemini integration | Provider abstraction, structured output, retries, usage | `ai/`, `scripts/verify_gemini.py`, live test | Unit tests pass; a **real call succeeds with the user's key** | 1, **Gemini key** | COMPLETED (live-verified 2026-12-12) |
| 4 | Intelligence & analytics | Deterministic stats; chunked intelligence with evidence; caching | `analytics/`, `pipeline/chunking.py`, `intelligence.py`, `engine.py` | Stats correct on fixtures; chunks cover every message; cache reuse | 2, 3 | COMPLETED |
| 5 | Individual analysis | Behaviour → QA → personality, roasts, matches, config | `pipeline/people.py`, prompts, People UI | Evidence validated; config changes reuse upstream artifacts | 4 | COMPLETED |
| 6 | Group analysis | Group profile, roles, awards, pairs | `pipeline/group.py`, Group UI, pair explorer | Evidence-backed; pairs on demand | 4 | COMPLETED |
| 7 | Fictional universe | Ensemble casting, chemistry, season, custom universes | `pipeline/universe.py`, Universe UI | Every eligible person cast once; switching universe reuses intelligence | 4–6 | COMPLETED |
| 8 | Character visuals | Portraits, poster, episode covers | `pipeline/images.py`, image endpoints, ImageSlot UI | Opt-in; encrypted at rest; errors per slot | 7 | COMPLETED (live image generation unverified, needs key + billing) |
| 9 | Wrapped & Lore | Group/individual Wrapped, eras, museum, constitution | `pipeline/recap.py`, Wrapped and Lore UI | Numbers from code only; first appearances computed deterministically | 4 | COMPLETED |
| 10 | Ask AI | Retrieval-grounded Q&A | `pipeline/ask.py`, Ask UI | Answers cite retrieved ids; insufficient-evidence mode | 4 | COMPLETED |
| 11 | Frontend & UX | Full journey, progress, errors, empty states, responsive | `frontend/src/**` | All pages render without errors; lint, types and build clean | 1–10 | COMPLETED |
| 12 | Integration & readiness | End-to-end, security, large chats, docs | Smoke tests, 30k-message run, security review, docs | All automated checks green; real Gemini verified | all, **Gemini key** | COMPLETED (real Gemini verified on a synthetic chat; prompt tuning on real exports ongoing) |

| 13 | Hosting | Make the app reachable by friends from the owner's Mac | `scripts/host.sh`, Cloudflare Quick Tunnel, access-code gate, optional public mode with caps | Public link works; API locked without the code; verified through the tunnel | Owner's Mac on | COMPLETED (2026-12-12) |
| 17 | Recovery links | Let visitors get their chats back after the hosted link changes or in another browser | `chat_recovery` table, `/api/chats/{id}/recovery`, `/api/recover`, `/recover` page, header panel, `scripts/recovery_link.py` | 7 new tests; backend suite, ruff and mypy clean; tsc, eslint and build clean; end-to-end in a scratch preview (link → new browser owns the chat, old session 404) | 13 | COMPLETED (2026-12-13) |
| 16 | Inner-page graphics | Monograms, evidence marks, print-line progress, lore timeline, awards, film-strip episodes, world glyphs | `glyphs.tsx`, `chat-context.tsx`, `evidence.tsx`, `generate.tsx`, sections | tsc, eslint and build clean; every result page screenshotted with the test-only fake provider in a scratch preview | — | COMPLETED (2026-12-12) |
| 15 | Typography and figures | One type system across the app; contextual figures | `layout.tsx`, `globals.css`, `ui.tsx`, `glyphs.tsx`, `generate.tsx`, sections | tsc, eslint and build clean; screenshots of home (desktop/mobile) and every chat tab | — | COMPLETED (2026-12-12) |
| 14 | Homepage redesign | Warmer, more readable upload page | `components/home.tsx`, `components/glyphs.tsx`, `globals.css` | tsc, eslint and build clean; screenshots checked at desktop and mobile widths | — | COMPLETED (2026-12-12) |

| 18 | Sample chat and hackathon kit | Let judges try the app without an upload; submission materials | `/api/chats/sample`, `scripts/build_sample.py`, `hackathon/` | Backend suite, ruff, mypy, tsc, eslint and build clean; all pages checked in Chrome without console errors | 13 | COMPLETED (2026-12-16) |
| 19 | Static showcase | Permanent free address without the Mac | `build:showcase`, `deploy:showcase`, `export_showcase.py` | Built, then clicked through in wrangler's local runtime with no errors; live deploy needs the owner's Cloudflare sign-in | 18 | BLOCKED BY USER ACTION (deploy) |
| 20 | Azure hosting | Full app at a permanent free address without the Mac | `deploy/azure/` | Live: sample, upload, Gemini run, question, per-visitor cap with forged headers, reboot recovery, Chrome click-through | 18 | COMPLETED (2026-12-19) |

## Ongoing
- Analyse real exports end to end, review output quality and tune prompts (bump versions when meaning changes).
- Optional: enable billing and verify image generation (`scripts.verify_gemini --image`).

The external dependency checklist is in [docs/EXTERNAL_DEPENDENCIES.md](docs/EXTERNAL_DEPENDENCIES.md).
