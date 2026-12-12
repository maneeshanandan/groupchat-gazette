# memory.md — persistent development context

_Last updated: 2026-12-12_

## Current state
All phases 0–12 are implemented and verified, including real Gemini (2026-12-12): `scripts.verify_gemini` passed on both text tiers, and `pytest -m live` passed. The live test ran roasts (with all upstream stages), group, a sitcom universe, lore, group Wrapped and Ask on a 160-message synthetic chat: 13 calls, all OK, ≈ $0.12 at paid-tier prices, ≈ 7 minutes in total (the first person-level job took 142s because it includes intelligence, behaviour, QA and personality). One earlier run hit two transient Gemini 5xx errors on `behaviour_window`; a rerun was clean. Gemini 5xx and unexpected errors are now logged by type/status (never content).

Verified on 2026-12-12:
- Backend: 37 tests pass (the live test is skipped without a key); ruff and mypy are clean.
- Frontend: `tsc`, `eslint` and `next build` are clean.
- Real servers behind the Next proxy: upload → stats → every page returns 200 → honest 503 → delete.
- Headless-Chrome screenshots of every page with the test-only fake provider (run from a scratch script, never wired into the app): no console errors.
- 30k-message synthetic chat through the full API: upload 0.4s, stats 1.6s; intelligence split into 31 chunks plus a hierarchical merge.

## Exact next steps
1. The user analyses a real export in the UI. Review output quality and cost per chat (`/api/chats/{id}/usage`).
2. Tune prompts based on real output, and bump prompt versions when meaning changes.
3. Optional: billing for images, then `verify_gemini --image`.

## Architectural decisions (details in docs/ARCHITECTURE.md)
- SQLite (WAL) with Fernet-encrypted blobs. One encrypted messages blob per chat. The raw upload is never written to disk.
- Anonymous session cookie `ycu_session`; only its SHA-256 is stored as `owner_id`.
- In-process asyncio job runner with persisted job rows. Interrupted jobs are marked failed on restart.
- Next.js rewrites `/api/*` to the backend, keeping requests same-origin; `proxyTimeout` is 180s.
- `LLMProvider` protocol → `GeminiProvider` (google-genai, `response_json_schema`). `AIClient` adds retries/backoff, schema repair, semantic-validation repair retry, a concurrency semaphore and usage accounting.
- Roster refs `P1..Pn` (most active first) and message ids `m0..mN` in prompts; participant ids are `p_` + sha256(normalised name)[:10].
- Ask AI: BM25 + Gemini query expansion (Hinglish/Devanagari variants) + topic evidence from intelligence + ±3 neighbouring messages, within an 18k-token budget.

## Technical discoveries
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
