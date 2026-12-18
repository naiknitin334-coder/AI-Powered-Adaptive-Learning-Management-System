import { FormEvent, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import {
  Bookmark,
  Briefcase,
  ExternalLink,
  MapPin,
  Plus,
  Search,
  SearchCheck,
  Sparkles,
  Wand2,
} from "lucide-react";
import { api } from "../api/client";
import { Badge, EmptyState, PageHeader, ScoreBadge, SkeletonCard } from "../components/ui/Primitives";
import { useToast } from "../context/ToastContext";

export default function JobsPage() {
  const [filters, setFilters] = useState({
    query: "",
    location: "",
    company: "",
    job_type: "",
    experience_category: "",
    remote_only: false,
    provider: "auto",
  });
  const [jobs, setJobs] = useState<any[]>([]);
  const [providerUsed, setProviderUsed] = useState("demo_catalog");
  const [loading, setLoading] = useState(true);
  const [searching, setSearching] = useState(false);
  const [autoRunning, setAutoRunning] = useState(false);
  const [savedOnly, setSavedOnly] = useState(false);
  const [showCustomModal, setShowCustomModal] = useState(false);
  const [customJob, setCustomJob] = useState({
    title: "",
    company: "",
    location: "Remote",
    job_type: "Internship",
    experience_category: "Internship",
    salary_display: "Not Disclosed",
    apply_url: "",
    description: "",
  });

  const { showToast } = useToast();
  const navigate = useNavigate();

  const runSearch = async (override: any = null) => {
    setSearching(true);
    setSavedOnly(false);
    try {
      const payload = override || filters;
      const res = await api.post<{ jobs: any[]; provider_used: string }>("/jobs/search", payload);
      setJobs(res.jobs || []);
      setProviderUsed(res.provider_used || "demo_catalog");
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setLoading(false);
      setSearching(false);
    }
  };

  const loadSavedJobs = async () => {
    setSearching(true);
    setSavedOnly(true);
    try {
      const res = await api.get<{ jobs: any[] }>("/jobs/saved");
      setJobs(res.jobs || []);
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setSearching(false);
    }
  };

  useEffect(() => {
    runSearch();
  }, []);

  const handleToggleSave = async (jobId: number) => {
    try {
      const res = await api.post<{ is_saved: boolean }>(`/jobs/${jobId}/save`, {});
      setJobs((prev) =>
        prev.map((j) =>
          j.id === jobId && j.match ? { ...j, match: { ...j.match, is_saved: res.is_saved } } : j
        )
      );
      showToast(res.is_saved ? "Job saved!" : "Removed from saved jobs.", "info");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const handleAddToTracker = async (job: any) => {
    try {
      await api.post("/applications", {
        job_id: job.id,
        company_name: job.company,
        role_title: job.title,
        location: job.location,
        apply_url: job.apply_url,
        status: "Saved",
        compatibility_score: job.match?.compatibility_score ?? null,
      });
      showToast(`Added "${job.title}" to Application Tracker.`, "success");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const handleAutonomousInternships = async () => {
    setAutoRunning(true);
    try {
      const res = await api.post<{ summary_report: string }>("/agents/workflow", {
        workflow_type: "find_internships",
        query: filters.query || "AI ML Software Intern",
      });
      showToast(res.summary_report, "success");
      runSearch();
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setAutoRunning(false);
    }
  };

  const handleCreateCustomJob = async (e: FormEvent) => {
    e.preventDefault();
    try {
      const created = await api.post("/jobs/manual", customJob);
      setJobs((prev) => [created, ...prev]);
      setShowCustomModal(false);
      setCustomJob({ title: "", company: "", location: "Remote", job_type: "Internship", experience_category: "Internship", salary_display: "Not Disclosed", apply_url: "", description: "" });
      showToast("Custom job description added & scored!", "success");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Smart Job Search"
        subtitle="Discover, filter, and rank opportunities with transparent 0–100 AI compatibility scoring."
        actions={
          <>
            <button
              onClick={() => (savedOnly ? runSearch() : loadSavedJobs())}
              className={`btn-secondary ${savedOnly ? "border-[#F46049] text-[#F46049]" : ""}`}
            >
              <Bookmark className="h-4 w-4" /> {savedOnly ? "All Jobs" : "Saved Jobs"}
            </button>
            <button onClick={() => setShowCustomModal(true)} className="btn-secondary">
              <Plus className="h-4 w-4" /> Paste Custom JD
            </button>
            <button onClick={handleAutonomousInternships} disabled={autoRunning} className="btn-primary">
              <Wand2 className="h-4 w-4" />
              {autoRunning ? "Agents Discovering..." : "Auto-Find Suitable Roles"}
            </button>
          </>
        }
      />

      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 dark:border-white/[0.08] bg-white dark:bg-[#0F1624] px-4 py-2.5 text-xs">
        <div className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-[#F46049]" />
          <span>
            Active Source: <strong className="uppercase">{providerUsed.replace("_", " ")}</strong>
          </span>
          {providerUsed === "demo_catalog" && (
            <Badge variant="amber">Demo Sample Job Catalog (configure Adzuna/RapidAPI keys in backend/.env for live feeds)</Badge>
          )}
        </div>
        <span className="text-slate-500">{jobs.length} unique listing(s) ranked</span>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          runSearch();
        }}
        className="saas-card p-4 space-y-3"
      >
        <div className="grid sm:grid-cols-2 lg:grid-cols-6 gap-3">
          <div className="lg:col-span-2 relative">
            <Search className="h-4 w-4 text-slate-400 absolute left-3.5 top-3" />
            <input
              className="saas-input pl-10"
              placeholder="Keywords (e.g. AI, React, FastAPI, Python)"
              value={filters.query}
              onChange={(e) => setFilters({ ...filters, query: e.target.value })}
            />
          </div>
          <input
            className="saas-input"
            placeholder="Location (Bengaluru, Remote)"
            value={filters.location}
            onChange={(e) => setFilters({ ...filters, location: e.target.value })}
          />
          <input
            className="saas-input"
            placeholder="Company"
            value={filters.company}
            onChange={(e) => setFilters({ ...filters, company: e.target.value })}
          />
          <select
            className="saas-input"
            value={filters.experience_category}
            onChange={(e) => setFilters({ ...filters, experience_category: e.target.value })}
          >
            <option value="">All Levels</option>
            <option value="Internship">Internship</option>
            <option value="Fresher">Fresher</option>
            <option value="Experienced">Experienced</option>
          </select>
          <button type="submit" disabled={searching} className="btn-primary">
            {searching ? "Searching..." : "Search & Rank"}
          </button>
        </div>

        <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500">
          <div className="flex items-center gap-2">
            <span>Job Type:</span>
            <select
              className="saas-input py-1 px-2.5 w-32 text-xs"
              value={filters.job_type}
              onChange={(e) => setFilters({ ...filters, job_type: e.target.value })}
            >
              <option value="">Any Type</option>
              <option value="Internship">Internship</option>
              <option value="Full-time">Full-time</option>
              <option value="Part-time">Part-time</option>
              <option value="Contract">Contract</option>
            </select>
          </div>
          <label className="inline-flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              className="accent-[#F46049]"
              checked={filters.remote_only}
              onChange={(e) => setFilters({ ...filters, remote_only: e.target.checked })}
            />
            <span>Remote Only</span>
          </label>
        </div>
      </form>

      {loading ? (
        <div className="space-y-4">
          {[1, 2, 3].map((i) => <SkeletonCard key={i} rows={3} />)}
        </div>
      ) : jobs.length === 0 ? (
        <EmptyState
          icon={Briefcase}
          title="No jobs matched those filters"
          description="Try clearing location/company filters or paste any external job description manually."
        />
      ) : (
        <div className="grid gap-4">
          {jobs.map((job) => (
            <div key={job.id} className="saas-card p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-5">
              <div className="space-y-2 flex-1 min-w-0">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="font-serif font-semibold text-xl text-slate-900 dark:text-white">{job.title}</h3>
                  {job.match && <ScoreBadge score={job.match.compatibility_score} />}
                  <Badge variant="coral">{job.experience_category}</Badge>
                  <Badge>{job.job_type}</Badge>
                </div>

                <div className="flex flex-wrap items-center gap-4 text-xs text-slate-500 dark:text-slate-400">
                  <span className="font-semibold text-slate-700 dark:text-slate-200">{job.company}</span>
                  <span className="flex items-center gap-1"><MapPin className="h-3.5 w-3.5" /> {job.location}</span>
                  <span>Salary: {job.salary_display}</span>
                </div>

                <p className="text-sm text-slate-600 dark:text-slate-300 line-clamp-2">{job.description}</p>

                {job.match && (
                  <div className="text-xs text-slate-500 dark:text-slate-400 bg-slate-100/70 dark:bg-[#0B101B] rounded-xl px-3 py-2">
                    <strong className="text-[#F46049]">Why it fits:</strong> {job.match.explanation}
                  </div>
                )}
              </div>

              <div className="flex flex-wrap lg:flex-col gap-2 shrink-0">
                <button onClick={() => navigate(`/job-analysis/${job.id}`)} className="btn-primary text-xs">
                  <SearchCheck className="h-3.5 w-3.5" /> Analyze JD
                </button>
                <button onClick={() => handleAddToTracker(job)} className="btn-secondary text-xs">
                  Track Application
                </button>
                <div className="flex gap-2">
                  <button
                    onClick={() => handleToggleSave(job.id)}
                    className={`btn-secondary text-xs flex-1 ${job.match?.is_saved ? "border-[#F46049] text-[#F46049]" : ""}`}
                  >
                    <Bookmark className="h-3.5 w-3.5" /> {job.match?.is_saved ? "Saved" : "Save"}
                  </button>
                  {job.apply_url && (
                    <a
                      href={job.apply_url}
                      target="_blank"
                      rel="noreferrer"
                      className="btn-secondary text-xs"
                      title="Open original listing URL"
                    >
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  )}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {showCustomModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 backdrop-blur-sm p-4">
          <form onSubmit={handleCreateCustomJob} className="saas-card max-w-lg w-full p-6 space-y-4 shadow-2xl">
            <h3 className="font-serif text-xl font-semibold">Paste External Job Description</h3>
            <div className="grid sm:grid-cols-2 gap-3">
              <input required className="saas-input" placeholder="Job Title" value={customJob.title} onChange={(e) => setCustomJob({ ...customJob, title: e.target.value })} />
              <input required className="saas-input" placeholder="Company Name" value={customJob.company} onChange={(e) => setCustomJob({ ...customJob, company: e.target.value })} />
              <input className="saas-input" placeholder="Location" value={customJob.location} onChange={(e) => setCustomJob({ ...customJob, location: e.target.value })} />
              <select className="saas-input" value={customJob.experience_category} onChange={(e) => setCustomJob({ ...customJob, experience_category: e.target.value, job_type: e.target.value === "Internship" ? "Internship" : "Full-time" })}>
                <option value="Internship">Internship</option>
                <option value="Fresher">Fresher</option>
                <option value="Experienced">Experienced</option>
              </select>
            </div>
            <input className="saas-input" placeholder="Original Apply URL (optional)" value={customJob.apply_url} onChange={(e) => setCustomJob({ ...customJob, apply_url: e.target.value })} />
            <textarea
              required
              minLength={20}
              rows={5}
              className="saas-input"
              placeholder="Paste the full job description here..."
              value={customJob.description}
              onChange={(e) => setCustomJob({ ...customJob, description: e.target.value })}
            />
            <div className="flex justify-end gap-2">
              <button type="button" onClick={() => setShowCustomModal(false)} className="btn-secondary">Cancel</button>
              <button type="submit" className="btn-primary">Save & Analyze Match</button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
