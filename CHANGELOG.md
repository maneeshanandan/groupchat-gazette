# Changelog

## 2026-12-19 (always-on hosting on Azure)
- The full app is live at https://groupchat-gazette.indiasouthcentral.cloudapp.azure.com, on a VM in the owner's Azure for Students subscription. It doesn't need the Mac.
- `deploy/azure/`: `create-server.sh` (once), `deploy.sh` (publish an update), plus the systemd and Caddy files it installs.

## 2026-12-16 (static showcase on Cloudflare)
- New showcase edition: a static build of the sample chat for Cloudflare Workers' free plan. It stays online without the Mac and has no server, uploads or AI calls. Controls that need a server are removed, and the page says it is the demo edition.
- `npm run build:showcase` and `npm run deploy:showcase` (in `frontend/`), `scripts/export_showcase.py`, `frontend/showcase/`. A test fails if the showcase data drifts from the sample.

## 2026-12-16 (sample chat and hackathon kit)
- Homepage: **Explore a sample chat** opens an invented five-person group with every section already generated, so visitors can try the app without uploading a private conversation or waiting for AI. The chat header says it is a sample. Each visitor gets a private copy, and opening it again returns the same one.
- The sample's analyses are real pipeline output, written by `scripts/build_sample.py` to `backend/app/data/sample/analysis.json`. Rerun the script after changing prompts, the schema or models.
- API: `POST /api/chats/sample`; chat summaries include `is_sample`. In public mode the sample has its own limit (60 per visitor per hour) and doesn't count as an upload.
- **Fixed:** `.gitignore` ignored every folder named `data/`, so `backend/app/data/characters.json` was never committed and character matching failed on a fresh clone. The rule now covers only the private data folders.
- **Fixed:** group Wrapped captions could describe the wrong person, because the prompt gave a roster code without a name. Facts now include names (`wrapped_group_v3`), and code drops captions that only name someone else.
- **Fixed:** internal evidence codes such as "(o1)" no longer appear in prose, and recurring phrases skip filler such as "i have".
- Universe: artwork slots are slim until an image exists. Removed the internal "Module" labels.
- `hackathon/`: abstract, demo script and judge Q&A.

## 2026-12-13 (recovery links)
- Each chat has a **Recovery link** (button in the chat header). Opening it in any browser moves the chat there, along with everything generated for it. This fixes chats "disappearing" when the hosted link changes. The link stays the same, and stops working when the chat auto-deletes.
- New `/recover` page: claims the chat from the link's `#` fragment, or from a pasted link (for a site that has moved to a new address). Linked from the nav and footer.
- API: `POST /api/chats/{id}/recovery` (owner only) and `POST /api/recover`. New table `chat_recovery` (hashed and encrypted tokens, cascade-deleted with the chat).
- `scripts/recovery_link.py`: lists stored chats (id, size and dates only) and prints a recovery link, so the owner can hand chats back after restarting `host.sh`.

## 2026-12-12 (graphics follow-up)
- Evidence buttons and the evidence drawer are colourless again (plain line bubble, neutral highlight).
- Monogram colours follow an irregular order, so neighbours in the people grid never share a colour along a row or down a column.
- Group page: a "who replies to whom" figure beside the archetype. It shows the most active people (up to 8) on a ring, with line weight from the measured reply counts, plus a caption naming the pair with the most back-and-forth.

## 2026-12-12 (inner-page graphics)
- Avatars are riso monograms: serif initials on a paper disc, with the person's plate colour (blue, red or yellow by roster position) offset behind. The plate slides out on hover in the people list.
- Evidence is consistently blue: the "N messages" buttons have a small bubble with a blue plate, and cited messages in the evidence drawer are marked in blue.
- AI job progress is a dot-matrix print line with a blinking print head. It still moves only with real progress.
- Lore timeline: a dotted rule that prints downward when scrolled into view, with riso nodes. Group awards get a rosette that draws in. Episode cards have a film-strip sprocket edge.
- The universe picker uses one glyph per world instead of off-palette colour dashes.
- Measured values (Overview total, Wrapped numbers and dates) are set in mono. Names on Wrapped cards stay in the serif.

## 2026-12-12 (typography and figures)
- New type system with three voices. Source Serif 4 (optical sizes) is used for everything read. IBM Plex Mono is used for everything measured or clicked: numbers, dates, labels, buttons, tabs, chart axes. Doto (dot matrix) is used only for the masthead. Replaces Geist and Instrument Serif.
- Small uppercase labels now share one `label-mono` utility. A dot-matrix `rule-dots` divider opens the homepage sections.
- The upload card is now continuous printer paper with sprocket holes and perforations; the blue offset plate is gone. The holes advance on hover, feed continuously while a file is dragged over, and the chosen file name prints in.
- Captioned figures in dotted frames (`components/glyphs.tsx`): the three homepage steps, and the empty states of person, pair, group, universe, Wrapped, lore and Ask. Each figure draws its lines in once, when scrolled into view, then its colour plate slides off-register. Reduced motion shows figures already drawn.

## 2026-12-12 (homepage redesign)
- Homepage restyled in a risograph editorial style: the upload dropzone is a bordered file card with a riso-blue plate behind it. The plate moves further out on hover and focus, further still when a file is dragged over, and settles close once a file is chosen.
- Evidence, Any language and Private each have a small monoline icon with an off-register colour fill (`components/glyphs.tsx`).
- New three-step section below the fold (WhatsApp, Personalities, Fiction) with offset numerals; "Your chats" is now an index list.
- On mobile, the upload card now comes before the feature notes. The date-format option moved under "Dates came out wrong?".
- Tokens: paper is a little less yellow; added `--riso-blue`, `--riso-blue-soft` and `--riso-yellow`. No raster images, and no characters on this screen.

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
