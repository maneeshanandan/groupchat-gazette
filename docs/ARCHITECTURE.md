# Architecture

## Overview

```
Browser ──► Next.js (frontend/, port 3000)
              │  /api/* rewritten (same-origin proxy)
              ▼
           FastAPI (backend/, port 8000)
              ├─ parsing/      WhatsApp export parser (pure Python, no I/O)
              ├─ analytics/    deterministic statistics (pure Python)
              ├─ ai/           provider abstraction + Gemini implementation + prompt loader
              ├─ prompts/      versioned prompt templates (*.md)
              ├─ schemas/      Pydantic models for every AI output + API payloads
              ├─ pipeline/     six-pass analysis orchestration, chunking, retrieval, validation (QA)
              ├─ services/     chat store, artifact cache, job runner, images, cleanup
              ├─ api/          HTTP routers
              └─ storage       SQLite (data/app.db) + encrypted blobs; images on disk (data/images/)
                              │
                              ▼
                        Google Gemini API (text + image models)
```

Single deployable backend process + single frontend process. No microservices, no external queue, no Docker requirement.

## Key decisions

| Area | Decision | Reason |
|---|---|---|
| Database | SQLite (stdlib `sqlite3`, WAL mode) | Zero external setup; single-node app; data is small & per-chat. Repository layer isolates SQL so Postgres can replace it later. |
| Sensitive data at rest | Fernet (AES-128-CBC + HMAC) encryption of message blobs, analysis artifacts, Q&A and images, key from `DATA_ENCRYPTION_KEY` | Conversations are private multi-party data. A copied DB file is useless without the key. |
| Message storage | One encrypted JSON blob per chat (parsed messages) | Chats are always processed as a whole; avoids per-row encryption overhead and plaintext indexes. |
| Background jobs | In-process asyncio worker; job state persisted in SQLite; real step-based progress | No Redis/Celery needed at this scale. Interrupted jobs are marked failed on restart (honest) and can be retried. |
| Identity / access control | Anonymous session: random 256-bit token in an httpOnly, SameSite=Lax cookie; DB stores only its SHA-256 hash as `owner_id`. Every chat query is filtered by owner. | No accounts needed for a privacy-first single-use product; prevents cross-user access. |
| Frontend → backend | Next.js rewrites `/api/*` to backend | Same-origin cookies, no CORS exposure, API key never reaches browser. |
| AI provider | `LLMProvider` protocol; `GeminiProvider` implementation using `google-genai` with `response_json_schema` + Pydantic validation | Swappable providers; structured outputs; validation at the boundary. |
| Prompts | Markdown files with front-matter `id`/`version`, rendered with explicit variables | Versioned, reviewable, separate from logic. Prompt version is part of the cache key. |
| Retrieval (Ask AI) | Hybrid: Gemini query expansion (multilingual keywords incl. Hinglish/Devanagari) + BM25 over messages + topic/lore evidence from Conversation Intelligence + neighbouring context | Works on Hinglish without an embedding store; cheap; grounded with message IDs. |
| Statistics | Computed only in `analytics/`; AI receives them as read-only facts and never outputs numbers that are displayed | Prevents hallucinated statistics. |
| Images | Gemini image model, generated on explicit request; stored encrypted on disk; served via owner-checked endpoint | Optional & modular: failures never block text analysis. |
| Retention | Chats expire after `RETENTION_HOURS` (default 72); manual delete of a chat or all session data | Data minimisation. |

## Data lifecycle

1. Upload (multipart) → size/type checks → decode → parse in memory → raw file **discarded** (never written to disk).
2. Parsed messages + participants encrypted and stored; chat metadata (counts, date range, participant names) stored for listing. Participant names are stored encrypted inside the blob; metadata rows only store counts.
3. Analyses run as jobs; each AI output validated (Pydantic + Python QA + AI QA) and stored encrypted as an *artifact* keyed by `(chat, kind, subject, cache_key)`.
4. Expiry or user deletion removes chat, artifacts, jobs, Q&A and image files.

## Analysis pipeline (see docs/AI_PIPELINE.md)

Pass 1 Conversation Intelligence (chunked, merged) → Pass 2 Behavioural Extraction (per participant, windowed, consolidated) → Pass 3 Personality Synthesis → Pass 4 Group & Pair → Pass 5 Entertainment (roasts, matches, universe, wrapped, lore) → Pass 6 QA (Python validators + AI reviewer). Each stage is cached; later stages depend on earlier cached artifacts so changing roast intensity or universe never re-runs extraction.
