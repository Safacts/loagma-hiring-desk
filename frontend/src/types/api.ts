export type SortOrder = "submitted_at_desc" | "submitted_at_asc";

export interface Job {
  id: string;
  slug: string;
  title: string;
  is_active: boolean;
}

export interface Stage {
  id: string;
  code: string;
  name: string;
  sort_order: number;
  is_initial: boolean;
  is_terminal: boolean;
  terminal_outcome: string | null;
  is_active: boolean;
}

export interface TransitionOption {
  id: string;
  target_stage_id: string;
  target_stage_name: string;
  transition_kind: string;
  reason_required: boolean;
  label: string;
}

export interface ApplicationListItem {
  id: string;
  submitted_name: string;
  submitted_email: string;
  submitted_phone: string;
  job: Job;
  current_stage: Stage;
  stage_version: number;
  submitted_at: string;
  profile: string;
  has_uploaded_resume: boolean;
  has_external_resume: boolean;
}

export interface PaginatedApplications {
  items: ApplicationListItem[];
  page: number;
  page_size: number;
  total: number;
  has_next: boolean;
  has_previous: boolean;
}

export interface Applicant {
  id: string;
  full_name: string;
  email: string;
  phone: string;
}

export interface ResumeInfo {
  kind: "uploaded_pdf" | "external_link" | "none" | string;
  available: boolean;
  download_url: string | null;
  external_url: string | null;
}

export interface ApplicationDetail {
  id: string;
  applicant: Applicant;
  submitted_name: string;
  submitted_email: string;
  submitted_phone: string;
  job: Job;
  current_stage: Stage;
  stage_version: number;
  submitted_at: string;
  updated_at: string;
  profile: string;
  current_city: string;
  experience_text: string;
  linkedin_url: string | null;
  resume: ResumeInfo;
  cover_letter: string;
  project_links: string[];
  role_answers: Record<string, string>;
  allowed_transitions: TransitionOption[];
}

export interface ApplicationCreated {
  id: string;
  job: Job;
  current_stage: Stage;
  stage_version: number;
  profile: string;
}

export interface StageChanged {
  application_id: string;
  current_stage: Stage;
  stage_version: number;
  history_id: string;
}

export interface HistoryEvent {
  id: string;
  from_stage_id: string | null;
  to_stage_id: string;
  from_stage_name_snapshot: string;
  to_stage_name_snapshot: string;
  transition_kind: string;
  reason: string;
  actor_key: string;
  actor_display_name: string;
  changed_at: string;
}

export interface Note {
  id: string;
  body: string;
  actor_key: string;
  actor_display_name: string;
  created_at: string;
}

export interface ActivityEvent {
  id: string;
  activity_type: "stage_change" | "note" | string;
  occurred_at: string;
  actor_key: string;
  actor_display_name: string;
  title: string;
  body: string;
  from_stage_name: string | null;
  to_stage_name: string | null;
  transition_kind: string | null;
  reason: string | null;
}

export interface ApiErrorPayload {
  error?: { code?: string; message?: string };
  detail?: unknown;
}
