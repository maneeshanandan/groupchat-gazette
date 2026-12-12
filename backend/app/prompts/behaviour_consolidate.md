---
id: behaviour_consolidate
version: behaviour_consolidate_v1
tier: analysis
---
PASS 2b — CONSOLIDATE BEHAVIOURAL OBSERVATIONS for {{subject_name}} ({{subject_ref}})

FACTS about {{subject_name}}:
{{facts}}

Below are observations extracted from different time windows of the conversation. Consolidate them into the final set:
- Merge observations that describe the same behaviour; union their message ids (keep up to 10, most representative).
- A behaviour seen in several windows is recurring — raise frequency/evidence strength accordingly. One seen once stays one-off.
- If windows show a change over time, create a temporal_changes observation.
- Remove generic, duplicated or weakly supported observations; keep contradictions (they are valuable).
- Renumber ids o1, o2, … Aim for {{target_count}} observations if the evidence supports it.
- Merge recurring phrases similarly.
- Only use message ids present in the input.

<data>
{{observations}}
</data>
