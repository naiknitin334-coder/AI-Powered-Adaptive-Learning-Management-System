import { useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  ArrowUpRight,
  BarChart3,
  BookOpen,
  Briefcase,
  CheckCircle2,
  Crown,
  FileText,
  Globe,
  Info,
  MapPin,
  MessageSquare,
  Play,
  Sparkles,
  Target,
  TrendingUp,
  User,
  Users,
} from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api/client";
import { Badge, ScoreBadge, SkeletonCard } from "../components/ui/Primitives";
import { useToast } from "../context/ToastContext";

interface DashboardOverview {
  user: { full_name: string; email: string };
  command_center?: {
    target_role: string;
    preferred_locations: string[];
    skill_gap_map: { name: string; score: number }[];
    latest_resume_ats: number | null;
    resumes_count: number;
    mock_interviews_completed: number;
    mock_interview_avg_score: number;
    learning_modules_count: number;
  };
  metrics: {
    total_jobs_discovered: number;
    recommended_jobs_count: number;
    applications_submitted: number;
    applications_total_tracked: number;
    upcoming_interviews: number;
    avg_compatibility_score: number;
    skill_development_progress: number;
    skills_count: number;
    unread_notifications: number;
  };
  placement_readiness: {
    overall_score: number;
    breakdown: Record<string, { score: number; weight: string }>;
    disclaimer: string;
  };
  top_matches: Array<{
    job_id: number;
    title: string;
    company: string;
    location: string;
    job_type: string;
    compatibility_score: number;
    missing_skills: string[];
  }>;
  daily_recommendations: Array<{
    title: string;
    detail: string;
    action_url: string;
    priority: string;
  }>;
  recent_activities: Array<{
    id: number;
    agent_name: string;
    action: string;
    status: string;
    mode: string;
    duration_ms: number;
  }>;
  system_status: {
    ai_mode: string;
    gemini_configured: boolean;
  };
}

function RadialRing({ score }: { score: number }) {
  const clamped = Math.max(0, Math.min(100, Number(score || 0)));
  const radius = 58;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clamped / 100) * circumference;

  return (
    <div className="relative flex items-center justify-center w-36 h-36 mx-auto">
      <svg className="w-36 h-36 -rotate-90" viewBox="0 0 140 140">
        <defs>
          <linearGradient id="coralRingGrad" x1="0%" y1="0%" x2="100%" y2="100%">
            <stop offset="0%" stopColor="#F46049" />
            <stop offset="100%" stopColor="#FB8D7D" />
          </linearGradient>
        </defs>
        <circle
          cx="70"
          cy="70"
          r={radius}
          fill="none"
          stroke="currentColor"
          className="text-slate-200 dark:text-white/10"
          strokeWidth="10"
        />
        <circle
          cx="70"
          cy="70"
          r={radius}
          fill="none"
          stroke="url(#coralRingGrad)"
          strokeWidth="10"
          strokeLinecap="round"
          strokeDasharray={circumference}
          strokeDashoffset={strokeDashoffset}
          className="transition-all duration-700 ease-out"
        />
      </svg>
      <div className="absolute inset-0 flex flex-col items-center justify-center">
        <span className="text-3xl font-bold tracking-tight">{Math.round(clamped)}%</span>
        <span className="text-[11px] font-medium text-[#F46049]">
          {clamped >= 75 ? "Strong Match" : clamped >= 50 ? "Growing Fit" : "Getting Started"}
        </span>
      </div>
    </div>
  );
}

export default function DashboardPage() {
  const [data, setData] = useState<DashboardOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [runningAudit, setRunningAudit] = useState(false);
  const { showToast } = useToast();
  const navigate = useNavigate();

  const loadDashboard = () => {
    setLoading(true);
    api
      .get<DashboardOverview>("/agents/dashboard-overview")
      .then(setData)
      .catch((err) => showToast(err.message, "error"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  const runFullAudit = async () => {
    setRunningAudit(true);
    try {
      const res = await api.post<{ summary_report: string }>("/agents/workflow", {
        workflow_type: "full_career_audit",
      });
      showToast(res.summary_report, "success");
      loadDashboard();
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setRunningAudit(false);
    }
  };

  if (loading || !data) {
    return (
      <div className="space-y-6">
        <SkeletonCard rows={2} />
        <div className="grid sm:grid-cols-3 gap-4">
          {[1, 2, 3].map((i) => (
            <SkeletonCard key={i} rows={3} />
          ))}
        </div>
      </div>
    );
  }

  const { user, command_center, metrics, placement_readiness, top_matches, daily_recommendations, recent_activities, system_status } = data;
  const cc = command_center || {
    target_role: "Software & AI Engineer",
    preferred_locations: ["Bengaluru", "Remote"],
    skill_gap_map: [],
    latest_resume_ats: null,
    resumes_count: 0,
    mock_interviews_completed: 0,
    mock_interview_avg_score: 0,
    learning_modules_count: 0,
  };

  const breakdownEntries = Object.entries(placement_readiness.breakdown || {}).map(([key, val]) => ({
    name: key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase()),
    score: val.score,
  }));

  // Career progression timeline active index based on readiness & applications
  const activeStageIdx =
    metrics.applications_submitted > 0 && placement_readiness.overall_score >= 65
      ? 2
      : metrics.skills_count >= 3
      ? 1
      : 0;

  return (
    <div className="space-y-6">
      {/* Editorial Command Center Header */}
      <div className="flex flex-col md:flex-row md:items-end justify-between gap-4">
        <div>
          <div className="text-xs font-medium uppercase tracking-widest text-[#F46049] mb-1">
            Welcome, {user.full_name}
          </div>
          <h1 className="font-serif text-3xl sm:text-4xl font-semibold tracking-tight text-slate-900 dark:text-white">
            Career Intelligence Command Center
          </h1>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <Badge variant={system_status.gemini_configured ? "emerald" : "amber"}>
            {system_status.gemini_configured ? "Live Gemini AI" : "Demo Intelligence Mode"}
          </Badge>
          <button onClick={runFullAudit} disabled={runningAudit} className="btn-primary">
            <Play className="h-4 w-4" />
            {runningAudit ? "Running Agents..." : "Run Full Career Audit"}
          </button>
        </div>
      </div>

      {/* ROW 1: Cream Career Goal + Radial Match Ring + Skill Gap Map (exact reference layout) */}
      <div className="grid lg:grid-cols-12 gap-5">
        {/* Card 1: Warm Cream Highlight Card */}
        <div className="cream-highlight-card p-6 lg:col-span-4 flex flex-col justify-between">
          <div>
            <div className="flex items-center justify-between">
              <div className="inline-flex items-center gap-2 text-xs font-semibold text-slate-700">
                <span className="h-7 w-7 rounded-lg bg-[#F46049] text-white flex items-center justify-center">
                  <User className="h-4 w-4" />
                </span>
                Career Goal
              </div>
              <span className="text-xs text-slate-400">•••</span>
            </div>

            <div className="mt-6 font-serif text-3xl font-semibold leading-tight text-[#141923]">
              {cc.target_role}
            </div>
            <p className="mt-2 text-xs text-slate-600">
              {metrics.skills_count} profile skill(s) • {metrics.applications_total_tracked} tracked roles
            </p>
          </div>

          <button
            onClick={() => navigate("/profile")}
            className="mt-6 inline-flex items-center gap-2 rounded-xl border border-black/15 bg-black/[0.04] hover:bg-black/[0.08] px-3.5 py-2 text-xs font-semibold text-[#141923] w-fit transition"
          >
            <Target className="h-3.5 w-3.5 text-[#F46049]" />
            Target Role
          </button>
        </div>

        {/* Card 2: Placement Readiness / Career Match Score Radial Ring */}
        <div className="saas-card p-6 lg:col-span-3 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-2">
            <span className="text-sm font-medium text-slate-700 dark:text-slate-200">
              Career Readiness Score
            </span>
            <span className="text-xs text-slate-500">•••</span>
          </div>

          <RadialRing score={placement_readiness.overall_score} />

          <div className="mt-4 flex items-center justify-center gap-1.5 rounded-xl border border-slate-200 dark:border-white/[0.08] bg-slate-100/70 dark:bg-[#131B2B] px-3 py-2 text-xs text-slate-600 dark:text-slate-300">
            <TrendingUp className="h-3.5 w-3.5 text-[#F46049]" />
            <span>Avg Job Match: {metrics.avg_compatibility_score}%</span>
          </div>
        </div>

        {/* Card 3: Skill Gap Map */}
        <div className="saas-card p-6 lg:col-span-5 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-4">
            <span className="text-sm font-semibold">Skill Gap Map</span>
            <Link to="/skills" className="text-xs text-[#F46049] hover:underline">
              Full Analysis
            </Link>
          </div>

          {cc.skill_gap_map.length === 0 ? (
            <div className="py-6 text-center text-xs text-slate-500">
              Add skills in{" "}
              <Link to="/profile" className="text-[#F46049] underline">
                Student Profile
              </Link>{" "}
              to populate your Skill Gap Map.
            </div>
          ) : (
            <div className="space-y-3.5">
              {cc.skill_gap_map.map((item) => {
                const dotColor =
                  item.score >= 72 ? "bg-emerald-400" : item.score >= 55 ? "bg-amber-400" : "bg-[#F46049]";
                return (
                  <div key={item.name} className="grid grid-cols-12 items-center gap-3 text-xs">
                    <span className="col-span-4 truncate text-slate-600 dark:text-slate-300">{item.name}</span>
                    <div className="col-span-6 h-2 rounded-full bg-slate-200 dark:bg-white/[0.08] overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-[#DF4B35] to-[#FB8D7D]"
                        style={{ width: `${Math.min(100, Math.max(8, item.score))}%` }}
                      />
                    </div>
                    <div className="col-span-2 flex items-center justify-end gap-1.5 font-medium">
                      <span>{item.score}%</span>
                      <span className={`h-2 w-2 rounded-full ${dotColor}`} />
                    </div>
                  </div>
                );
              })}
            </div>
          )}

          <div className="mt-4 pt-3 border-t border-slate-200 dark:border-white/[0.07] flex items-center gap-4 text-[11px] text-slate-500 dark:text-slate-400">
            <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-emerald-400" /> Strong</span>
            <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-amber-400" /> Moderate</span>
            <span className="flex items-center gap-1.5"><span className="h-2 w-2 rounded-full bg-[#F46049]" /> Needs Focus</span>
          </div>
        </div>
      </div>

      {/* ROW 2: Career Path Timeline + Job Match + Interview Prep */}
      <div className="grid lg:grid-cols-12 gap-5">
        {/* Career Path Timeline */}
        <div className="saas-card p-6 lg:col-span-6 flex flex-col justify-between">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-2 text-sm font-semibold">
              <span className="h-6 w-6 rounded-lg bg-[#F46049]/15 text-[#F46049] flex items-center justify-center">
                <Activity className="h-3.5 w-3.5" />
              </span>
              Career Path Timeline
            </div>
            <Link to="/skills" className="text-xs text-slate-400 hover:text-[#F46049]">
              30/60/90 Roadmap →
            </Link>
          </div>

          <div className="grid grid-cols-4 items-center gap-2 text-center">
            {[
              { label: "Profile & Skills", icon: BarChart3 },
              { label: "Internship Ready", icon: Users },
              { label: "Full-Time Role", icon: Briefcase },
              { label: "Placed / Lead", icon: Crown },
            ].map((step, idx) => {
              const Icon = step.icon;
              const isActive = idx === activeStageIdx;
              const isDone = idx < activeStageIdx;
              return (
                <div key={step.label} className="flex flex-col items-center relative">
                  <div
                    className={`h-11 w-11 rounded-full flex items-center justify-center border transition ${
                      isActive
                        ? "border-[#F46049] bg-[#F46049]/20 text-white shadow-glow"
                        : isDone
                        ? "border-emerald-400/50 bg-emerald-500/15 text-emerald-400"
                        : "border-slate-300 dark:border-white/15 bg-slate-100 dark:bg-[#131B2B] text-slate-400"
                    }`}
                  >
                    <Icon className="h-4 w-4" />
                  </div>
                  <span className={`mt-2 text-[11px] font-medium ${isActive ? "text-[#F46049]" : "text-slate-500 dark:text-slate-400"}`}>
                    {step.label}
                  </span>
                </div>
              );
            })}
          </div>
        </div>

        {/* Job Match Card */}
        <div className="saas-card p-6 lg:col-span-3 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-medium text-slate-500 dark:text-slate-400">
              <span className="h-6 w-6 rounded-lg bg-[#F46049]/15 text-[#F46049] flex items-center justify-center">
                <Briefcase className="h-3.5 w-3.5" />
              </span>
              Job Match
            </div>
            <div className="mt-4 font-serif text-2xl font-semibold">
              {metrics.recommended_jobs_count > 0
                ? `${metrics.recommended_jobs_count} High-fit roles`
                : `${metrics.total_jobs_discovered} Jobs cataloged`}
            </div>
          </div>
          <button onClick={() => navigate("/jobs")} className="action-pill mt-5 w-full">
            <span>View Opportunities</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>

        {/* Interview Prep Card */}
        <div className="saas-card p-6 lg:col-span-3 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-medium text-slate-500 dark:text-slate-400">
              <span className="h-6 w-6 rounded-lg bg-[#F46049]/15 text-[#F46049] flex items-center justify-center">
                <MessageSquare className="h-3.5 w-3.5" />
              </span>
              Interview Prep
            </div>
            <div className="mt-4 font-serif text-2xl font-semibold">
              {cc.mock_interviews_completed} practice rounds
            </div>
            <p className="text-xs text-slate-500 mt-1">
              {cc.mock_interviews_completed > 0
                ? `Average evaluation: ${cc.mock_interview_avg_score}%`
                : "Start your first mock interview"}
            </p>
          </div>
          <button onClick={() => navigate("/interview")} className="action-pill mt-5 w-full">
            <span>Continue Prep</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      {/* ROW 3: Resume Optimization + Learning Path + Market Adaptation */}
      <div className="grid lg:grid-cols-12 gap-5">
        <div className="saas-card p-6 lg:col-span-3 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-medium text-slate-500 dark:text-slate-400">
              <span className="h-6 w-6 rounded-lg bg-[#F46049]/15 text-[#F46049] flex items-center justify-center">
                <FileText className="h-3.5 w-3.5" />
              </span>
              Resume Optimization
            </div>
            <div className="mt-4 font-serif text-2xl font-semibold">
              {cc.latest_resume_ats !== null
                ? `ATS Score: ${cc.latest_resume_ats}/100`
                : "Upload PDF Resume"}
            </div>
          </div>
          <button onClick={() => navigate("/resume")} className="action-pill mt-5 w-full">
            <span>View My Resume</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>

        <div className="saas-card p-6 lg:col-span-3 flex flex-col justify-between">
          <div>
            <div className="flex items-center gap-2 text-xs font-medium text-slate-500 dark:text-slate-400">
              <span className="h-6 w-6 rounded-lg bg-[#F46049]/15 text-[#F46049] flex items-center justify-center">
                <BookOpen className="h-3.5 w-3.5" />
              </span>
              Learning Path
            </div>
            <div className="mt-4 font-serif text-2xl font-semibold">
              {cc.learning_modules_count > 0
                ? `${cc.learning_modules_count} skills to close`
                : "Roadmap Ready"}
            </div>
          </div>
          <button onClick={() => navigate("/skills")} className="action-pill mt-5 w-full">
            <span>Start Learning</span>
            <ArrowRight className="h-3.5 w-3.5" />
          </button>
        </div>

        <div className="saas-card p-6 lg:col-span-6 flex flex-col sm:flex-row justify-between gap-4">
          <div className="flex flex-col justify-between flex-1">
            <div>
              <div className="flex items-center gap-2 text-xs font-medium text-slate-500 dark:text-slate-400">
                <span className="h-6 w-6 rounded-lg bg-[#F46049]/15 text-[#F46049] flex items-center justify-center">
                  <Globe className="h-3.5 w-3.5" />
                </span>
                Regional Adaptation Layer
              </div>
              <div className="mt-4 font-serif text-2xl font-semibold">
                Localized market fit
              </div>
              <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">
                Targeting: {(cc.preferred_locations || []).join(", ") || "Bengaluru, Remote"}
              </p>
            </div>
            <button onClick={() => navigate("/jobs")} className="action-pill mt-5 w-fit">
              <span>View Market Insights</span>
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>

          <div className="sm:w-52 rounded-xl border border-slate-200 dark:border-white/[0.06] bg-slate-100/70 dark:bg-[#0B101B] p-4 flex flex-col justify-between">
            <div className="text-[11px] font-semibold text-slate-500 uppercase">Active Hubs</div>
            <div className="space-y-1.5 my-2">
              {((cc.preferred_locations || []).length ? cc.preferred_locations : ["Bengaluru", "Remote"]).slice(0, 3).map((loc) => (
                <div key={loc} className="flex items-center gap-2 text-xs">
                  <MapPin className="h-3.5 w-3.5 text-[#F46049]" />
                  <span>{loc}</span>
                </div>
              ))}
            </div>
            <div className="text-[11px] text-emerald-400">
              {metrics.upcoming_interviews} upcoming interview(s)
            </div>
          </div>
        </div>
      </div>

      {/* ROW 4: Readiness Breakdown Chart + Daily Recommendations */}
      <div className="grid lg:grid-cols-3 gap-5">
        <div className="saas-card p-6 lg:col-span-2">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h2 className="font-serif text-xl font-semibold">Readiness Factor Breakdown</h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Weighted score across skills, resume ATS, mock interviews, portfolio & matches
              </p>
            </div>
          </div>
          <div className="h-56 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={breakdownEntries} margin={{ top: 8, right: 16, left: -12, bottom: 4 }}>
                <CartesianGrid strokeDasharray="3 3" strokeOpacity={0.12} />
                <XAxis dataKey="name" tick={{ fontSize: 11 }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: "#0F1624",
                    borderColor: "rgba(255,255,255,0.12)",
                    borderRadius: "12px",
                    fontSize: "12px",
                    color: "#f8fafc",
                  }}
                />
                <Bar dataKey="score" fill="#F46049" radius={[8, 8, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
          <div className="mt-3 flex items-start gap-2 rounded-xl bg-slate-100/80 dark:bg-[#0B101B] p-3 text-xs text-slate-500 dark:text-slate-400">
            <Info className="h-4 w-4 text-[#F46049] shrink-0 mt-0.5" />
            <span>{placement_readiness.disclaimer}</span>
          </div>
        </div>

        <div className="saas-card p-6 flex flex-col">
          <div className="flex items-center gap-2 mb-4">
            <Sparkles className="h-5 w-5 text-[#F46049]" />
            <h2 className="font-serif text-xl font-semibold">AI Daily Actions</h2>
          </div>
          <div className="space-y-3 flex-1">
            {daily_recommendations.map((rec, idx) => (
              <button
                key={idx}
                onClick={() => navigate(rec.action_url)}
                className="w-full text-left rounded-xl border border-slate-200 dark:border-white/[0.08] p-3.5 hover:border-[#F46049]/50 hover:bg-[#F46049]/5 transition group"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="text-sm font-semibold group-hover:text-[#F46049] transition">{rec.title}</span>
                  <ArrowUpRight className="h-4 w-4 text-slate-400 group-hover:text-[#F46049]" />
                </div>
                <p className="mt-1 text-xs text-slate-500 dark:text-slate-400 leading-relaxed">{rec.detail}</p>
              </button>
            ))}
          </div>
        </div>
      </div>

      {/* ROW 5: Top Matches & Traceable Agent Logs */}
      <div className="grid lg:grid-cols-2 gap-5">
        <div className="saas-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-serif text-xl font-semibold">Top Matched Jobs</h2>
            <Link to="/jobs" className="text-xs font-semibold text-[#F46049] hover:underline">
              Explore all
            </Link>
          </div>
          {top_matches.length === 0 ? (
            <div className="text-sm text-slate-500 py-6 text-center">
              No scored jobs yet.{" "}
              <Link to="/jobs" className="text-[#F46049] underline">
                Search jobs
              </Link>{" "}
              to compute compatibility.
            </div>
          ) : (
            <div className="space-y-3">
              {top_matches.map((m) => (
                <div
                  key={m.job_id}
                  onClick={() => navigate(`/job-analysis/${m.job_id}`)}
                  className="cursor-pointer rounded-xl border border-slate-200 dark:border-white/[0.08] p-3.5 hover:border-[#F46049]/40 transition flex items-center justify-between gap-3"
                >
                  <div className="min-w-0">
                    <div className="font-semibold text-sm truncate">{m.title}</div>
                    <div className="text-xs text-slate-500 dark:text-slate-400 truncate">
                      {m.company} • {m.location} • {m.job_type}
                    </div>
                  </div>
                  <ScoreBadge score={m.compatibility_score} />
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="saas-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-serif text-xl font-semibold">Multi-Agent Execution Trace</h2>
            <Link to="/chatbot" className="text-xs font-semibold text-[#F46049] hover:underline">
              Open Chatbot
            </Link>
          </div>
          {recent_activities.length === 0 ? (
            <div className="text-sm text-slate-500 py-6 text-center">
              Agent logs appear here whenever agents analyze jobs, resumes, or workflows.
            </div>
          ) : (
            <div className="space-y-2.5">
              {recent_activities.map((log) => (
                <div key={log.id} className="flex items-center justify-between gap-3 rounded-xl bg-slate-100/70 dark:bg-[#0B101B] px-3.5 py-2.5 text-xs">
                  <div className="flex items-center gap-2.5 min-w-0">
                    <CheckCircle2 className="h-4 w-4 text-emerald-400 shrink-0" />
                    <div className="min-w-0 truncate">
                      <span className="font-semibold text-slate-800 dark:text-slate-200">{log.agent_name}</span>
                      <span className="text-slate-500"> — {log.action.replace(/_/g, " ")}</span>
                    </div>
                  </div>
                  <span className="text-[11px] text-slate-400 shrink-0">{log.duration_ms}ms</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
