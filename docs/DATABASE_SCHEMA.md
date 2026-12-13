# Database schema

SQLite at `$DATA_DIR/app.db` (default `data/app.db`), opened with `journal_mode=WAL`, `foreign_keys=ON` and `secure_delete=ON`, so deleted pages are zeroed. The schema is defined in `backend/app/db.py`. Every `BLOB` marked *encrypted* is a Fernet token made with `DATA_ENCRYPTION_KEY`.

## Tables

### `chats`
| Column | Type | Notes |
|---|---|---|
| id | TEXT PK | `chat_<uuid hex>` |
| owner_id | TEXT | SHA-256 of the session token (the token itself is never stored) |
| created_at / expires_at | TEXT (ISO) | `expires_at = created_at + RETENTION_HOURS` |
| chat_type | TEXT | `group` / `direct` |
| message_count, participant_count | INTEGER | for listings |
| meta | BLOB, *encrypted* | title, participants (names), date range, parse report |
| messages | BLOB, *encrypted* | all parsed messages (JSON) |

Indexes: `owner_id`, `expires_at`.

### `artifacts`: cached analysis outputs
| Column | Notes |
|---|---|
| id | PK |
| chat_id | FK → chats, `ON DELETE CASCADE` |
| kind | `intelligence, behaviour, profile, roasts, matches, group, pair, universe, wrapped_group, wrapped_individual, lore, ask_history` |
| subject | participant id / `pid:category` / `pidA\|pidB` / universe key / `''` |
| cache_key | hash of prompt version + schema version + config + upstream inputs; a mismatch means the artifact is stale |
| prompt_version, schema_version, model_id, config_hash, created_at | provenance |
| payload | *encrypted* JSON: `{data, qa, …}` |

`UNIQUE(chat_id, kind, subject)`: regenerating replaces the row.

### `jobs`
`id, chat_id (FK cascade), kind, subject, params (non-sensitive JSON), status (queued/running/succeeded/failed), progress_done, progress_total, progress_label, error_code, error_message, created_at, updated_at`. On startup, jobs left `queued`/`running` are marked failed so they can be retried.

### `chat_recovery`
`chat_id (PK, FK cascade), token_hash (UNIQUE, SHA-256 of the token), token (Fernet-encrypted, so the owner can be shown the same link again), created_at`. One row per chat, created the first time the owner asks for a recovery link. `/api/recover` looks the token up by hash and changes `chats.owner_id`.

### `ai_usage`
One row per model call: `chat_id (FK cascade), prompt_id, model_id, input_tokens, output_tokens, thinking_tokens, images, cost_usd (estimated), duration_ms, ok, error_code, created_at`. It holds no prompt or response content.

### `images`
`id, chat_id (FK cascade), universe_key, target (portrait:<pid>/poster/episode:<n>), file_name, mime_type, model_id, prompt_version, created_at`, with `UNIQUE(chat_id, universe_key, target)`. Image bytes are stored *encrypted* at `$DATA_DIR/images/<chat_id>/<random name>`. Chat deletion removes the directory.

### `schema_meta`
Key/value table that records the schema version.

## Lifecycle
- Retention: a cleanup loop runs at startup and every 30 minutes, and deletes expired chats, their rows (through cascade) and image files.
- User deletion: `DELETE /api/chats/{id}` or `DELETE /api/session`.
- Migration path: the SQL is isolated in `db.py` and `services/store.py`. Moving to Postgres means replacing those two modules.
