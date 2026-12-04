import type {
  ActivityEvent,
  ApiErrorPayload,
  ApplicationCreated,
  ApplicationDetail,
  Job,
  Note,
  PaginatedApplications,
  Stage,
  StageChanged,
  SortOrder,
} from "../types/api";

const API_ROOT = "/api";

export class ApiError extends Error {
  readonly status: number;
  readonly code: string | null;
  readonly details: unknown;

  constructor(status: number, message: string, code: string | null = null, details?: unknown) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.code = code;
    this.details = details;
  }
}

function readErrorMessage(payload: ApiErrorPayload, fallback: string): string {
  if (payload.error?.message) return payload.error.message;
  if (typeof payload.detail === "string") return payload.detail;
  if (Array.isArray(payload.detail)) return "The request contains invalid fields.";
  return fallback;
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const response = await fetch(`${API_ROOT}${path}`, {
    ...init,
    headers: {
      Accept: "application/json",
      ...(init.body ? { "Content-Type": "application/json" } : {}),
      ...init.headers,
    },
  });
  const contentType = response.headers.get("content-type") ?? "";
  const payload = contentType.includes("application/json") ? await response.json() : null;
  if (!response.ok) {
    const typedPayload = (payload ?? {}) as ApiErrorPayload;
    throw new ApiError(
      response.status,
      readErrorMessage(typedPayload, `Request failed with HTTP ${response.status}.`),
      typedPayload.error?.code ?? null,
      typedPayload.detail,
    );
  }
  return payload as T;
}

function queryString(values: Record<string, string | number | undefined>): string {
  const params = new URLSearchParams();
  Object.entries(values).forEach(([key, value]) => {
    if (value !== undefined && value !== "") params.set(key, String(value));
  });
  const result = params.toString();
  return result ? `?${result}` : "";
}

export function getJobs(signal?: AbortSignal): Promise<Job[]> {
  return request<Job[]>("/jobs", { signal });
}

export function getStages(jobId: string, signal?: AbortSignal): Promise<Stage[]> {
  return request<Stage[]>(`/jobs/${jobId}/stages`, { signal });
}

export interface ApplicationListFilters {
  search?: string;
  jobId?: string;
  stageId?: string;
  sort?: SortOrder;
  page?: number;
  pageSize?: number;
}

export function getApplications(
  filters: ApplicationListFilters,
  signal?: AbortSignal,
): Promise<PaginatedApplications> {
  return request<PaginatedApplications>(
    `/applications${queryString({
      search: filters.search,
      job_id: filters.jobId,
      stage_id: filters.stageId,
      sort: filters.sort ?? "submitted_at_desc",
      page: filters.page ?? 1,
      page_size: filters.pageSize ?? 20,
    })}`,
    { signal },
  );
}

export function getApplication(id: string, signal?: AbortSignal): Promise<ApplicationDetail> {
  return request<ApplicationDetail>(`/applications/${id}`, { signal });
}

export function getActivity(id: string, signal?: AbortSignal): Promise<ActivityEvent[]> {
  return request<ActivityEvent[]>(`/applications/${id}/activity`, { signal });
}

export function getNotes(id: string, signal?: AbortSignal): Promise<Note[]> {
  return request<Note[]>(`/applications/${id}/notes`, { signal });
}

export function changeApplicationStage(
  id: string,
  body: {
    target_stage_id: string;
    expected_stage_id: string;
    expected_stage_version: number;
    reason: string | null;
  },
): Promise<StageChanged> {
  return request<StageChanged>(`/applications/${id}/stage`, {
    method: "PATCH",
    body: JSON.stringify(body),
  });
}

export function createApplicationNote(id: string, body: string): Promise<Note> {
  return request<Note>(`/applications/${id}/notes`, {
    method: "POST",
    body: JSON.stringify({ body }),
  });
}

export function applicationResumeUrl(id: string): string {
  return `${API_ROOT}/applications/${id}/resume`;
}
