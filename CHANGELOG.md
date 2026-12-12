# Changelog

## 2026-12-12 (public mode)
- `PUBLIC_MODE` / `./scripts/host.sh --public`: hosts without an access code. Uploads (10 per visitor per hour) and AI runs (6 per visitor per hour, 40 per day in total) are capped and return `429 rate_limited` when exceeded. All limits are configurable. Default behaviour is unchanged.

## 2026-12-12 (Phase 13: hosting)
- Access-code gate (`ACCESS_CODE`): `/api/access`, middleware blocking all other API routes, constant-time checks, throttling, HMAC cookie. Frontend shows a code screen.
- `scripts/host.sh`: one command to host from the Mac through a Cloudflare Quick Tunnel, with a separate production instance (ports 3100/8100, `data/hosted/`), keep-awake and a guard that refuses to start without a code.
- Verified through a real public tunnel: the page loads, the API is locked without the code, wrong codes are rejected, and the right code allows upload, stats and delete.

## 2026-12-12 (rename)
- Renamed the product from "Your Chat Universe" to **Groupchat Gazette** across the UI, API title, AI system prompt, docs and package names. The session cookie is now `gg_session`, so sessions from before the rename no longer see their chats; chats expire within 72 hours anyway.

## 2026-12-12 (review of real output)
- Roster refs ("P1") the model left in prose are replaced with display names. This happened for participants whose names are phone numbers; profiles and character matches now pass through `sanitize` too.
- Roasts and the QA reviewer exclude behaviour from sensitive moments even when the topic isn't named (roast_v2, qa_review_v2).
- Wrapped captions tie each stat to the group's own jokes (wrapped_group_v2, wrapped_individual_v2).
- The digit check ignores digits that belong to the chat title or phone-number names.
- Daily-quota errors name the model and the reset time. Documented free-tier limits (`gemini-3.8-flash`: 20 requests/day).
- Frontend: chat sub-pages render during the server render (fixes the Next.js instant-unrendered-segment Insight).

## 2026-12-12 (later): live Gemini verified
- `scripts.verify_gemini` and the live end-to-end test pass against real Gemini (13 calls, ≈ $0.12).
- Fixed: the live test waited only 20s per job; real stages take 47–142s, so it now waits up to 600s.
- Gemini 5xx responses and unexpected exceptions are now logged with status or exception type only (never content), so local bugs can't pass as "Gemini unavailable".

## 2026-12-12

### Phase 0–1: Architecture and foundation
- Chose the stack: FastAPI + SQLite + Fernet + Next.js 16. Documented the reasons in docs/ARCHITECTURE.md.
- Added config via pydantic-settings, encryption, the database schema, logging that excludes chat content, a JSON error envelope, security headers, an anonymous session cookie, the health and meta endpoints, and a retention cleanup loop.

### Phase 2: WhatsApp parser
- Parser for Android (12h/24h, dotted dates) and iOS bracket formats, with invisible-character cleanup, date-order detection, system/media/deleted/poll/location handling, multiline messages, group/direct detection and stable ids.
- Upload accepts `.txt` or `.zip` (UTF-8/UTF-16/cp1252), enforces size, binary and zip-bomb limits, and requires consent.

### Phase 3: Gemini integration
- `LLMProvider` protocol, `GeminiProvider` (google-genai, JSON-schema output), `AIClient` with retries, schema/semantic repair, concurrency limits and usage/cost tracking. Coded errors with no fake fallbacks.
- `scripts/verify_gemini.py` and a live test marker.

### Phase 4–10: Analysis pipeline
- Deterministic statistics (activity, heatmap, streaks, sessions, replies, eras, phrases, emojis, interactions).
- Six passes: chunked intelligence + merge; windowed behaviour extraction + consolidation; Python and AI QA; personality; group and pair; entertainment (roasts, character matches from an 89-entry catalogue, universe cast and season, Wrapped, lore).
- Cached artifacts with versioned cache keys, per-subject locks and a job runner with real progress.
- Ask AI with BM25 + multilingual query expansion + topic evidence + neighbouring context.
- Optional image generation (portraits, poster, episode covers), stored encrypted.

### Phase 11: Frontend
- Home (upload with consent, recent chats, delete all), chat shell with tabs, Overview charts with tables and tooltips, People (profile, evidence file, roasts, matches, settings), Group (+ pair explorer), Universe (dark "screen" theme, artwork slots), Wrapped (group and individual), Lore, Ask AI, Privacy page, evidence drawer with surrounding context.

### Phase 12: Integration and hardening
- Fixed: `/api/meta` reported `ai_configured` from settings instead of the live AI client; it now matches `/api/health` (regression assertions added).
- Fixed: Ask AI `retrieved_count` counted system notices; it now counts participant messages only.
- Fixed: chart axis ticks were truncated; counts now pluralise ("1 message"); an empty "phrase of the year" no longer renders “—”; constitution articles are numbered by position, not by the model.
- Reworked data hooks to satisfy React 19 lint rules: no synchronous setState in effects, and no stale data shown for new inputs.
- Verified a 30k-message chat through the full pipeline. Took headless-browser screenshots of every page.
- Added README, LICENSE (MIT), AGENTS.md, memory.md, plan.md and the docs set.
