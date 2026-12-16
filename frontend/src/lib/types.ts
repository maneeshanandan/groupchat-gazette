// Mirrors backend/app/schemas (AI outputs) and API payloads. Keep in sync with docs/API_SPECIFICATION.md.

export type Participant = { id: string; ref: string; name: string; message_count: number };

export type ParseReport = {
  total_lines: number;
  header_lines: number;
  system_messages: number;
  date_order: "DMY" | "MDY" | "YMD";
  date_order_confident: boolean;
  platform: string;
  encoding: string;
  warnings: string[];
};

export type ChatSummary = {
  id: string;
  title: string;
  chat_type: "group" | "direct";
  message_count: number;
  participant_count: number;
  participants: Participant[];
  first_message_at: string | null;
  last_message_at: string | null;
  parse_report: ParseReport;
  created_at: string;
  expires_at: string;
  is_sample: boolean;
  artifacts?: { kind: string; subject: string; created_at: string }[];
};

export type Count = { key: string; count: number };
export type PhraseStat = { phrase: string; count: number; first_message_id: string; first_seen: string; speakers: number };

export type ParticipantStats = {
  participant_id: string;
  name: string;
  messages: number;
  share: number;
  text_messages: number;
  words: number;
  avg_words_per_message: number;
  longest_message_words: number;
  media: number;
  deleted: number;
  edited: number;
  links: number;
  questions: number;
  emoji_total: number;
  top_emojis: Count[];
  top_words: Count[];
  top_phrases: PhraseStat[];
  hourly: number[];
  busiest_hour: number;
  night_messages: number;
  conversation_starts: number;
  median_reply_minutes: number | null;
  bursts: number;
  first_message_at: string;
  last_message_at: string;
  active_days: number;
};

export type ChatStats = {
  total_messages: number;
  text_messages: number;
  media_messages: number;
  deleted_messages: number;
  system_messages: number;
  total_words: number;
  total_emojis: number;
  first_message_at: string;
  last_message_at: string;
  span_days: number;
  active_days: number;
  avg_messages_per_active_day: number;
  longest_streak_days: number;
  longest_streak_start: string | null;
  busiest_day: { day: string; count: number } | null;
  busiest_hour: number;
  hourly: number[];
  weekday: number[];
  weekday_hour: number[][];
  monthly: { month: string; count: number; by_participant: Record<string, number> }[];
  daily: { day: string; count: number }[];
  eras: { start_month: string; end_month: string; level: string; messages: number; top_participant_ids: string[] }[];
  sessions_count: number;
  top_emojis: Count[];
  top_words: Count[];
  top_phrases: PhraseStat[];
  interactions: { from_id: string; to_id: string; replies: number }[];
  participants: ParticipantStats[];
};

export type Message = {
  id: string;
  timestamp: string;
  sender_id: string | null;
  sender_name: string | null;
  text: string;
  type: string;
  media_kind: string | null;
  edited: boolean;
  is_system: boolean;
};

export type JobStatus = "queued" | "running" | "succeeded" | "failed";
export type Job = {
  id: string;
  chat_id: string;
  kind: string;
  subject: string;
  status: JobStatus;
  progress_done: number;
  progress_total: number;
  progress_label: string;
  error_code: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
};

export type QAIssue = { item: string; verdict: string; reason: string; source: "python" | "ai"; action: string };
export type QAReport = {
  invalid_message_ids_removed: number;
  invalid_refs_removed: number;
  items_checked: number;
  items_removed: number;
  items_flagged: number;
  ai_reviewed: boolean;
  ai_review_error: string | null;
  issues: QAIssue[];
};

export type Artifact<T> = {
  id: string;
  kind: string;
  subject: string;
  created_at: string;
  prompt_version: string;
  model_id: string;
  data: T;
  qa?: QAReport;
  config?: AnalysisConfig;
  [key: string]: unknown;
};

export type AnalysisConfig = {
  tone: "analytical" | "comedic" | "balanced" | "unfiltered";
  depth: "quick" | "deep" | "extreme";
  roast: "light" | "medium" | "high";
  character_matching: "accurate" | "balanced" | "comedic";
};

export const DEFAULT_CONFIG: AnalysisConfig = { tone: "unfiltered", depth: "deep", roast: "high", character_matching: "balanced" };

export type UniverseKind = "anime" | "superhero" | "sitcom" | "fantasy" | "horror" | "school_drama" | "custom";
export type StoryTone = "comedy" | "drama" | "dark_comedy" | "epic" | "balanced";
export type UniverseOptions = { universe: UniverseKind; tone: StoryTone; custom_description?: string | null };
export type MatchCategory = "all" | "anime" | "superhero" | "sitcom" | "fantasy" | "horror" | "school_drama";

export type AnalysisRequest = {
  kind: string;
  participant_id?: string;
  other_participant_id?: string;
  config?: AnalysisConfig;
  universe?: UniverseOptions;
  category?: MatchCategory;
  force?: boolean;
};

// ---- AI output shapes -------------------------------------------------------
export type Linked = { title: string; description: string; observation_ids: string[] };
export type Observation = {
  id: string;
  category: string;
  title: string;
  observation: string;
  explanation: string;
  context: string;
  frequency: "one-off" | "occasional" | "recurring" | "constant";
  message_ids: string[];
  evidence_strength: "weak" | "moderate" | "strong";
  confidence: number;
  alternative_interpretation: string | null;
};
export type Phrase = { phrase: string; meaning: string; message_ids: string[] };
export type Behaviour = { observations: Observation[]; recurring_phrases: Phrase[] };
export type Profile = {
  archetype_title: string;
  archetype_summary: string;
  narrative: string[];
  signature_traits: Linked[];
  communication_fingerprint: Linked[];
  humour_profile: { style: string; mechanics: string; observation_ids: string[] };
  conversation_habits: Linked[];
  distinctive_behaviours: Linked[];
  contradictions: Linked[];
  topic_behaviour: { topic: string; behaviour: string; observation_ids: string[] }[];
  group_role: Linked;
  strengths: Linked[];
  blind_spots: Linked[];
  changes_over_time: string | null;
  signature_sentence: string;
};
export type Roast = { category: string; roast: string; based_on: string; observation_ids: string[]; message_ids: string[] };
export type MatchPick = {
  character_id: string;
  resemblance: number;
  similarities: string[];
  differences: string[];
  explanation: string;
  observation_ids: string[];
  character: { id: string; name: string; franchise: string; category: string };
};
export type Matches = Record<"best" | "second" | "funniest" | "villain" | "contrast", MatchPick>;

export type EvidenceItem = { title: string; description: string; participants: string[]; message_ids: string[] };
export type GroupProfile = {
  archetype_title: string;
  archetype_summary: string;
  personality: string[];
  collective_humour: EvidenceItem;
  discussion_patterns: EvidenceItem[];
  traditions: EvidenceItem[];
  inside_jokes: EvidenceItem[];
  dynamics: EvidenceItem[];
  distinctive_behaviours: EvidenceItem[];
  evolution: string;
  fictional_identity: EvidenceItem;
  roles: { participant: string; role: string; description: string; message_ids: string[] }[];
  awards: { title: string; participant: string; reason: string; message_ids: string[] }[];
  pairs: { participants: string[]; label: string; description: string; message_ids: string[] }[];
};
export type PairReport = {
  label: string;
  summary: string;
  dynamics: EvidenceItem[];
  contrasts: EvidenceItem[];
  shared_jokes: EvidenceItem[];
  compatibility_take: string;
};

export type CastMember = {
  participant: string;
  character_name: string;
  role: string;
  role_label: string;
  archetype: string;
  superpower: string;
  weakness: string;
  character_arc: string;
  signature_move: string;
  catchphrase: string;
  explanation: string;
  evidence: { observation: string; message_ids: string[] }[];
  visual: { appearance: string; outfit: string; colour_palette: string[]; signature_prop: string; pose: string; expression: string };
};
export type Duo = { participants: string[]; label: string; reason: string; message_ids: string[] };
export type Universe = {
  cast: {
    series_title: string;
    tagline: string;
    genre: string;
    setting: string;
    group_identity: string;
    world_terms: string[];
    art_style: string;
    cast: CastMember[];
    compatibility: {
      best_duo: Duo;
      funniest_duo: Duo;
      rival_duo: Duo;
      best_team: Duo;
      unlikely_alliance: Duo;
      chaos_combination: Duo;
      antagonist_candidates: { participant: string; reason: string }[];
    };
    poster_concept: string;
  };
  story: {
    plot_summary: string;
    main_conflict: string;
    season_arc: string;
    episodes: {
      number: number;
      title: string;
      description: string;
      featured: string[];
      inspired_by: string;
      message_ids: string[];
      cover_concept: string;
    }[];
    finale_title: string;
    finale: string;
    post_credit_scene: string;
  };
};

export type Highlight = { title: string; description: string; message_ids: string[] };
export type GroupWrapped = {
  headline: string;
  year_in_one_sentence: string;
  era_names: { era_index: number; name: string; description: string }[];
  topic_highlights: Highlight[];
  memorable_moments: Highlight[];
  stat_captions: { stat_key: string; caption: string }[];
  group_identity_line: string;
  individual_highlights: EvidenceItem[];
};
export type IndividualWrapped = {
  headline: string;
  one_sentence: string;
  highlights: Highlight[];
  stat_captions: { stat_key: string; caption: string }[];
  signature_phrase_comment: string;
  era_comment: string;
};
export type Lore = {
  museum: {
    name: string;
    origin_story: string;
    why_it_endures: string;
    status: string;
    message_ids: string[];
    first_message_id: string | null;
    first_seen: string | null;
  }[];
  recurring_phrases: Phrase[];
  nicknames: { nickname: string; refers_to: string | null; refers_to_other: string | null; message_ids: string[] }[];
  events: { date: string; title: string; description: string; message_ids: string[] }[];
  traditions: EvidenceItem[];
  recurring_incidents: EvidenceItem[];
  constitution_preamble: string;
  constitution: { number: number; title: string; text: string }[];
  unwritten_rules: { rule: string; explanation: string; message_ids: string[] }[];
};
export type AskEntry = {
  id: string;
  question: string;
  answer: { answer: string; message_ids: string[]; confidence: "low" | "medium" | "high"; insufficient_evidence: boolean };
  retrieved_count: number;
  created_at: string;
};
export type ImageInfo = { id: string; target: string; created_at: string; model_id: string };
export type Meta = {
  ai_configured: boolean;
  max_upload_mb: number;
  retention_hours: number;
  models: { analysis: string; fast: string; image: string };
  universes: { key: UniverseKind; label: string; description: string }[];
  story_tones: { key: StoryTone; label: string; description: string }[];
};
export type RoastSetData = { roasts: Roast[] };
