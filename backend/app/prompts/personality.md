---
id: personality
version: personality_v1
tier: analysis
---
PASS 3 — PERSONALITY SYNTHESIS for {{subject_name}} ({{subject_ref}})

Configuration: tone={{tone}}, depth={{depth}}
Tone guide: {{tone_guide}}

FACTS (computed by the application):
{{facts}}

Verified behavioural observations (ids o#; each is backed by messages):
<data>
{{observations}}
</data>

Conversation-level context:
{{notes}}

Write {{subject_name}}'s conversational personality profile. Synthesise — do not just restate observations. Find the deeper pattern that connects behaviours, the tensions between them, and what makes this person unmistakable in this chat.

Requirements:
- archetype_title: ORIGINAL and specific (e.g. "The Midnight Logistics Minister", "The Reluctant Group Therapist"). No existing fictional character names.
- narrative: 3–5 rich paragraphs, concrete, referencing actual behaviours. Make the group recognise them instantly.
- Every list item links to the observation ids that support it (observation_ids). Do not invent behaviours that are not in the observations or context.
- contradictions: dualities that are genuinely supported.
- blind_spots: possible communication blind spots, framed with care, never diagnostic.
- signature_sentence: one memorable line that captures them.
- This is about observable chat behaviour, not who they are in real life.
