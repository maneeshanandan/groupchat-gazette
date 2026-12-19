# memory.md — persistent development context

_Last updated: 2026-12-16_

## Current state
All phases 0–12 are implemented and verified, including real Gemini (2026-12-12): `scripts.verify_gemini` passed on both text tiers, and `pytest -m live` passed. The live test ran roasts (with all upstream stages), group, a sitcom universe, lore, group Wrapped and Ask on a 160-message synthetic chat: 13 calls, all OK, ≈ $0.12 at paid-tier prices, ≈ 7 minutes in total (the first person-level job took 142s because it includes intelligence, behaviour, QA and personality). One earlier run hit two transient Gemini 5xx errors on `behaviour_window`; a rerun was clean. Gemini 5xx and unexpected errors are now logged by type/status (never content).

Verified on 2026-12-12:
- Backend: 37 tests pass (the live test is skipped without a key); ruff and mypy are clean.
- Frontend: `tsc`, `eslint` and `next build` are clean.
- Real servers behind the Next proxy: upload → stats → every page returns 200 → honest 503 → delete.
- Headless-Chrome screenshots of every page with the test-only fake provider (run from a scratch script, never wired into the app): no console errors.
- 30k-message synthetic chat through the full API: upload 0.4s, stats 1.6s; intelligence split into 31 chunks plus a hierarchical merge.

## Real-output review (2026-12-12)
- Local config: `GEMINI_MODEL_ANALYSIS=gemini-3.5-flash-lite`, because the free tier caps `gemini-3.8-flash` at 20 requests/day.
- Reviewed real Gemini output on a synthetic Hinglish chat and on the owner's real export (28 people, 1,902 messages; outputs deleted after review). Results: English-only, all citations valid, the injection was ignored, off-topic questions answered "not in the chat", and QA removed political, disease and misattributed items.
- Fixed from the review: a roast mocked a reaction to a friend's surgery (roast_v2/qa_review_v2); Wrapped captions were generic (wrapped_*_v2); roster refs ("P1") leaked into prose for phone-number names, and are now replaced with display names in `sanitize` (profiles and matches now sanitised too); the digit check flagged digits from the chat title and phone-number names.
- Judgement call left to the owner: the default roast level "high" produces some edgy lines (e.g. "programmed on low self-esteem").

## Hosting (Phase 13, 2026-12-12)
- The owner hosts from their Mac: `./scripts/host.sh` starts a Cloudflare Quick Tunnel (random trycloudflare link, changes on restart) in front of a separate production instance on 3100/8100 with `data/hosted/`.
- `ACCESS_CODE` lives in `backend/.env`; it was auto-generated and never shown in chat.
- Public mode (owner request): `./scripts/host.sh --public` removes the code and turns on usage caps (`PUBLIC_*` settings). The default is still code-gated.
- Hosting stays Mac-only (owner's decision): they declined a $5/mo Cloudflare plan and a free VM. A Cloudflare Workers Builds project linked to the GitHub repo fails to build; advised deleting it or disconnecting Git.
- No domain yet. Upgrade path: a domain on Cloudflare, a named tunnel and Cloudflare Access. Fully-Cloudflare hosting would need D1/R2 because container disk is ephemeral.

## Recovery links (2026-12-13)
- Why: sessions are per hostname and Quick Tunnel links change on restart, so visitors lost their chats (the data was still in `data/hosted/`).
- `chat_recovery` table; `POST /api/chats/{id}/recovery` (owner) and `POST /api/recover` (moves `owner_id`). The token goes in the URL fragment (`/recover#…`). `scripts/recovery_link.py --data-dir data/hosted list|link ID --base URL` lets the owner reissue links.
- The token is a bearer key: the old session loses the chat when someone recovers it. There is no rotation or revocation; deleting the chat is the revocation. Add rotation only if asked.
- Reaches the hosted site only after the owner restarts `host.sh`, which rebuilds.
- Preview builds are now made from a scratchpad copy of `frontend/`, with node_modules cloned via `cp -c` because symlinks fail under Turbopack. Building in place overwrites the `.next` that the hosted `next start` serves.

## Homepage design (2026-12-12)
- Risograph editorial style, based on the owner's references (Belle Duffner portfolio, Woset, Papyrcuts poster). Colour appears only as off-register plates behind black line work: riso blue, the vermilion accent and riso yellow.
- Owner's rule: no decorative doodles or characters on the upload screen. Characters belong to the homepage/example sections only. Every glyph must illustrate a product fact.
- Type system (owner asked for Making Software–inspired typography): serif = read (Source Serif 4), mono = measured/clicked (IBM Plex Mono; `.tabular` and `.label-mono` set it), Doto dot matrix = masthead only. It applies across the whole app.
- Figures: `Figure` + drawings in `components/glyphs.tsx`. Lines use currentColor and carry pathLength=1 for the draw-in. Plates are offset via CSS (`[data-plate]`). `AnalysisPanel` takes `figure={{ caption, drawing }}` for its empty state. Keep figures limited to contextual spots.
- The upload card is printer paper (`.feedpaper`), with no offset plate (owner disliked the blue "border").
- Colour meanings: evidence UI stays colourless (owner asked); each person keeps one plate colour via `AVATAR_ORDER` (irregular, no repeats in a 3-column grid); yellow = awards and fiction props. Group page has a measured reply map (`ReplyMap`, from `stats.interactions`). Measured values are mono; names and prose are serif. `DrawOnView` plays the draw-in for a group of glyphs.
- To review result pages without Gemini: a scratch script runs `create_app(make_settings(tmp), provider=FakeProvider())` on another port, plus `BACKEND_URL=... next build && next start` on another port, built from a copy of `frontend/` (see Recovery links).

## Azure hosting (2026-12-19)
- The full app is live at https://groupchat-gazette.indiasouthcentral.cloudapp.azure.com (owner's Azure for Students subscription, region policy allows only five regions). Server, update and removal steps: docs/DEPLOYMENT.md. The SSH key is `~/.ssh/gazette_azure`; the address is recorded in `data/azure-server`.
- This replaces the showcase as the permanent link. The showcase was never deployed as far as we know.
- Verified live: sample, upload, Gemini run, question, caps against forged headers, data after a reboot, Chrome click-through. No backup of the server's data or encryption key.

## Static showcase (2026-12-16)
- The owner wants a permanent Cloudflare address without the Mac, and again declined the $5/month plan. Chosen: a static showcase of the sample on free `workers.dev` (`npm run deploy:showcase`). The full app stays Mac-hosted.
- `NEXT_PUBLIC_SHOWCASE=1` switches `lib/api.ts` to `lib/showcase.ts` (reads `frontend/showcase/data.json`). New UI that needs a server must be hidden when `SHOWCASE` is true.
- Free hosts checked for the full app: Hugging Face Docker Spaces need a paid plan; Render free sleeps after 15 minutes and loses its disk.

## Hackathon kit and sample chat (2026-12-16, branch `hackathon`)
- `POST /api/chats/sample` gives each visitor a private copy of an invented chat with real pre-generated results (`backend/app/data/sample/`, built by `scripts/build_sample.py`; working state in `data/sample-build/`). Rebuild after prompt, schema or model changes.
- Seeded artifact rows use the id `<original>@<chat id>`; `get_artifact` strips the suffix because downstream cache keys hash upstream ids.
- `hackathon/` has the abstract, demo script and judge Q&A. Its figures (78 checked, 9 removed, about $0.22) come from the current bundle; update them if it is rebuilt.
- Previews started from `backend/` inherit `ACCESS_CODE` from `.env`; set `ACCESS_CODE=` to skip the gate.

## Exact next steps
1. The user analyses a real export in the UI. Review output quality and cost per chat (`/api/chats/{id}/usage`).
2. Tune prompts based on real output, and bump prompt versions when meaning changes.
3. Optional: billing for images, then `verify_gemini --image`.

## Architectural decisions (details in docs/ARCHITECTURE.md)
- SQLite (WAL) with Fernet-encrypted blobs. One encrypted messages blob per chat. The raw upload is never written to disk.
- Anonymous session cookie `gg_session`; only its SHA-256 is stored as `owner_id`.
- In-process asyncio job runner with persisted job rows. Interrupted jobs are marked failed on restart.
- Next.js rewrites `/api/*` to the backend, keeping requests same-origin; `proxyTimeout` is 180s.
- `LLMProvider` protocol → `GeminiProvider` (google-genai, `response_json_schema`). `AIClient` adds retries/backoff, schema repair, semantic-validation repair retry, a concurrency semaphore and usage accounting.
- Roster refs `P1..Pn` (most active first) and message ids `m0..mN` in prompts; participant ids are `p_` + sha256(normalised name)[:10].
- Ask AI: BM25 + Gemini query expansion (Hinglish/Devanagari variants) + topic evidence from intelligence + ±3 neighbouring messages, within an 18k-token budget.

## Technical discoveries
- Tailwind 4: unlayered CSS in globals.css beats utility classes. Put element resets (e.g. `button { font: inherit }`) in `@layer base`.
- `to_json_schema` must strip metadata `title`/`default` but **not** properties named `title`. A regression test covers this.
- Starting jobs from a sync FastAPI endpoint runs it in the threadpool (no event loop), so job-starting endpoints are `async def`.
- Next 16 with cacheComponents: `useParams`/`useSearchParams` need a `<Suspense>` boundary. Run `npx next typegen` to get `LayoutProps` types.
- Tailwind 4: next/font variables must not share names with theme tokens, or the fonts become cyclic `var()` references.
- React 19 eslint (`react-hooks/set-state-in-effect`): hooks store `{key, result}` and derive loading state instead of calling setState synchronously in effects.
- BSD sed has no `\b`; use Python for regex rewrites.
- Keep invisible and emoji-range characters as `\u` escapes in Python source, because ruff unsafe fixes can turn them literal.

## Dependencies (pinned)
- Backend: `backend/requirements*.txt` (FastAPI 0.168, Pydantic 2.14, google-genai 3.9.0, cryptography).
- Frontend: Next 16.5.1, React 19.3, Tailwind 4.3.
- Models: `gemini-3.8-flash` (analysis), `gemini-3.5-flash-lite` (fast), `gemini-3.1-flash-image` (images; no free tier). Prices are in `app/ai/pricing.py`.

## Known issues / limitations
- Output quality has only been checked on synthetic chats so far. Person-level analyses take 1–3 minutes on real Gemini (async jobs with progress).
- Ask AI is a synchronous request. A very slow model call could hit the 180s proxy timeout; it would then surface as an error, not a fake answer.
- Images depend on Gemini image-model availability and billing. Failures are shown per slot and never block text.
- A single process holds an in-memory chat LRU and job runner, so it can't scale horizontally without moving jobs to a queue (documented in DEPLOYMENT.md).
- The character catalogue is curated (89 entries). Matches outside the catalogue are rejected by validation.
