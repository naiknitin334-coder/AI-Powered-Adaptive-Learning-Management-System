import { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { BookOpen, CheckSquare, Compass, ExternalLink, Sparkles, Square } from "lucide-react";
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from "recharts";
import { api } from "../api/client";
import { Badge, PageHeader, SkeletonCard } from "../components/ui/Primitives";
import { useToast } from "../context/ToastContext";

export default function SkillGapPage() {
  const [params] = useSearchParams();
  const initialJobId = params.get("jobId") || "";

  const [jobs, setJobs] = useState<any[]>([]);
  const [selectedJobId, setSelectedJobId] = useState(initialJobId);
  const [targetRole, setTargetRole] = useState("AI / Machine Learning Engineer");
  const [report, setReport] = useState<any>(null);
  const [roadmap, setRoadmap] = useState<any>(null);
  const [horizon, setHorizon] = useState<30 | 60 | 90>(30);
  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);

  const { showToast } = useToast();

  useEffect(() => {
    Promise.all([
      api.get<{ jobs: any[] }>("/jobs/recommendations"),
      api.get<{ reports: any[] }>("/skill-analysis/reports"),
      api.get<{ roadmaps: any[] }>("/skill-analysis/roadmaps"),
    ])
      .then(([jobsRes, repRes, roadRes]) => {
        setJobs(jobsRes.jobs || []);
        if (repRes.reports?.length) setReport(repRes.reports[0]);
        if (roadRes.roadmaps?.length) setRoadmap(roadRes.roadmaps[0]);
      })
      .catch((e) => showToast(e.message, "error"))
      .finally(() => setLoading(false));
  }, []);

  const handleGenerateGap = async () => {
    setGenerating(true);
    try {
      const payload = selectedJobId ? { job_id: Number(selectedJobId) } : { target_role: targetRole };
      const res = await api.post<{ report: any }>("/skill-analysis/gap-report", payload);
      setReport(res.report);
      showToast("Skill gap analysis updated!", "success");
    } catch (e: any) {
      showToast(e.message, "error");
    } finally {
      setGenerating(false);
    }
  };

  const handleGenerateRoadmap = async () => {
    setGenerating(true);
    try {
      const res = await api.post<{ roadmap: any }>("/skill-analysis/roadmap", {
        target_role: targetRole,
        horizon_days: horizon,
      });
      setRoadmap(res.roadmap);
      showToast("30/60/90-day career roadmap generated!", "success");
    } catch (e: any) {
      showToast(e.message, "error");
    } finally {
      setGenerating(false);
    }
  };

  const toggleResource = async (idx: number, currentVal: boolean) => {
    if (!report) return;
    try {
      const res = await api.post<{ report: any }>("/skill-analysis/resource-progress", {
        report_id: report.id,
        resource_index: idx,
        completed: !currentVal,
      });
      setReport(res.report);
    } catch (e: any) {
      showToast(e.message, "error");
    }
  };

  if (loading) return <SkeletonCard rows={6} />;

  const pieData = report
    ? [
        { name: "Matching", value: (report.matching_skills || []).length, color: "#34d399" },
        { name: "Partial", value: (report.partial_skills || []).length, color: "#fbbf24" },
        { name: "Missing", value: (report.missing_skills || []).length, color: "#F46049" },
      ].filter((d) => d.value > 0)
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Skill Gap Analysis & Career Roadmap"
        subtitle="Compare your verified skills against target jobs and generate structured 30/60/90-day preparation plans."
      />

      <div className="saas-card p-5 grid md:grid-cols-3 gap-4 items-end">
        <div>
          <label className="text-xs font-medium text-slate-500">Compare Against Job (Optional)</label>
          <select
            className="saas-input mt-1"
            value={selectedJobId}
            onChange={(e) => setSelectedJobId(e.target.value)}
          >
            <option value="">Use Target Role Benchmark Instead</option>
            {jobs.map((j) => (
              <option key={j.id} value={j.id}>
                {j.title} @ {j.company}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="text-xs font-medium text-slate-500">Target Career Role</label>
          <input
            className="saas-input mt-1"
            value={targetRole}
            onChange={(e) => setTargetRole(e.target.value)}
            placeholder="e.g. AI / ML Engineer, Full-Stack Developer"
          />
        </div>
        <div className="flex gap-2">
          <button onClick={handleGenerateGap} disabled={generating} className="btn-primary flex-1">
            <Sparkles className="h-4 w-4" /> Analyze Gaps
          </button>
          <button onClick={handleGenerateRoadmap} disabled={generating} className="btn-secondary flex-1">
            <Compass className="h-4 w-4" /> 30/60/90 Plan
          </button>
        </div>
      </div>

      {report && (
        <div className="grid lg:grid-cols-3 gap-6">
          <div className="saas-card p-6 flex flex-col items-center justify-center">
            <div className="text-xs font-semibold uppercase text-slate-500">Compatibility</div>
            <div className="font-serif text-4xl font-bold text-[#F46049] mt-1">
              {report.compatibility_percentage}%
            </div>
            <div className="text-xs text-slate-500 mt-1 text-center">{report.target_role}</div>
            <div className="h-48 w-full mt-2">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie data={pieData} dataKey="value" innerRadius={44} outerRadius={68} paddingAngle={4}>
                    {pieData.map((entry, idx) => (
                      <Cell key={idx} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="saas-card p-6 lg:col-span-2 space-y-4">
            <h3 className="font-serif font-semibold text-xl">Skill Breakdown</h3>
            <div>
              <div className="text-xs font-semibold text-emerald-400 mb-1.5">Matching Skills</div>
              <div className="flex flex-wrap gap-1.5">
                {(report.matching_skills || []).length ? (
                  report.matching_skills.map((s: string) => <Badge key={s} variant="emerald">{s}</Badge>)
                ) : (
                  <span className="text-xs text-slate-500">None yet — add skills in Profile.</span>
                )}
              </div>
            </div>
            <div>
              <div className="text-xs font-semibold text-amber-400 mb-1.5">Partially Matching / Adjacent Skills</div>
              <div className="flex flex-wrap gap-1.5">
                {(report.partial_skills || []).length ? (
                  report.partial_skills.map((s: string) => <Badge key={s} variant="amber">{s}</Badge>)
                ) : (
                  <span className="text-xs text-slate-500">None detected.</span>
                )}
              </div>
            </div>
            <div>
              <div className="text-xs font-semibold text-[#F46049] mb-1.5">Missing Skills (Priority Learning)</div>
              <div className="flex flex-wrap gap-1.5">
                {(report.missing_skills || []).length ? (
                  report.missing_skills.map((s: string) => <Badge key={s} variant="coral">{s}</Badge>)
                ) : (
                  <span className="text-xs text-emerald-400">Zero missing skills! Great alignment.</span>
                )}
              </div>
            </div>

            {(report.recommended_resources || []).length > 0 && (
              <div className="pt-3 border-t border-slate-200 dark:border-white/10">
                <div className="text-xs font-semibold uppercase text-slate-500 mb-2 flex items-center gap-1.5">
                  <BookOpen className="h-3.5 w-3.5" /> Recommended Learning Resources (Track Progress)
                </div>
                <div className="space-y-2">
                  {report.recommended_resources.map((res: any, idx: number) => (
                    <div
                      key={idx}
                      className="flex items-center justify-between gap-3 rounded-xl border border-slate-200 dark:border-white/10 px-3.5 py-2.5 text-xs"
                    >
                      <button
                        onClick={() => toggleResource(idx, res.completed)}
                        className="flex items-center gap-2.5 text-left flex-1"
                      >
                        {res.completed ? (
                          <CheckSquare className="h-4 w-4 text-emerald-400 shrink-0" />
                        ) : (
                          <Square className="h-4 w-4 text-slate-400 shrink-0" />
                        )}
                        <span className={res.completed ? "line-through text-slate-400" : "font-medium"}>
                          <strong>{res.skill}:</strong> {res.title} ({res.platform})
                        </span>
                      </button>
                      <a href={res.url} target="_blank" rel="noreferrer" className="text-[#F46049] hover:underline flex items-center gap-1">
                        Open <ExternalLink className="h-3 w-3" />
                      </a>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {roadmap && (
        <div className="saas-card p-6 space-y-5">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h2 className="font-serif text-xl font-semibold">Personalized 30 / 60 / 90-Day Career Roadmap</h2>
              <p className="text-xs text-slate-500">Target Role: {roadmap.target_role} • Readiness Snapshot: {roadmap.readiness_score}/100</p>
            </div>
            <div className="flex gap-1.5">
              {([30, 60, 90] as const).map((d) => (
                <button
                  key={d}
                  onClick={() => setHorizon(d)}
                  className={`px-3 py-1 rounded-lg text-xs font-semibold ${horizon === d ? "bg-[#F46049] text-white" : "bg-slate-100 dark:bg-[#141D2F]"}`}
                >
                  {d}d
                </button>
              ))}
            </div>
          </div>

          <div className="grid md:grid-cols-3 gap-4">
            {[
              { title: "Days 1–30: Foundation & Gaps", items: roadmap.plan_30 || [] },
              { title: "Days 31–60: Projects & Applying", items: roadmap.plan_60 || [] },
              { title: "Days 61–90: Mastery & Loops", items: roadmap.plan_90 || [] },
            ].map((col) => (
              <div key={col.title} className="rounded-xl border border-slate-200 dark:border-white/10 p-4 bg-slate-50/70 dark:bg-[#0B101B]">
                <div className="font-semibold text-sm text-[#F46049] mb-3">{col.title}</div>
                <ul className="space-y-2 text-xs text-slate-600 dark:text-slate-300 list-disc pl-4">
                  {col.items.map((item: string, i: number) => <li key={i}>{item}</li>)}
                </ul>
              </div>
            ))}
          </div>

          <div className="grid md:grid-cols-2 gap-4 pt-2 border-t border-slate-200 dark:border-white/10">
            <div>
              <div className="text-xs font-semibold uppercase text-slate-500 mb-2">Weekly Career Actions</div>
              <ul className="space-y-1.5 text-xs text-slate-600 dark:text-slate-300 list-disc pl-4">
                {(roadmap.weekly_actions || []).map((w: string, i: number) => <li key={i}>{w}</li>)}
              </ul>
            </div>
            <div>
              <div className="text-xs font-semibold uppercase text-slate-500 mb-2">Recommended Certifications</div>
              <div className="space-y-2">
                {(roadmap.certifications || []).map((c: any, i: number) => (
                  <div key={i} className="rounded-xl border border-slate-200 dark:border-white/10 px-3 py-2 text-xs">
                    <div className="font-semibold">{c.name} <span className="text-[#F46049]">({c.provider})</span></div>
                    <div className="text-slate-500">{c.reason}</div>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
