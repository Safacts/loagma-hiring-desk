import { useEffect, useMemo, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ArrowUpRight, CalendarDays, Check, Clock3, ExternalLink, FileText, Link2, MessageSquare, Paperclip, Send, UserRound, X } from "lucide-react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { ApiError, changeApplicationStage, createApplicationNote, getActivity, getApplication } from "../../lib/api";
import { formatDate, humanizeKey, humanizeTransition, isIllustrativeUrl, isSafeExternalUrl } from "../../lib/format";
import { StageBadge } from "../../components/StageBadge";
import { LoadingRows, StatePanel } from "../../components/StatePanel";
import type { ActivityEvent, ApplicationDetail, TransitionOption } from "../../types/api";

function DetailField({ label, value, muted = false }: { label: string; value: string | null | undefined; muted?: boolean }) {
  return <div className="detail-field"><span className="field-label">{label}</span><span className={muted || !value ? "field-value field-muted" : "field-value"}>{value || "Not provided"}</span></div>;
}

function ActivityItem({ event }: { event: ActivityEvent }) {
  const isNote = event.activity_type === "note";
  return <li className="activity-item"><div className={`activity-icon ${isNote ? "activity-icon-note" : "activity-icon-stage"}`}>{isNote ? <MessageSquare size={16} /> : <Check size={16} />}</div><div className="activity-copy"><div className="activity-title-row"><strong>{event.title}</strong><time dateTime={event.occurred_at}>{formatDate(event.occurred_at)}</time></div>{!isNote && event.from_stage_name && <div className="activity-route">{event.from_stage_name} <span>→</span> {event.to_stage_name}</div>}{event.body && <p>{event.body}</p>}<span className="activity-actor">{event.actor_display_name}</span></div></li>;
}

function ResumeCard({ application }: { application: ApplicationDetail }) {
  const resume = application.resume;
  if (resume.kind === "uploaded_pdf" && resume.download_url) {
    return <div className="resume-card"><div className="resume-icon"><FileText size={22} /></div><div className="resume-copy"><strong>Uploaded resume</strong><span>Private PDF served by the local backend.</span></div><a className="button button-secondary resume-action" href={resume.download_url} target="_blank" rel="noreferrer"><Paperclip size={16} /> Download</a></div>;
  }
  if (resume.kind === "external_link" && isSafeExternalUrl(resume.external_url)) {
    return <div className="resume-card"><div className="resume-icon resume-icon-link"><Link2 size={22} /></div><div className="resume-copy"><strong>External resume link</strong><span>{isIllustrativeUrl(resume.external_url) ? "Illustrative seeded URL; it may not resolve." : "Opens the original HTTPS link; the backend does not fetch it."}</span></div><a className="button button-secondary resume-action" href={resume.external_url} target="_blank" rel="noopener noreferrer"><ExternalLink size={16} /> Open link</a></div>;
  }
  return <div className="resume-card resume-card-empty"><div className="resume-icon"><FileText size={22} /></div><div className="resume-copy"><strong>Resume unavailable</strong><span>The source could not be accessed.</span></div></div>;
}

function TransitionPanel({ application }: { application: ApplicationDetail }) {
  const queryClient = useQueryClient();
  const [selectedId, setSelectedId] = useState("");
  const [reason, setReason] = useState("");
  const [message, setMessage] = useState<string | null>(null);
  const transitions = application.allowed_transitions;
  const selectedTransition = transitions.find((transition) => transition.id === selectedId);
  const mutation = useMutation({
    mutationFn: (transition: TransitionOption) => changeApplicationStage(application.id, {
      target_stage_id: transition.target_stage_id,
      expected_stage_id: application.current_stage.id,
      expected_stage_version: application.stage_version,
      reason: reason.trim() || null,
    }),
    onSuccess: async () => {
      setReason("");
      setMessage("Hiring stage updated.");
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ["application", application.id] }),
        queryClient.invalidateQueries({ queryKey: ["activity", application.id] }),
        queryClient.invalidateQueries({ queryKey: ["applications"] }),
        queryClient.invalidateQueries({ queryKey: ["pipeline"] }),
      ]);
    },
    onError: (error) => {
      if (error instanceof ApiError && error.status === 409) {
        setMessage("This application changed since it was loaded. The latest state has been refreshed; choose the next action again.");
        void queryClient.invalidateQueries({ queryKey: ["application", application.id] });
        void queryClient.invalidateQueries({ queryKey: ["activity", application.id] });
      } else {
        setMessage(error instanceof Error ? error.message : "The stage could not be updated.");
      }
    },
  });

  useEffect(() => {
    setSelectedId((current) => transitions.some((transition) => transition.id === current) ? current : (transitions[0]?.id ?? ""));
  }, [application.id, transitions]);

  useEffect(() => {
    setMessage(null);
  }, [application.id]);

  const requiresReason = Boolean(selectedTransition?.reason_required);
  const isImportant = selectedTransition?.transition_kind === "reject" || selectedTransition?.transition_kind === "withdraw" || selectedTransition?.target_stage_name === "Hired";

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!selectedTransition || (requiresReason && !reason.trim())) return;
    if (isImportant && !window.confirm(`Confirm moving this application to ${selectedTransition.target_stage_name}?`)) return;
    mutation.mutate(selectedTransition);
  }

  return <section className="workflow-card"><div className="section-heading"><div><div className="eyebrow">Hiring decision</div><h2>Move application</h2></div></div>{transitions.length === 0 ? <div className="terminal-message"><Clock3 size={18} /><span>No configured next actions from {application.current_stage.name}.</span></div> : <form onSubmit={submit} className="transition-form"><label className="field-label" htmlFor="transition-select">Available action</label><select id="transition-select" value={selectedId} onChange={(event) => { setSelectedId(event.target.value); setMessage(null); }} disabled={mutation.isPending}>{transitions.map((transition) => <option key={transition.id} value={transition.id}>{humanizeTransition(transition.transition_kind)} · {transition.target_stage_name}</option>)}</select>{selectedTransition && <div className="transition-hint"><strong>{selectedTransition.label}</strong><span>{selectedTransition.reason_required ? "A reason is required for this action." : "No reason is required for this action."}</span></div>}{(requiresReason || selectedTransition?.transition_kind === "forward") && <div><label className="field-label" htmlFor="transition-reason">Decision note {requiresReason ? <span className="required-mark">Required</span> : <span className="optional-mark">Optional</span>}</label><textarea id="transition-reason" value={reason} onChange={(event) => setReason(event.target.value)} maxLength={2000} rows={3} placeholder={requiresReason ? "Explain the hiring decision" : "Add context for the activity timeline (optional)"} disabled={mutation.isPending} /></div>}<div className="transition-footer"><button className="button button-primary" type="submit" disabled={!selectedTransition || mutation.isPending || (requiresReason && !reason.trim())}>{mutation.isPending ? "Saving decision…" : "Confirm stage change"}<Send size={15} /></button>{message && <span className={`inline-feedback ${message.includes("changed since") || message.includes("could not") ? "inline-feedback-error" : ""}`} role={message.includes("changed since") || message.includes("could not") ? "alert" : "status"} aria-live={message.includes("changed since") || message.includes("could not") ? "assertive" : "polite"}><span>{message}</span><button className="feedback-dismiss" type="button" aria-label="Dismiss hiring action message" onClick={() => setMessage(null)}><X size={13} /></button></span>}</div></form>}</section>;
}

export function ApplicationDetailPage() {
  const { applicationId } = useParams<{ applicationId: string }>();
  const navigate = useNavigate();
  const location = useLocation();
  const [noteText, setNoteText] = useState("");
  const queryClient = useQueryClient();
  const applicationQuery = useQuery({ queryKey: ["application", applicationId], queryFn: ({ signal }) => getApplication(applicationId ?? "", signal), enabled: Boolean(applicationId) });
  const activityQuery = useQuery({ queryKey: ["activity", applicationId], queryFn: ({ signal }) => getActivity(applicationId ?? "", signal), enabled: Boolean(applicationId) });
  const noteMutation = useMutation({ mutationFn: (body: string) => createApplicationNote(applicationId ?? "", body), onSuccess: async () => { setNoteText(""); await queryClient.invalidateQueries({ queryKey: ["activity", applicationId] }); await queryClient.invalidateQueries({ queryKey: ["notes", applicationId] }); } });
  const application = applicationQuery.data;
  const returnSearch = (location.state as { fromSearch?: string } | null)?.fromSearch;
  const applicantChanged = application ? application.applicant.full_name !== application.submitted_name || application.applicant.email !== application.submitted_email || application.applicant.phone !== application.submitted_phone : false;
  const roleAnswers = useMemo(() => application ? Object.entries(application.role_answers) : [], [application]);

  if (applicationQuery.isPending) return <section className="page-stack"><button className="back-link" type="button" onClick={() => navigate(-1)}><ArrowLeft size={16} /> Back to applications</button><LoadingRows rows={6} /></section>;
  if (applicationQuery.isError || !application) return <section className="page-stack"><button className="back-link" type="button" onClick={() => navigate(-1)}><ArrowLeft size={16} /> Back to applications</button><StatePanel tone="error" title="Application unavailable" message={applicationQuery.error instanceof Error ? applicationQuery.error.message : "The application could not be loaded."} action={<button className="button button-secondary" type="button" onClick={() => applicationQuery.refetch()}>Try again</button>} /></section>;

  function goBack() { navigate(returnSearch ? `/applications?${returnSearch}` : "/applications"); }
  function submitNote(event: React.FormEvent<HTMLFormElement>) { event.preventDefault(); if (!noteText.trim() || noteMutation.isPending) return; noteMutation.mutate(noteText.trim()); }

  return <section className="page-stack detail-page"><button className="back-link" type="button" onClick={goBack}><ArrowLeft size={16} /> Back to applications</button><div className="detail-header"><div><div className="eyebrow">Application review</div><h1>{application.submitted_name}</h1><p className="page-lede">{application.job.title} · submitted {formatDate(application.submitted_at)}</p></div><div className="detail-stage"><span className="field-label">Current stage</span><StageBadge stage={application.current_stage} /></div></div>
    <div className="detail-grid"><div className="detail-main"><section className="surface-card"><div className="section-heading"><div><div className="eyebrow">Submitted details</div><h2>Candidate details</h2></div><span className="profile-pill profile-pill-large">{application.profile === "founding_engineer_form" ? "Careers portal" : "Standard application"}</span></div><div className="detail-fields-grid"><DetailField label="Submitted name" value={application.submitted_name} /><DetailField label="Submitted email" value={application.submitted_email} /><DetailField label="Submitted phone" value={application.submitted_phone} /><DetailField label="Current city" value={application.current_city} /><DetailField label="Experience" value={application.experience_text} />{application.linkedin_url && isSafeExternalUrl(application.linkedin_url) ? <div className="detail-field"><span className="field-label">LinkedIn</span><a className="detail-link" href={application.linkedin_url} target="_blank" rel="noopener noreferrer">Open LinkedIn <ArrowUpRight size={14} /></a></div> : <DetailField label="LinkedIn" value={application.linkedin_url} />}</div>{applicantChanged && <div className="identity-note"><UserRound size={16} /><span>Applicant identity has current contact information that differs from this submission snapshot. The original values above are preserved for this application.</span></div>}</section><ResumeCard application={application} /><TransitionPanel application={application} />
      <section className="surface-card"><div className="section-heading"><div><div className="eyebrow">Submitted context</div><h2>Candidate narrative</h2></div></div>{application.cover_letter ? <div className="long-form"><span className="field-label">Cover letter</span><p>{application.cover_letter}</p></div> : <p className="empty-inline">No cover letter was submitted.</p>}{roleAnswers.length > 0 && <div className="answer-list"><span className="field-label">Role-specific answers</span>{roleAnswers.map(([key, value]) => <div className="answer-block" key={key}><strong>{humanizeKey(key)}</strong><p>{value}</p></div>)}</div>}{application.project_links.length > 0 && <div className="project-links"><span className="field-label">Project links</span><ul>{application.project_links.filter(isSafeExternalUrl).map((link) => <li key={link}><a href={link} target="_blank" rel="noopener noreferrer"><Link2 size={14} />{link}<ArrowUpRight size={14} /></a></li>)}</ul></div>}</section>
      </div><aside className="detail-side"><section className="activity-card"><div className="section-heading"><div><div className="eyebrow">Chronology</div><h2>Activity</h2></div><CalendarDays size={18} className="heading-icon" /></div>{activityQuery.isPending ? <LoadingRows rows={3} /> : activityQuery.isError ? <StatePanel tone="error" title="Activity unavailable" message="Try refreshing the activity feed." action={<button className="text-button" type="button" onClick={() => activityQuery.refetch()}>Retry</button>} /> : activityQuery.data.length === 0 ? <p className="empty-inline">No activity recorded yet.</p> : <ol className="activity-list">{activityQuery.data.map((event) => <ActivityItem key={`${event.activity_type}-${event.id}`} event={event} />)}</ol>}</section><section className="notes-card"><div className="section-heading"><div><div className="eyebrow">Recruiter context</div><h2>Add internal note</h2></div></div><form onSubmit={submitNote}><label className="sr-only" htmlFor="note-body">Internal note</label><textarea id="note-body" value={noteText} onChange={(event) => { setNoteText(event.target.value); noteMutation.reset(); }} placeholder="Record context for the hiring team…" maxLength={4000} rows={5} disabled={noteMutation.isPending} /><div className="notes-footer"><span>{noteText.length}/4000</span><button className="button button-primary" type="submit" disabled={!noteText.trim() || noteMutation.isPending}>{noteMutation.isPending ? "Saving…" : "Add note"}<MessageSquare size={15} /></button></div>{noteMutation.isError && <p className="form-error" role="alert">{noteMutation.error instanceof Error ? noteMutation.error.message : "The note could not be saved."}</p>}{noteMutation.isSuccess && <p className="form-success" role="status">Note added to the activity timeline.</p>}</form></section></aside></div></section>;
}
