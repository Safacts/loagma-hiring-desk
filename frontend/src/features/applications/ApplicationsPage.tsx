import { useEffect, useMemo, useState } from "react";
import { useQuery, keepPreviousData } from "@tanstack/react-query";
import { ArrowDownUp, ArrowLeft, ArrowRight, Filter, Mail, Search, SlidersHorizontal, Smartphone, X } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { getApplications, getJobs, getStages } from "../../lib/api";
import { formatShortDate } from "../../lib/format";
import { ApiError } from "../../lib/api";
import { StageBadge } from "../../components/StageBadge";
import { LoadingRows, StatePanel } from "../../components/StatePanel";

export function ApplicationsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const urlSearch = searchParams.get("search") ?? "";
  const selectedJobId = searchParams.get("job") ?? "";
  const selectedStageId = searchParams.get("stage") ?? "";
  const sort = searchParams.get("sort") === "submitted_at_asc" ? "submitted_at_asc" : "submitted_at_desc";
  const page = Math.max(1, Number(searchParams.get("page") ?? "1") || 1);
  const [searchInput, setSearchInput] = useState(urlSearch);

  const jobsQuery = useQuery({ queryKey: ["jobs"], queryFn: ({ signal }) => getJobs(signal) });
  const stagesQuery = useQuery({
    queryKey: ["stages", selectedJobId],
    queryFn: ({ signal }) => getStages(selectedJobId, signal),
    enabled: Boolean(selectedJobId),
  });
  const applicationsQuery = useQuery({
    queryKey: ["applications", urlSearch, selectedJobId, selectedStageId, sort, page],
    queryFn: ({ signal }) => getApplications({ search: urlSearch, jobId: selectedJobId, stageId: selectedStageId, sort, page, pageSize: 20 }, signal),
    placeholderData: keepPreviousData,
  });

  useEffect(() => setSearchInput(urlSearch), [urlSearch]);

  useEffect(() => {
    if (!selectedStageId || !stagesQuery.data) return;
    if (!stagesQuery.data.some((stage) => stage.id === selectedStageId)) {
      const next = new URLSearchParams(searchParams);
      next.delete("stage");
      next.set("page", "1");
      setSearchParams(next, { replace: true });
    }
  }, [selectedStageId, stagesQuery.data, searchParams, setSearchParams]);

  useEffect(() => {
    const resolvedPage = applicationsQuery.data?.page;
    if (applicationsQuery.isPlaceholderData || applicationsQuery.isFetching || !resolvedPage || resolvedPage === page) return;
    const next = new URLSearchParams(searchParams);
    next.set("page", String(resolvedPage));
    setSearchParams(next, { replace: true });
  }, [applicationsQuery.data?.page, applicationsQuery.isFetching, applicationsQuery.isPlaceholderData, page, searchParams, setSearchParams]);

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      const trimmed = searchInput.trim();
      if (trimmed === urlSearch) return;
      const next = new URLSearchParams(searchParams);
      if (trimmed) next.set("search", trimmed); else next.delete("search");
      next.set("page", "1");
      setSearchParams(next, { replace: true });
    }, 350);
    return () => window.clearTimeout(timeout);
  }, [searchInput, urlSearch, searchParams, setSearchParams]);

  const selectedJobTitle = useMemo(
    () => jobsQuery.data?.find((job) => job.id === selectedJobId)?.title,
    [jobsQuery.data, selectedJobId],
  );

  function updateFilters(updates: Record<string, string | null>) {
    const next = new URLSearchParams(searchParams);
    Object.entries(updates).forEach(([key, value]) => {
      if (value) next.set(key, value); else next.delete(key);
    });
    setSearchParams(next, { replace: true });
  }

  function clearFilters() {
    setSearchInput("");
    setSearchParams({}, { replace: true });
  }

  const hasFilters = Boolean(urlSearch || selectedJobId || selectedStageId);
  const errorMessage = applicationsQuery.error instanceof ApiError
    ? applicationsQuery.error.message
    : "Applications could not be loaded.";
  const effectivePage = applicationsQuery.data?.page ?? page;

  return (
    <section className="page-stack">
      <div className="page-heading-row">
        <div>
          <div className="eyebrow">Recruiting workspace</div>
          <h1>Applications</h1>
          <p className="page-lede">Review incoming candidates and keep every hiring decision grounded in the record.</p>
        </div>
        <div className="heading-meta"><span className="meta-kicker">Current view</span><strong>{selectedJobTitle ?? "All jobs"}</strong></div>
      </div>

      <div className="filter-panel">
        <div className="filter-search-wrap">
          <Search size={18} aria-hidden="true" />
          <label className="sr-only" htmlFor="application-search">Search candidates</label>
          <input id="application-search" value={searchInput} onChange={(event) => setSearchInput(event.target.value)} placeholder="Search name, email or phone" />
          {searchInput && <button className="icon-button" type="button" aria-label="Clear search" onClick={() => setSearchInput("")}><X size={16} /></button>}
        </div>
        <div className="filter-select-wrap"><Filter size={16} aria-hidden="true" /><label className="sr-only" htmlFor="job-filter">Filter by job</label><select id="job-filter" value={selectedJobId} onChange={(event) => updateFilters({ job: event.target.value || null, stage: null, page: "1" })}><option value="">All jobs</option>{jobsQuery.data?.map((job) => <option key={job.id} value={job.id}>{job.title}</option>)}</select></div>
        <div className="filter-select-wrap" title={!selectedJobId ? "Select a job first to filter by stage." : undefined}><SlidersHorizontal size={16} aria-hidden="true" /><label className="sr-only" htmlFor="stage-filter">Filter by stage</label><select id="stage-filter" value={selectedStageId} disabled={!selectedJobId || stagesQuery.isLoading} onChange={(event) => updateFilters({ stage: event.target.value || null, page: "1" })}><option value="">All stages</option>{stagesQuery.data?.map((stage) => <option key={stage.id} value={stage.id}>{stage.name}</option>)}</select>{!selectedJobId && <span className="filter-disabled-hint">Select a job first</span>}</div>
        <div className="filter-select-wrap"><ArrowDownUp size={16} aria-hidden="true" /><label className="sr-only" htmlFor="sort-filter">Sort submissions</label><select id="sort-filter" value={sort} onChange={(event) => updateFilters({ sort: event.target.value, page: "1" })}><option value="submitted_at_desc">Newest first</option><option value="submitted_at_asc">Oldest first</option></select></div>
        {hasFilters && <button className="text-button filter-clear" type="button" onClick={clearFilters}>Clear filters</button>}
      </div>

      <div className="results-toolbar"><div className="results-count">{applicationsQuery.isPending ? "Loading applications…" : <><strong>{applicationsQuery.data?.total ?? 0}</strong> matching applications</>}{applicationsQuery.isFetching && !applicationsQuery.isPending && <span className="refreshing-label">Updating…</span>}</div><div className="results-context">Page {effectivePage} of {Math.max(1, Math.ceil((applicationsQuery.data?.total ?? 0) / 20))}</div></div>

      {applicationsQuery.isPending ? <LoadingRows /> : applicationsQuery.isError ? <StatePanel tone="error" title="Couldn’t load applications" message={errorMessage} action={<button className="button button-secondary" type="button" onClick={() => applicationsQuery.refetch()}>Try again</button>} /> : applicationsQuery.data.total === 0 ? <StatePanel title={hasFilters ? "No applications match these filters" : "No applications yet"} message={hasFilters ? "Try clearing a filter or searching for another candidate." : "Run the documented seed command to load the fictional recruiter workspace."} /> : <>
        <div className="application-table-card">
          <div className="table-scroll"><table className="application-table"><caption className="sr-only">Hiring applications</caption><thead><tr><th>Candidate</th><th>Role</th><th>Stage</th><th>Submitted</th><th><span className="sr-only">Actions</span></th></tr></thead><tbody>{applicationsQuery.data.items.map((application) => <tr key={application.id}><td><Link className="candidate-link" to={`/applications/${application.id}`} state={{ fromSearch: searchParams.toString() }}>{application.submitted_name}</Link><div className="contact-line"><Mail size={13} />{application.submitted_email}</div><div className="contact-line"><Smartphone size={13} />{application.submitted_phone}</div></td><td><span className="role-title">{application.job.title}</span><span className="profile-pill">{application.profile === "founding_engineer_form" ? "Careers portal" : "Standard application"}</span></td><td><StageBadge stage={application.current_stage} /></td><td><span className="date-cell">{formatShortDate(application.submitted_at)}</span></td><td className="table-action"><Link className="row-action" to={`/applications/${application.id}`} state={{ fromSearch: searchParams.toString() }}>Open <ArrowRight size={15} /></Link></td></tr>)}</tbody></table></div>
        </div>
        <div className="pagination-row"><span className="pagination-note">Showing {((effectivePage - 1) * 20) + 1}–{Math.min(effectivePage * 20, applicationsQuery.data.total)} of {applicationsQuery.data.total}</span><div className="pagination-controls"><button className="button button-secondary" disabled={!applicationsQuery.data.has_previous} onClick={() => updateFilters({ page: String(Math.max(1, effectivePage - 1)) })}><ArrowLeft size={16} /> Previous</button><button className="button button-secondary" disabled={!applicationsQuery.data.has_next} onClick={() => updateFilters({ page: String(effectivePage + 1) })}>Next <ArrowRight size={16} /></button></div></div>
      </>}
    </section>
  );
}
