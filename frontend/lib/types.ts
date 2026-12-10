// Shared TypeScript types mirroring the backend API responses.

export interface Question {
  text: string;
  rubric?: string | null;
}

export interface Company {
  id: string;
  name: string;
  created_at: string;
}

export interface Interview {
  id: string;
  company_id: string;
  title: string;
  role: string;
  questions: Question[];
  time_limit_minutes: number;
  expires_at: string | null;
  created_at: string;
  attempt_count?: number;
  attempts?: Attempt[];
}

export interface TranscriptTurn {
  speaker: "interviewer" | "candidate";
  text: string;
  at: string;
}

export interface QuestionScore {
  question_index: number;
  score: number;
  notes: string;
}

export interface Scorecard {
  overall_score: number;
  recommendation: "strong_yes" | "yes" | "maybe" | "no";
  summary: string;
  strengths: string[];
  growth_areas: string[];
  per_question: QuestionScore[];
  scored_at?: string;
}

export type AttemptStatus =
  | "invited"
  | "in_progress"
  | "completed"
  | "abandoned"
  | "scored"
  | "score_failed";

export interface Attempt {
  id: string;
  interview_id: string;
  candidate_email?: string;
  status: AttemptStatus;
  questions_snapshot?: Question[];
  transcript?: TranscriptTurn[];
  result?: Scorecard | null;
  interview_title?: string;
  role?: string;
  company_name?: string;
  created_at: string;
}

export interface PublicInfo {
  company_name: string;
  interview_title: string;
  role: string;
  time_limit_minutes: number;
  question_count: number;
  expires_at: string | null;
  status: AttemptStatus;
}

export interface StartResponse {
  token: string;
  url: string;
  room_name: string;
}
