# Security and privacy

Group chats contain private messages from people who never signed up for this app. The design minimises what's kept, encrypts what is kept, and deletes it quickly.

## Data handling
| Data | Where | Protection | Lifetime |
|---|---|---|---|
| Raw upload | memory only | never written to disk; dropped after parsing | the request |
| Parsed messages, names, chat title | `chats.meta` / `chats.messages` | Fernet-encrypted | until expiry (default 72h) or deletion |
| Analyses, Q&A history | `artifacts.payload` | Fernet-encrypted | same |
| Generated images | `data/images/<chat>/…` | Fernet-encrypted files, served only to the owner | same |
| Usage accounting | `ai_usage` | contains no content | same (cascade) |
| Recovery token | `chat_recovery` | SHA-256 for lookup plus a Fernet-encrypted copy; 256-bit random | until the chat expires or is deleted (cascade) |
| Session token | browser cookie | httpOnly, SameSite=Lax, `Secure` in production; DB stores only its SHA-256 | 30 days |

SQLite runs with `secure_delete=ON`. Retention cleanup runs at startup and every 30 minutes.

## Access control
There are no accounts. Each browser gets an anonymous session, and every chat, artifact, job, message, image and Q&A route resolves the chat through `require_chat`, which filters by `owner_id`. Chats from other sessions return `404`, so their existence isn't leaked. Tests cover cross-session access.

**Recovery links.** Sessions are per hostname, so a new tunnel address (or a new browser) loses access. The owner can show a chat's recovery link, `/recover#<token>`. Opening it moves the chat to that browser (`POST /api/recover`), and the old session gets `404`. The token is 256 bits from `secrets`, stored only as a SHA-256 hash plus an encrypted copy. It sits in the URL fragment, so it never reaches server or proxy logs or a `Referer`; the page sends it in a POST body, and it is never logged. It is a bearer credential: anyone holding it can take the chat over until it expires, as the UI says. Unknown and expired tokens both return the same `404`. The owner of the machine can print a link for a hosted chat with `scripts/recovery_link.py`, which lists chats by id, size and dates only.

## Hosted access
A hosted deployment sets `ACCESS_CODE`. Without the code nobody can upload, read or run AI; only the health check and the code endpoint are open. Codes are compared in constant time, and wrong guesses are throttled per client (by Cloudflare's `CF-Connecting-IP`) and globally. The cookie is an HMAC of the code keyed by `DATA_ENCRYPTION_KEY`, so it reveals nothing and is invalidated when the code changes. `scripts/host.sh` will not open a tunnel without a code unless the owner chooses `--public`. Public mode trades the code for caps: per-visitor hourly limits on uploads and AI runs and a daily total for AI runs, so a leaked link can't drain the Gemini credit or fill the disk. Chats stay private to each visitor's own session cookie in both modes.

## Secrets
- `GEMINI_API_KEY` and `DATA_ENCRYPTION_KEY` are read from environment or `backend/.env` (gitignored, created with mode 600). They are typed `SecretStr` and never logged, returned by `/api/meta`, or sent to the frontend. The browser only talks to `/api/*` through the same-origin proxy.
- Losing `DATA_ENCRYPTION_KEY` makes stored chats unreadable. That's intended. Rotating the key means existing chats must be deleted.

## Logging
Logs contain ids, counts, durations and error codes only, never message text, names, titles or questions. Third-party HTTP loggers (httpx, google_genai) are set to WARNING so request bodies aren't logged.

## Third parties
Message text is sent to the Google Gemini API **only** when the user starts an AI analysis or asks a question. Statistics never leave the server. The Privacy page explains this to users. Free-tier Gemini usage may be used by Google to improve its products, so production deployments should use a paid-tier project; this is documented in DEPLOYMENT.md.

## Input safety
- Upload limits: size (`MAX_UPLOAD_MB`), message count, binary detection, zip-bomb caps, only `.txt`/`.zip`.
- Consent checkbox required to upload.
- Prompt injection: messages are wrapped as untrusted data, the system prompt forbids following embedded instructions, and the closing-tag sequence is neutralised. Outputs are schema-validated and ids are checked, so injected content can't add fake evidence. Tests cover the parsing of instruction-like messages (`injection.txt`) and transcript neutralisation.
- Pydantic validation and length limits on all request bodies. Generic 500s don't leak internals.

## Responsible output
- Analyses describe chat behaviour, never diagnose, and label interpretation versus observation in the UI.
- A sensitive-topic filter drops observations touching on appearance/body, physical or mental health, bereavement and trauma, religion and caste, sexuality, and financial hardship. Roasts are limited to behaviour. The AI QA can mark items INAPPROPRIATE, and those items are removed.
- A disclaimer appears on every page ("Entertainment, not psychology").

## HTTP hardening
`X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `Cache-Control: no-store` on chat routes. CORS is limited to `ALLOWED_ORIGINS`; normal use is same-origin through the proxy anyway.

## Known gaps / production notes
- Serve over HTTPS and set `COOKIE_SECURE=true`.
- No rate limiting per session in-app; put the backend behind a reverse proxy with rate limits in production.
- A single-process design means the encryption key sits in that process's memory, as with any app-level encryption.
