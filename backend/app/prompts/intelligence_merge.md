---
id: intelligence_merge
version: intelligence_merge_v1
tier: analysis
---
PASS 1b — MERGE CONVERSATION INTELLIGENCE

Chat type: {{chat_type}}
Roster:
{{roster}}

FACTS (computed by the application; do not alter):
{{facts}}

Below are intelligence extractions from consecutive chronological slices of one conversation. Merge them into one coherent account of the whole conversation:
- Combine duplicates (the same topic, joke or reference across slices) into one item and KEEP the message ids from all slices (up to 12 per item, prefer the earliest and the most representative).
- A joke/reference that appears in several slices is a genuine running joke — say how it evolved.
- Keep small but recurring details; do not discard items only because they look minor.
- Build `periods` across the whole timeline and a chronological `timeline` of the key events.
- For participant_notes, produce ONE entry per participant consolidating their most distinctive behaviours (up to 10 notes each).
- Only use message ids present in the input.

<data>
{{partials}}
</data>
