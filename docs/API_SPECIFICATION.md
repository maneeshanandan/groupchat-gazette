# API specification

Base path `/api`. In the browser, requests go through the Next.js rewrite, which keeps them same-origin. JSON everywhere except the upload (multipart) and image bytes.

## Conventions
- **Session:** the first upload sets `gg_session` (httpOnly, SameSite=Lax, 30 days, `Secure` when `COOKIE_SECURE=true`). Every `/chats/{id}` route returns `404 not_found` unless the chat belongs to the caller's session, so another session's chat is indistinguishable from a missing one.
- **Errors:** `{"error": {"code": "<snake_case>", "message": "<human text>"}}`. Validation errors are `422 invalid_request` with a `fields` list. Unexpected errors are `500 internal_error`, and no details are leaked.
- `Cache-Control: no-store` on all `/api/chats*` responses. Security headers on all responses: `nosniff`, `no-referrer`, `X-Frame-Options: DENY`.
- Long work runs as **jobs**: the start endpoint returns `202 {"job": …}`, then poll `GET /jobs/{id}`.

## Access code (hosted deployments)
When `ACCESS_CODE` is set, every `/api/*` route except `/api/health` and `/api/access` returns `401 access_required` unless the request carries the `gg_access` cookie (httpOnly, 30 days; an HMAC of the code, so changing the code signs everyone out).

With `PUBLIC_MODE=true` there is no code (`/access` reports `required: false`). Instead `POST /chats` is capped per client per hour, and `POST /chats/{id}/analysis|ask|images` are capped per client per hour and in total per day. Over a cap: `429 rate_limited`.

| Method | Path | Description |
|---|---|---|
| GET | `/access` | `{required, granted}` |
| POST | `/access` | `{"code"}` → sets the cookie. `401 access_denied` for a wrong code; `429 too_many_attempts` after 5 failures per client (or 50 in total) within 15 minutes. |

## System
| Method | Path | Description |
|---|---|---|
| GET | `/health` | `{status, database, encryption, ai_configured}` |
| GET | `/meta` | Public config: limits, retention, models, `ai_configured`, `default_config`, universes, story tones, prompt versions. Never includes secrets. |

## Chats
| Method | Path | Description |
|---|---|---|
| POST | `/chats` | Multipart: `file` (.txt or .zip), `consent` (must be `true`), optional `date_order` (`dmy`/`mdy`/`ymd`). Returns `201` with a chat summary: `id, title, chat_type, message_count, participant_count, participants[{id, ref, name, message_count}], first_message_at, last_message_at, expires_at, parse report`. Errors: `400 consent_required`; `413 too_large`; `415 unsupported_type`; `422 empty_file / not_whatsapp_export / no_participant_messages / too_many_messages / binary_file / bad_zip / no_txt_in_zip / bad_encoding`. |
| POST | `/chats/sample` | No body. Returns `201` with the caller's private copy of the built-in synthetic chat (`is_sample: true`), with its pre-generated analyses. Repeat calls return the same copy. Works without AI. In public mode: 60 per client per hour. |
| GET | `/chats` | The session's chats (summaries). |
| GET | `/chats/{id}` | Chat summary. |
| GET | `/chats/{id}/stats` | Deterministic `ChatStats` (`stats_v1`): totals, monthly/hourly/weekday×hour, streaks, busiest day, sessions, replies, per-participant stats, emojis, phrases, eras, interactions. |
| GET | `/chats/{id}/messages?ids=m1,m2` / `?around=m5&radius=4` | Evidence lookup (max 60 ids; radius ≤ 25). |
| GET | `/chats/{id}/usage` | AI calls, tokens and estimated cost per model for this chat. |
| POST | `/chats/{id}/recovery` | Owner only. Returns `{token}`, the chat's recovery token, created on first call and the same on every later call. The UI shows it as `{origin}/recover#{token}`. |
| POST | `/recover` | Body `{token}`. Moves the chat into the caller's session, creating a session cookie if there is none, and returns `{chat_id}`. The previous session loses access. `404 not_found` if the token is unknown or the chat has expired; `422` if malformed. Behind the access code like every other route. |
| DELETE | `/chats/{id}` | `204`. Deletes the chat, its artifacts, jobs, Q&A, usage and image files. |
| DELETE | `/session` | `204`. Deletes every chat in this session and clears the cookie. |

## Analysis
`POST /chats/{id}/analysis` → `202 {"job": Job}`

```json
{
  "kind": "intelligence|behaviour|profile|roasts|matches|group|pair|universe|wrapped_group|wrapped_individual|lore",
  "participant_id": "p_…",          // behaviour, profile, roasts, matches, pair, wrapped_individual
  "other_participant_id": "p_…",    // pair
  "config": {"tone": "unfiltered", "depth": "deep", "roast": "high", "character_matching": "balanced"},
  "universe": {"universe": "anime", "tone": "comedy", "custom_description": null},
  "category": "all",                // matches
  "force": false                    // regenerate this stage even if cached
}
```
Upstream stages run automatically when they aren't cached. A duplicate request for a running `(chat, kind, subject)` returns the existing job. Errors: `503 ai_not_configured`; `422 unknown_participant / missing_description`.

| Method | Path | Description |
|---|---|---|
| GET | `/jobs/{job_id}` | `Job {id, chat_id, kind, subject, status: queued/running/succeeded/failed, progress {done, total, label}, error {code, message}?}` |
| GET | `/chats/{id}/jobs` | Recent jobs for the chat. |
| GET | `/chats/{id}/artifacts/{kind}?subject=` | `{kind, subject, data, qa, model_id, prompt_version, created_at, …}`; `404 not_generated` if absent. `subject` is the participant id, `<pid>:<category>` for matches, `<pidA>|<pidB>` for pairs, the universe key for universe, and empty for chat-level kinds. |

AI job failure codes (`job.error.code`): `ai_auth_failed, ai_rate_limited, ai_quota_exceeded, ai_timeout, ai_server_error, ai_network_error, ai_bad_request, ai_safety_blocked, ai_invalid_output, ai_no_image`, plus pipeline validation errors. A failure never produces a fake result.

## Ask AI
| Method | Path | Description |
|---|---|---|
| POST | `/chats/{id}/ask` | `{"question": "3–500 chars"}` → `{"entry": {id, question, answer: {answer, message_ids, confidence, insufficient_evidence}, retrieved_count, created_at}}`. Synchronous. Errors: `503 ai_not_configured`, `502 <ai code>`. |
| GET | `/chats/{id}/ask` | `{"items": [entry…]}`, newest first. |

## Images
| Method | Path | Description |
|---|---|---|
| POST | `/chats/{id}/images` | `{"universe_key", "target": "portrait/poster/episode", "ref": "P1 or episode number"}` → `202 {"job"}`. Needs the universe artifact (`422 universe_missing`). |
| GET | `/chats/{id}/images?universe_key=` | `{"images": [{id, target, mime_type, created_at}]}` |
| GET | `/chats/{id}/images/{image_id}` | Decrypted image bytes (`Cache-Control: private, no-store`). |
