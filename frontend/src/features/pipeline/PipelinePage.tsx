import { useEffect } from "react";
import { useQueries, useQuery } from "@tanstack/react-query";
import { ArrowRight, CircleAlert, GitBranch, LoaderCircle, Users } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { getApplications, getJobs, getStages } from "../../lib/api";
import { formatShortDate } from "../../lib/format";
import { ApiError } from "../../lib/api";
import { LoadingRows, StatePanel } from "../../components/StatePanel";
import type { Stage } from "../../types/api";

export function PipelinePage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const jobsQuery = useQuery({ queryKey: ["jobs"], queryFn: ({ signal }) => getJobs(signal) });
  const requestedJobId = searchParams.get("job");
  const jobId = jobsQuery.data?.find((job) => job.id === requestedJobId)?.id ?? jobsQuery.data?.[0]?.id ?? "";
  const stagesQuery = useQuery({ queryKey: ["stages", jobId], queryFn: ({ signal }) => getStages(jobId, signal), enabled: Boolean(jobId) });
  const stageQueries = useQueries({ queries: (stagesQuery.data ?? []).map((stage) => ({
    queryKey: ["pipeline", jobId, stage.id],
    queryFn: ({ signal }: { signal: AbortSignal }) => getApplications({ jobId, stageId: stage.id, page: 1, pageSize: 20, sort: "submitted_at_desc" }, signal),
    enabled: Boolean(jobId),
  })) });

  useEffect(() => {
    if (!jobsQuery.data?.length || !jobId || searchParams.get("job") === jobId) return;
    setSearchParams({ job: jobId }, { replace: true });
  }, [jobId, jobsQuery.data, searchParams, setSearchParams]);

  const selectedJob = jobsQuery.data?.find((job) => job.id === jobId);

  if (jobsQuery.isPending || stagesQuery.isPending) return <section className="page-stack"><div className="page-heading-row"><div><div className="eyebrow">Hiring overview</div><h1>Hiring pipeline</h1></div></div><LoadingRows rows={6} /></section>;
  if (jobsQuery.isError || stagesQuery.isError || !selectedJob) return <section className="page-stack"><StatePanel tone="error" title="Pipeline unavailable" message={(jobsQuery.error instanceof ApiError ? jobsQuery.error.message : stagesQuery.error instanceof ApiError ? stagesQuery.error.message : "The pipeline could not be loaded.")} action={<button className="button button-secondary" type="button" onClick={() => { void jobsQuery.refetch(); void stagesQuery.refetch(); }}>Try again</button>} /></section>;

  const activeStages = stagesQuery.data.filter((stage) => !stage.is_terminal);
  const terminalStages = stagesQuery.data.filter((stage) => stage.is_terminal);
  const stageIndex = new Map(stagesQuery.data.map((stage, index) => [stage.id, index]));
  const renderStage = (stage: Stage, groupIndex: number) => {
    const query = stageQueries[stageIndex.get(stage.id) ?? 0];
    const data = query.data;
    return <article className="pipeline-column" key={stage.id}><header className="pipeline-column-header"><div><span className="pipeline-order">{String(groupIndex + 1).padStart(2, "0")}</span><h2>{stage.name}</h2></div><span className="stage-count">{query.isPending ? <LoaderCircle size={15} className="spin" /> : data?.total ?? 0}</span></header><div className="pipeline-column-body">{query.isError ? <div className="pipeline-error"><CircleAlert size={16} /> Couldn’t load this stage.</div> : data?.items.length === 0 ? <div className="pipeline-empty"><Users size={18} /><span>No applications</span></div> : <>{data?.items.map((application) => <Link className="pipeline-card" to={`/applications/${application.id}`} state={{ fromSearch: `job=${jobId}&stage=${stage.id}` }} key={application.id}><div className="pipeline-card-name">{application.submitted_name}</div><div className="pipeline-card-meta">{formatShortDate(application.submitted_at)} <span>·</span> {application.profile === "founding_engineer_form" ? "Careers portal" : "Standard application"}</div><ArrowRight className="pipeline-card-arrow" size={15} /></Link>)}{data?.has_next && <Link className="pipeline-more" to={`/applications?job=${jobId}&stage=${stage.id}`}>View all {data.total} <ArrowRight size={14} /></Link>}</>}</div></article>;
  };

  return <section className="page-stack"><div className="page-heading-row"><div><div className="eyebrow">Hiring overview</div><h1>Hiring pipeline</h1><p className="page-lede">Review candidates grouped by the configured stages for each role.</p></div><div className="heading-meta"><span className="meta-kicker">Pipeline</span><strong>{selectedJob.title}</strong></div></div><div className="pipeline-toolbar"><div className="pipeline-selector"><GitBranch size={17} /><label className="sr-only" htmlFor="pipeline-job">Select job pipeline</label><select id="pipeline-job" value={jobId} onChange={(event) => setSearchParams({ job: event.target.value }, { replace: true })}>{jobsQuery.data.map((job) => <option value={job.id} key={job.id}>{job.title}</option>)}</select></div></div><div className="pipeline-groups"><section className="pipeline-group"><div className="pipeline-group-heading"><div><span className="eyebrow">Active stages</span><h2>Candidate progression</h2></div><span className="pipeline-group-note">Configured for {selectedJob.title}</span></div><div className="pipeline-scroll"><div className="pipeline-board pipeline-board-active">{activeStages.map((stage, index) => renderStage(stage, index))}</div></div></section>{terminalStages.length > 0 && <section className="pipeline-group pipeline-group-terminal"><div className="pipeline-group-heading"><div><span className="eyebrow">Outcomes</span><h2>Terminal stages</h2></div><span className="pipeline-group-note">Completed or closed applications</span></div><div className="pipeline-board pipeline-board-terminal">{terminalStages.map((stage, index) => renderStage(stage, index))}</div></section>}</div></section>;
}
