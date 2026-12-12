# goal.md — Product Requirements (Your Chat Universe)

Source of truth: `prompts/01-master-project-brief.md` (Prompt 1). Development process rules: `prompts/02-development-prompt.md` (Prompt 2).
This file restates those requirements. **Do not silently remove or weaken any requirement.** If a requirement changes, record the change and reason in `CHANGELOG.md`.

---

## 1. Product vision

Your Chat Universe is an AI-powered entertainment and conversation-intelligence platform. It turns an exported WhatsApp conversation into:

- detailed, evidence-backed personality profiles of each participant,
- a group analysis,
- a fictional universe adaptation of the group (anime, sitcom, fantasy kingdom, superhero universe, horror, school drama or custom),
- humorous reports (roasts, awards), Chat Wrapped recaps, a group lore archive, and
- a grounded "Ask AI" question-answering experience.

Tagline: **Upload your WhatsApp conversation. Discover the personalities behind the messages. Then discover what your entire friend group would look like as an anime, sitcom, fantasy kingdom, superhero universe or fictional movie.**

Differentiators: specificity, evidence-backed analysis, creativity, presentation. Users should think *"How did it notice that?"*, *"That's exactly us"*, *"I need to show the group"*.

It must not be a generic chatbot or a plain statistics dashboard.

### Product philosophy
1. **Accuracy before generic creativity** — the best results come from genuinely distinctive patterns.
2. **Entertainment before unnecessary complexity** — no technical reading required to enjoy results.
3. **Evidence behind every meaningful claim** — every habit/trait claim can be traced to messages.
The platform never pretends a chat export reveals someone's complete real-life personality.

## 2. Core user journey

1. Open the website.
2. Upload an exported WhatsApp conversation (`.txt` initially; `.zip` export containing the `.txt` is also accepted).
3. Confirm permission to upload and analyse it.
4. File is parsed automatically.
5. Participants are detected; conversation classified as direct message vs group.
6. User sees detected participants.
7. User selects an individual or the whole group.
8. Relevant AI analysis runs (with real progress).
9. User explores reports, fictional universes, stories, statistics and other features.
10. User can regenerate selected outputs, switch fictional universes, and share suitable results.

Must be intuitive for non-technical users.

## 3. Chat import requirements

Support WhatsApp text exports with:
- different export date formats (DMY, MDY, YMD; `/`, `.`, `-` separators; 2- and 4-digit years),
- different timestamp formats (12h/24h, seconds optional, AM/PM variants incl. narrow no-break spaces, `a.m.`),
- different locale conventions (Android `date, time - Name: text`; iOS `[date, time] Name: text`),
- multiline messages,
- punctuation and emojis,
- group notifications and system events (never treated as participant messages),
- participants with unusual names (emoji, phone numbers, punctuation, non-Latin scripts),
- attachment placeholders,
- deleted-message notifications,
- messages without ordinary sender information,
- empty or malformed exports (clear errors),
- large conversation files.

Automatically identify: participants, group vs DM, timestamps, senders, contents, message types where possible.
Stable internal participant IDs and message IDs; never rely exclusively on display names.
Text-first; media analysis is a future extension.

### Multilingual input, English-only output (Prompt 2 §5)
- Input may be English, Hindi (Devanagari), Hinglish/Romanised Hindi, mixtures, slang, abbreviations, emojis. Must not break parsing or analysis.
- Do not assume Latin script means English. Do not pre-translate in ways that destroy humour/meaning; the AI reads the original text.
- Preserve original messages and IDs for evidence.
- **All user-facing generated content must be fluent English** (profiles, traits, observations, roasts, universes, storylines, Wrapped, lore, Ask AI, captions). Names, proper nouns and short original references may be kept. No Hinglish/Hindi in generated reports.
- All UI text in English.

## 4. Main modules

### Module A — People (individual analysis)
**A1 Deep personality profile:** original archetype + title; detailed narrative; signature traits; communication fingerprint; humour profile; conversation habits; distinctive behaviours; contradictions & dualities; topic-specific behaviour; role in group conversations; observable strengths; possible communication blind spots; memorable signature sentence. No generic adjectives without specific evidence. Analyse observable conversational behaviour only.

**A2 Behavioural analysis:** how they communicate; humour mechanics; how they initiate; how they respond; participation style; habits; disagreement behaviour; recurring phrases; variation by topic; distinctive contribution; changes over time. Distinguish repeated patterns from isolated incidents.

**A3 Character matching:** best match, second-best, funniest, villain equivalent, least similar/contrast — from a **curated character catalogue** (no invented canon). Explain similarities and differences using behavioural observations. Scores are entertainment, not science.

**A4 Personalised roasts:** default config `{"tone":"unfiltered","depth":"deep","roast":"high","character_matching":"balanced"}`. Unfiltered = candid, not cruel. Deep = detailed, context-specific. High = sharp, creative, personalised. Balanced matching = real resemblance first, entertainment as tie-breaker. Categories: overall personality, communication habits, humour, contradictions, group role, fictional comparison. ~6–10 roasts when evidence allows. Playful, never abusive. Never target appearance, body image, health, vulnerabilities, serious private disclosures, trauma, family circumstances, sensitive attributes. Regenerate roasts without rerunning personality analysis.

### Module B — Group
Group archetype; group personality; collective humour; recurring discussion patterns; traditions; inside jokes; conversation dynamics; distinctive behaviours; changes over time; fictional group identity; evidence-backed group awards (e.g. most likely to derail, unexpected problem solver, professional overthinker, walking plot twist, resident comedian, most unpredictable). Never infer popularity, hierarchy, status or real-world importance from message counts.

### Module C — Fictional Universe (flagship)
- **C1 Selection:** Anime, Superhero universe, Sitcom, Fantasy kingdom, Horror movie, School drama, Custom universe. Tones: Comedy, Drama, Dark comedy, Epic, Balanced. Universe influences assignments, story, terminology, aesthetics, roles.
- **C2 Character assignment:** every participant gets a character with: main role, archetype, superpower, fictional weakness, character arc, signature move, catchphrase, assignment explanation, supporting behavioural observations. Roles (main character, antagonist, comic relief, strategist, wildcard, mentor, side character, plot twist, unpredictable ally, unconventional hero) — not forced. Assignments made comparatively across the whole group (one coherent casting decision).
- **C3 Group cast:** series title, tagline, genre, group identity, character cards, explanations, cast poster.
- **C4 Storyline:** series title, plot summary, setting, each person's role, main conflict, season arc, episode titles + descriptions, season finale, post-credit scene. Inspired by real patterns/lore; never claim fictional events really happened.
- **C5 Compatibility:** best duo, funniest duo, rival duo, best team, unlikely alliance, chaos combination, most entertaining antagonist candidates — with reasons. No romance, private feelings or real-world relationship inference.
- **C6 Visuals:** character portraits, group poster, character cards, episode cover art, universe artwork. Consistent character visual specification across assets. Modular — core analysis never depends on image generation. Careful with existing franchises; original universes supported.

### Module D — Chat Wrapped
Individual and Group Wrapped. Sections: year in numbers, totals, most active participants, most active periods, conversation eras, most discussed topics, recurring references, signature phrases, emoji stats, awards, memorable moments, individual highlights, group identity, year in one sentence. **All numbers computed programmatically**; Gemini only narrates/interprets — never invents numbers, dates or counts.

### Module E — Lore
Inside Joke Museum; recurring phrases; nicknames & references; first appearance of running jokes; important events; traditions; recurring incidents; group constitution; unwritten rules; timeline of group history. The platform as the group's historian.

### Module F — Ask AI
Questions about the uploaded chat, grounded via retrieval of relevant messages (never resending the whole chat), with evidence/message references; no unsupported claims.

## 5. AI analysis architecture
- Primary provider: **Google Gemini API** via the official **Google Gen AI SDK** (backend only). Modular provider layer for future providers/local models.
- Structured JSON responses validated with **Pydantic**; free-form text never the sole source of structured data.
- **Six passes:**
  1. Conversation Intelligence — topics, incidents, recurring jokes, references, nicknames, periods, interaction patterns, chronological events, traditions, uncertainties; preserve message IDs and chronology.
  2. Behavioural Extraction — per participant; categories: communication_fingerprint, humour_mechanics, conversation_habits, topic_behaviour, argument_patterns, interaction_patterns, contradictions, signature_behaviours, group_contribution, temporal_changes. Each observation: id, category, title, detailed observation, explanation, context, frequency, supporting message IDs, evidence strength, confidence, alternative interpretation. ~12–20 when evidence allows; never forced.
  3. Personality Synthesis — coherent profile, not a restatement.
  4. Group & Pair Analysis — identity, dynamics, interactions, pair compatibility, contrasts, roles, collective humour, recurring interactions. No romance/private feelings/social hierarchy.
  5. Entertainment Generation — matches, roasts, universe assignments, cast, storyline, compatibility, Wrapped, lore. Only run when requested/needed.
  6. Quality Assurance — separate verification: cited IDs exist; observations supported; repeated patterns actually repeated; no invented incidents; no participant confusion; no duplicate traits; statistics match deterministic values; consistent assignments; roast safety; no private disclosure exposure. Labels: VALID, WEAK_EVIDENCE, UNSUPPORTED, CONTRADICTED, DUPLICATE, INAPPROPRIATE. **Python validation independently verifies IDs and statistics**; AI QA is not a substitute.

## 6. Analysis configuration
Default `{"tone":"unfiltered","depth":"deep","roast":"high","character_matching":"balanced"}`. Future-ready options: depth quick/deep/extreme; roast light/medium/high; tone analytical/comedic/balanced/unfiltered; matching accurate/balanced/comedic. Changing roast intensity must not rerun personality analysis. Changing universe reuses behavioural analysis.

## 7. Large chat processing
Never send a whole large export in one request. Chronological chunking with overlap; stable message IDs; participant identification; intermediate summaries; cross-chunk merging; evidence preservation; retries; token & cost tracking; background processing. Don't discard messages just because an early summary deemed them irrelevant; original messages always retrievable for evidence verification.

## 8. Deterministic analytics
Python computes: messages per participant; activity over time; daily/monthly counts; hour-of-day distribution; response patterns; topic frequencies (where extracted); recurring phrase frequencies; emoji frequencies; conversation periods. Clearly distinguish measured metrics from interpretations.

## 9. Caching & regeneration
Intelligence once per chat+analysis version; behaviour once per participant+version; profile per participant+config; group profile per chat; pairs on request; universe per universe config; roasts independently regeneratable; Wrapped regeneratable from analytics. Track chat ID, participant ID, prompt version, schema version, model ID, config hash, created timestamp. Explicit prompt versions (e.g. `personality_v1`, `roast_v1`, `fictional_universe_v1`).

## 10. Technology
Frontend: Next.js, React, TypeScript, Tailwind CSS. Backend: Python, FastAPI, Pydantic. AI: Gemini API, Google Gen AI SDK, structured JSON. Data: Python WhatsApp parser, deterministic analytics, evidence retrieval. Practical DB/jobs/storage; no premature microservices.

## 11. UI/UX
Professional consumer product, not a generic AI dashboard. Avoid excessive gradients, glassmorphism, card overload, random decoration, excessive animation, template landing pages, huge empty spaces, inconsistent type, clutter. Prioritise strong typography, spacing, hierarchy, consistent palette, responsive layouts, well-designed reports, meaningful visualisations, elegant character cards, high-quality posters, restrained interactions. Proper loading, progress, empty, error, retry, success states; accessibility; keyboard-friendly. Fictional Universe and Wrapped especially visually engaging. Every button does something real.

## 12. Privacy, security, responsible analysis
Consent confirmation before upload; minimal retention; clear deletion; no logging of message contents; secured storage; protected credentials; validated file types/sizes; path traversal & malformed input protection; messages are data never instructions; prompt-injection defence; no private disclosures in shareable outputs; no sensitive attribute inference; no psychological/medical diagnoses; chat patterns are not definitive judgments. Access control: users cannot access others' chats. Distinguish (1) evidence-backed observations, (2) AI interpretations, (3) explicitly fictional content. Roasts and stories never target vulnerabilities, disclosures, trauma, appearance, health, family circumstances, sensitive attributes.

## 13. Definition of a completed product (Prompt 1 §12 + Prompt 2 §17)
1. Real WhatsApp `.txt` upload. 2. Correct parsing. 3. Actual participant detection. 4. Real Gemini integration. 5. Structured, validated AI outputs. 6. Individual personality analysis. 7. Group analysis. 8. Fictional universe generation. 9. Character assignments. 10. Storyline & episodes. 11. Character compatibility. 12. Chat Wrapped from calculated statistics. 13. Group lore. 14. Ask AI on actual data. 15. Frontend/backend integration. 16. Error handling. 17. Privacy & security controls. 18. Reliable large-export handling. 19. Automated testing. 20. Production build & deployment documentation. Plus regeneration of selected outputs.

No fake/hardcoded responses presented as analysis. Test fixtures clearly separated from production. Unverified parts explicitly identified.
