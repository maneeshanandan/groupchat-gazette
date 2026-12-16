# Testing

## Backend (`backend/`)
```bash
.venv/bin/pytest                 # live Gemini tests excluded (addopts -m 'not live')
.venv/bin/pytest -m live -s      # real Gemini calls; skipped when GEMINI_API_KEY is empty
.venv/bin/ruff check app tests scripts
.venv/bin/ruff format --check app tests scripts
.venv/bin/mypy app
```

| File | Covers |
|---|---|
| `test_parser.py` | Android 12h/24h, iOS, dotted and Y-M-D dates, ambiguous date order, multiline, system/media/deleted, group vs direct, malformed/empty/system-only files, upload decoding (UTF-16, zip, binary, size), 120k-message performance, prompt-injection text stays plain data |
| `test_stats.py` | Exact statistics on fixtures (hourly, streaks, sessions, emojis, phrases, eras) |
| `test_ai_client.py` | Retries/backoff, error categorisation, schema repair, semantic validation retry, usage recording, JSON-schema conversion (including the `title` property regression) |
| `test_pipeline_units.py` | Chunk coverage and overlap, participant window spread, validation rules, BM25 retrieval |
| `test_api.py` | Full pipeline over HTTP, access control between sessions, encryption at rest (no plaintext in the DB file), cache reuse (roast regeneration doesn't rerun personality; a universe switch reuses intelligence), Wrapped captions without digits, lore first ids, Ask, images, deletion, honest AI failure (no artifact written), unconfigured AI → 503, `/meta` and `/health` agreement, session deletion |
| `test_access.py` | Access gate: off by default, blocks all but health and access, wrong-code throttling, right code grants access, a code change invalidates cookies |
| `test_recovery.py` | Recovery links: stable owner-only token (not stored in plaintext), recovery moves the chat to a new or existing session and locks out the old one, invalid/malformed/expired tokens rejected, token deleted with the chat |
| `test_sample.py` | Sample chat: the bundle cites only messages in its export and covers every section, opens without an AI key, one private copy per visitor, separate public-mode cap |
| `test_live_gemini.py` | Real structured calls on both text tiers (marker `live`) |

**Fixtures** in `tests/fixtures/` are synthetic. Never add real exports.

**`tests/fake_provider.py`** is a test-only provider that generates schema-valid output, citing only message ids present in the prompt and picking catalogue ids from the catalogue block. It lets the whole pipeline be tested deterministically. It is never imported by `app/`.

## Frontend (`frontend/`)
```bash
npx tsc --noEmit
npm run lint
npm run build
```

## Manual / integration checks performed (2026-12-12)
- Ran both servers (`uvicorn` + `next start`). Through the proxy: health → upload `ios_group.txt` → stats → all chat routes return 200 → analysis returns `503 ai_not_configured` → delete returns 204. The server log contained no chat content.
- Ran headless Chrome over every page with the backend temporarily using the fake provider (from a scratch script, not part of the app): zero console errors. Screenshots were reviewed, and the fixes are listed in CHANGELOG.
- A synthetic 30,000-message chat through the API with the fake provider: upload 0.4s, stats 1.6s; 31 intelligence chunks and a hierarchical merge; every analysis kind succeeded.

## Live Gemini (2026-12-12)
- `scripts.verify_gemini`: both text tiers returned validated structured output.
- `pytest -m live`: passed in 6m53s. 13 calls, all OK, ≈ $0.12. Jobs: 142s (roasts with all upstream stages), 47–72s each for the others. Live jobs use a 600s wait (`LIVE_TIMEOUT`).

## Not yet verified
- Image generation against the real image model (needs billing).
