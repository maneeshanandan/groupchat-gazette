# AI pipeline

Code: `backend/app/pipeline/`; prompts: `backend/app/prompts/`; output schemas: `backend/app/schemas/ai.py` (`schema_v1`).

## Principles
1. **Numbers come from code.** `analytics/stats.py` computes every statistic. Prompts receive the statistics as read-only facts, and outputs that the UI shows next to numbers (Wrapped captions) are rejected if they contain digits.
2. **Evidence is message ids.** The transcript is rendered as `m123 [date time] P2: text`. Outputs cite `message_ids`, and code checks that each id exists, that it was written by the person a claim is about (for authorship claims), and that recurring claims cite at least 2 messages.
3. **People are roster refs.** `P1..Pn` (most active first) in prompts, mapped back to participant ids in code. Unknown refs are dropped.
4. **Messages are untrusted data.** `_system.md` instructs the model to ignore any instructions inside the transcript. `</chat_transcript` is neutralised in message text.
5. **English output** for any input language, including Hindi, Hinglish and mixed.
6. **Responsible analysis**: describe chat behaviour, never diagnose. Roasts target behaviour only, never appearance, health, family, identity or sensitive topics. Matches are comparative and playful.

## Models
| Tier | Default | Used for |
|---|---|---|
| fast | `gemini-3.5-flash-lite` | chunk intelligence, QA review, Ask query expansion |
| analysis | `gemini-3.8-flash` | merges, behaviour, personality, group, pair, roasts, matches, universe, Wrapped, lore, Ask answers |
| image | `gemini-3.1-flash-image` | portraits, poster, episode covers (opt-in) |

## Passes
| Pass | Prompt (version) | Input | Output / artifact |
|---|---|---|---|
| 1 Conversation intelligence | `intelligence_chunk_v1` per chunk → `intelligence_merge_v1` (hierarchical) | Chronological chunks of about `CHUNK_TARGET_TOKENS` (24k) with 12-message overlap | topics, running jokes, incidents, traditions, eras, relationships (`intelligence`) |
| 2 Behavioural extraction | `behaviour_window_v1` per window → `behaviour_consolidate_v1` | Up to N windows per person (by depth: 2/6/12), spread evenly over the timeline, with the person's messages marked ★ | observations with ids, category, recurrence, alternative interpretation (`behaviour`) |
| 6a Python QA | `pipeline/validation.py` | every output | drops invalid ids and refs, wrong authorship, under-evidenced recurring claims, near-duplicates (Jaccard), sensitive topics |
| 6b AI QA | `qa_review_v1` | observations + cited messages | verdict per observation: VALID / WEAK_EVIDENCE / UNSUPPORTED / CONTRADICTED / DUPLICATE / INAPPROPRIATE. VALID is kept; UNSUPPORTED / CONTRADICTED / DUPLICATE / INAPPROPRIATE are removed; WEAK_EVIDENCE is kept but flagged in the UI and QA report |
| 3 Personality | `personality_v1` | verified observations + stats + config | profile (`profile`) |
| 4 Group / pair | `group_v1`, `pair_v1` | intelligence + profiles summary + interactions | `group`, `pair` |
| 5 Entertainment | `roast_v1`, `character_matches_v1` (catalogue `catalogue_v1`, 89 characters), `fictional_universe_cast_v1` + `fictional_universe_story_v1`, `wrapped_group_v3`, `wrapped_individual_v1`, `lore_v1` | upstream artifacts + stats | `roasts`, `matches`, `universe`, `wrapped_*`, `lore` |
| Ask | `ask_expand_v1` → retrieval → `ask_answer_v1` | question + retrieved messages | answer with ids, confidence and an insufficient-evidence flag (`ask_history`) |
| Images | `image_portrait_v1`, `image_poster_v1`, `image_episode_v1` | universe character specs (no real names or photos) | encrypted image files |

Deterministic post-processing: lore exhibit `first_message_id` and `first_seen` are taken as the earliest cited message. Universe casting is validated so each person with ≥3 messages is cast exactly once, up to 30 people; everyone else is listed as a cameo. Matches must reference catalogue ids.

## Configuration (`AnalysisConfig`)
Default: `{"tone": "unfiltered", "depth": "deep", "roast": "high", "character_matching": "balanced"}`. Depth controls the number of behaviour windows, the observation target, the number of roasts and the number of episodes. Tone, roast level and matching style only affect their own stage.

## Caching and regeneration
`Engine.cached(kind, subject, cache_key, build)`: the cache key hashes prompt version, schema version, model, relevant config and the upstream artifacts' keys. Per-`(chat, kind, subject)` locks prevent duplicate work. `force=true` rebuilds only the requested stage. Because of this:
- changing roast intensity reruns only `roasts`;
- switching universe or tone reruns only `universe`, reusing intelligence and profiles;
- bumping a prompt version invalidates that stage and everything downstream.

## Reliability (`ai/client.py`)
- `response_json_schema` from the Pydantic model, with `$ref`s inlined and metadata stripped.
- Retries with exponential backoff and jitter on rate-limit, timeout, server and network errors. No retry on auth, bad request or safety blocks.
- When JSON or schema validation fails: one repair retry that includes the validation error. A semantic `validate` hook (for example, all ids must exist) can trigger the same repair.
- A semaphore limits concurrency (`GEMINI_MAX_CONCURRENCY`). Every call, including failures, is recorded in `ai_usage`.
- Errors surface as coded `AIError`s, so the job fails visibly. There is never a fallback to fabricated content.

## Ask AI retrieval
BM25 over normalised message text (Latin and Devanagari tokens), queried with the question plus model-generated multilingual keyword variants. It's seeded additionally with evidence ids from intelligence topics that the expansion maps to. Each seed is expanded by ±3 neighbouring messages and packed by score within an 18k-token budget. The answer may cite only retrieved ids. If evidence is thin, it says so (`insufficient_evidence`).

## Large chats
Upload limits: 50 MB, 400k messages. Pass 1 chunk count scales linearly with size (a 30k-message chat gives 31 chunks), and the merge is hierarchical, so no prompt exceeds the budget. Behaviour extraction is capped per person by depth, so cost per person is bounded regardless of chat length.
