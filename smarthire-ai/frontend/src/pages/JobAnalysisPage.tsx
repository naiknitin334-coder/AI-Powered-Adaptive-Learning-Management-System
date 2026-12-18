import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { CheckCircle2, FileText, MessageSquareCode, RefreshCw, SearchCheck, Target } from "lucide-react";
import { PolarAngleAxis, PolarGrid, Radar, RadarChart, ResponsiveContainer, Tooltip } from "recharts";
import { api } from "../api/client";
import { Badge, EmptyState, PageHeader, ScoreBadge, SkeletonCard } from "../components/ui/Primitives";
import { useToast } from "../context/ToastContext";

export default function JobAnalysisPage() {
  const { jobId } = useParams();
  const [jobsList, setJobsList] = useState<any[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(jobId ? Number(jobId) : null);
  const [job, setJob] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [analyzing, setAnalyzing] = useState(false);

  const { showToast } = useToast();
  const navigate = useNavigate();

  useEffect(() => {
    api
      .get<{ jobs: any[] }>("/jobs/recommendations")
      .then((res) => {
        const list = res.jobs || [];
        setJobsList(list);
        if (!selectedId && list.length > 0) {
          setSelectedId(list[0].id);
        } else if (list.length === 0) {
          setLoading(false);
        }
      })
      .catch((err) => {
        showToast(err.message, "error");
        setLoading(false);
      });
  }, []);

  useEffect(() => {
    if (!selectedId) return;
    setLoading(true);
    api
      .get<any>(`/jobs/${selectedId}`)
      .then((d) => {
        setJob(d);
        if (!d.requirements) {
          return api.post(`/jobs/${selectedId}/analyze`, {}).then(setJob);
        }
      })
      .catch((err) => showToast(err.message, "error"))
      .finally(() => setLoading(false));
  }, [selectedId]);

  const reanalyze = async () => {
    if (!selectedId) return;
    setAnalyzing(true);
    try {
      const updated = await api.post(`/jobs/${selectedId}/analyze?force_refresh=true`, {});
      setJob(updated);
      showToast("Job Description re-analyzed.", "success");
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setAnalyzing(false);
    }
  };

  if (loading) return <SkeletonCard rows={6} />;
  if (!job) {
    return (
      <EmptyState
        icon={SearchCheck}
        title="No job selected"
        description="Search or paste a job in Smart Job Search first to unlock deep AI JD analysis."
        action={<button onClick={() => navigate("/jobs")} className="btn-primary">Go to Job Search</button>}
      />
    );
  }

  const req = job.requirements || {};
  const match = job.match || {};
  const radarData = [
    { metric: "Skills", score: match.skill_score || 0 },
    { metric: "Education", score: match.education_score || 0 },
    { metric: "Experience", score: match.experience_score || 0 },
    { metric: "Interests", score: match.interest_score || 0 },
    { metric: "Location", score: match.location_score || 0 },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Job Description Analysis"
        subtitle="Agent 3 extracts required skills, tools, qualifications, responsibilities, and plain-English summaries."
        actions={
          <div className="flex flex-wrap gap-2">
            <select
              className="saas-input max-w-xs"
              value={selectedId || ""}
              onChange={(e) => setSelectedId(Number(e.target.value))}
            >
              {jobsList.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title} — {j.company}
                </option>
              ))}
            </select>
            <button onClick={reanalyze} disabled={analyzing} className="btn-secondary">
              <RefreshCw className={`h-4 w-4 ${analyzing ? "animate-spin" : ""}`} /> Re-Analyze
            </button>
          </div>
        }
      />

      <div className="saas-card p-6 flex flex-col lg:flex-row justify-between gap-6">
        <div className="space-y-2 flex-1">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="font-serif text-2xl font-semibold">{job.title}</h2>
            {job.match && <ScoreBadge score={job.match.compatibility_score} />}
            <Badge variant="coral">{req.experience_summary || job.experience_category}</Badge>
          </div>
          <div className="text-sm text-slate-500 dark:text-slate-400">
            {job.company} • {job.location} • {job.salary_display}
          </div>
          <p className="pt-2 text-sm text-slate-700 dark:text-slate-200 leading-relaxed">
            {req.simplified_explanation || job.ai_summary}
          </p>
          <div className="pt-3 flex flex-wrap gap-2">
            <button onClick={() => navigate(`/skills?jobId=${job.id}`)} className="btn-primary text-xs">
              <Target className="h-3.5 w-3.5" /> Open Skill Gap Report
            </button>
            <button onClick={() => navigate(`/resume?jobId=${job.id}`)} className="btn-secondary text-xs">
              <FileText className="h-3.5 w-3.5" /> Tailor Resume
            </button>
            <button onClick={() => navigate(`/interview?jobId=${job.id}`)} className="btn-secondary text-xs">
              <MessageSquareCode className="h-3.5 w-3.5" /> Practice Interview
            </button>
          </div>
        </div>

        <div className="w-full lg:w-72 h-56 shrink-0">
          <ResponsiveContainer width="100%" height="100%">
            <RadarChart data={radarData}>
              <PolarGrid strokeOpacity={0.2} />
              <PolarAngleAxis dataKey="metric" tick={{ fontSize: 11 }} />
              <Tooltip />
              <Radar name="Compatibility" dataKey="score" stroke="#F46049" fill="#F46049" fillOpacity={0.35} />
            </RadarChart>
          </ResponsiveContainer>
        </div>
      </div>

      <div className="grid md:grid-cols-2 gap-6">
        <div className="saas-card p-6 space-y-4">
          <h3 className="font-serif font-semibold text-xl">Required & Preferred Skills</h3>
          <div>
            <div className="text-xs font-semibold uppercase text-slate-500 mb-2">Required Skills</div>
            <div className="flex flex-wrap gap-1.5">
              {(req.required_skills || []).map((s: string) => <Badge key={s} variant="coral">{s}</Badge>)}
            </div>
          </div>
          <div>
            <div className="text-xs font-semibold uppercase text-slate-500 mb-2">Preferred Skills</div>
            <div className="flex flex-wrap gap-1.5">
              {(req.preferred_skills || []).map((s: string) => <Badge key={s} variant="amber">{s}</Badge>)}
            </div>
          </div>
          <div>
            <div className="text-xs font-semibold uppercase text-slate-500 mb-2">Tools & Frameworks</div>
            <div className="flex flex-wrap gap-1.5">
              {(req.tools_and_frameworks || []).map((s: string) => <Badge key={s}>{s}</Badge>)}
            </div>
          </div>
          <div>
            <div className="text-xs font-semibold uppercase text-slate-500 mb-2">ATS Keywords</div>
            <div className="flex flex-wrap gap-1.5">
              {(req.keywords || []).map((k: string) => <Badge key={k} variant="emerald">{k}</Badge>)}
            </div>
          </div>
        </div>

        <div className="saas-card p-6 space-y-4">
          <h3 className="font-serif font-semibold text-xl">Responsibilities & Qualifications</h3>
          <div>
            <div className="text-xs font-semibold uppercase text-slate-500 mb-2">Key Responsibilities</div>
            <ul className="space-y-2 text-sm text-slate-600 dark:text-slate-300">
              {(req.responsibilities || []).map((r: string, i: number) => (
                <li key={i} className="flex items-start gap-2">
                  <CheckCircle2 className="h-4 w-4 text-[#F46049] shrink-0 mt-0.5" />
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <div className="text-xs font-semibold uppercase text-slate-500 mb-2">Qualifications</div>
            <ul className="space-y-1.5 text-sm text-slate-600 dark:text-slate-300 list-disc pl-5">
              {(req.qualifications || []).map((q: string, i: number) => <li key={i}>{q}</li>)}
            </ul>
          </div>
        </div>
      </div>
    </div>
  );
}
