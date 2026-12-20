// Schemas of contracts/api.md.

export type LoginProvider = 'KEYCLOAK' | 'GOOGLE';

export interface PublicConfig {
  max_attachments: number;
  max_image_pdf_bytes: number;
  max_video_bytes: number;
  accepted_types: string[];
  privacy_contact: string;
  email_retention_days: number;
  access_refusal_retention_days: number;
  ai_provider_notice: string;
  login_provider: LoginProvider;
}

export interface Me {
  id: string;
  name: string;
  email: string;
  is_lab: boolean;
  is_management: boolean;
  is_active: boolean;
}

export type IdeaStatus =
  | 'DRAFT'
  | 'IN_REVIEW'
  | 'REVIEW_CLOSED'
  | 'SENT_TO_MANAGEMENT'
  | 'PRIORITIZED'
  | 'IN_EXECUTION'
  | 'IMPLEMENTED'
  | 'ARCHIVED';

export interface Author {
  id: string;
  name: string;
}

export interface IdeaSummary {
  id: string;
  title: string;
  status: IdeaStatus;
  published_at: string | null;
  average: number | null;
  vote_count: number;
  /** Null while this person may not know who the author is. */
  author: Author | null;
  is_hidden: boolean;
}

export interface Attachment {
  id: string;
  name: string;
  kind: 'PDF' | 'IMAGE' | 'VIDEO';
  mime_type: string;
  size_bytes: number;
  metadata_stripped: boolean;
  download_url: string;
}

export interface IdeaDetail extends IdeaSummary {
  description: string;
  attachments: Attachment[];
  voting_open: boolean;
  discussion_open: boolean;
  editable: boolean;
  /** Null for everyone but the author. */
  content_version: number | null;
  /** The person's own stars, and nobody else's (FR-035). */
  my_vote: number | null;
  can_vote: boolean;
  /** About whoever asks: "AUTHOR" only reaches the author. */
  vote_block_reason: VoteBlockReason | null;
  /** Only for the Laboratório; empty for everyone else and while the idea is hidden. */
  allowed_transitions: IdeaStatus[];
  can_revert: boolean;
  /** Management may mark it as prioritized now (FR-086). */
  can_prioritize: boolean;
}

export type ActorRole = 'AUTHOR' | 'LAB' | 'MANAGEMENT';

/** One line of the status history, which only the Laboratório sees. */
export interface StatusChange {
  from_status: IdeaStatus;
  to_status: IdeaStatus;
  actor: Author;
  actor_role: ActorRole;
  actor_is_author: boolean;
  is_revert: boolean;
  justification: string | null;
  created_at: string;
}

/** `UserOut`: a person as the roles screen sees them. */
export type Person = Me;

export type RoleName = 'lab' | 'management';

export type VoteBlockReason = 'VOTING_CLOSED' | 'AUTHOR' | 'LAB' | 'EMERGENCY_ADMIN' | 'FORMER_LAB';

export interface VoteResult {
  average: number | null;
  vote_count: number;
  my_vote: number;
}

/** Never has the stars (FR-035). */
export interface Voter {
  id: string;
  name: string;
}

/** A hidden comment has no author and no text, except for the Laboratório. Nothing marks the author of the idea (FR-042). */
export interface IdeaComment {
  id: string;
  parent_id: string | null;
  hidden: boolean;
  author: Author | null;
  text: string | null;
  created_at: string;
  replies: IdeaComment[];
}

export interface EvaluationCancelled {
  evaluation_cancelled: boolean;
}

export type AttachmentCreated = Attachment &
  EvaluationCancelled & { warnings: ('SIGNATURE_REMOVED' | 'VIDEO_METADATA_KEPT')[] };

export interface AiEvaluation {
  status: 'PENDING' | 'RUNNING' | 'DONE' | 'FAILED';
  cost_score: number | null;
  feasibility_score: number | null;
  execution_score: number | null;
  suggestions: string | null;
  skipped_attachments: string[];
  outdated: boolean;
  requested_at: string;
  completed_at: string | null;
  disclaimer: string;
}

export interface Paged<T> {
  items: T[];
  count: number;
}

/** Only the scores: Management never gets the suggestions (FR-025). */
export interface AiScores {
  cost_score: number;
  feasibility_score: number;
  execution_score: number;
}

/** A line of the dashboard ranking (FR-081, FR-084). */
export interface RankingItem extends IdeaSummary {
  /** Null without a finished AI evaluation. */
  ai: AiScores | null;
  ai_disclaimer: string;
}

/** Published, not hidden ideas in each status (FR-082). */
export type StatusCounts = Partial<Record<IdeaStatus, number>>;

/** What happened in a period (FR-083). */
export interface Participation {
  ideas_published: number;
  votes: number;
  comments: number;
  distinct_participants: number;
}
