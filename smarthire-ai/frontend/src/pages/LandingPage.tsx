import { Link } from "react-router-dom";
import {
  ArrowRight,
  Bot,
  Briefcase,
  CheckCircle2,
  Cpu,
  FileSearch,
  Hexagon,
  Kanban,
  Layers,
  MessageSquareCode,
  Moon,
  ShieldCheck,
  Sun,
  Target,
} from "lucide-react";
import { useTheme } from "../context/ThemeContext";
import { useAuth } from "../context/AuthContext";

const AGENTS = [
  { name: "1. Career Profile Agent", desc: "Builds a structured career profile & recommends paths." },
  { name: "2. Intelligent Job Search Agent", desc: "Queries Adzuna/JSearch/Demo APIs, deduplicates & ranks." },
  { name: "3. JD Analysis Agent", desc: "Extracts required skills, tools, qualifications & summaries." },
  { name: "4. AI Skill Matching Agent", desc: "Computes transparent 0–100 compatibility & gap scores." },
  { name: "5. Resume Intelligence Agent", desc: "Parses PDFs, audits ATS score & exports tailored PDFs." },
  { name: "6. AI Interview Prep Agent", desc: "Generates role-specific Tech/HR questions & evaluates answers." },
  { name: "7. Application Tracker Agent", desc: "Tracks Kanban statuses, interviews & upcoming deadlines." },
  { name: "8. Career Advisor Agent", desc: "Generates 30/60/90-day plans & Placement Readiness scores." },
];

export default function LandingPage() {
  const { theme, toggleTheme } = useTheme();
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-[#F7F4EF] dark:bg-[#070B14] text-slate-900 dark:text-slate-100">
      {/* Header */}
      <header className="sticky top-0 z-40 glass-panel border-b border-slate-200/70 dark:border-white/[0.07]">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 h-16 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-xl bg-gradient-to-br from-[#F46049] to-[#FB856B] flex items-center justify-center text-white shadow-glow">
              <Hexagon className="h-5 w-5" />
            </div>
            <span className="font-semibold text-lg tracking-tight">
              SmartHire<span className="text-[#F46049]">.AI</span>
            </span>
          </div>
          <div className="flex items-center gap-3">
            <button
              onClick={toggleTheme}
              className="p-2 rounded-xl border border-slate-200 dark:border-white/10 hover:bg-slate-100 dark:hover:bg-white/5"
              aria-label="Toggle theme"
            >
              {theme === "dark" ? <Sun className="h-4 w-4 text-amber-400" /> : <Moon className="h-4 w-4" />}
            </button>
            {user ? (
              <Link to="/dashboard" className="btn-primary">
                Open Command Center <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link to="/auth" className="btn-secondary">
                  Sign In
                </Link>
                <Link to="/auth?mode=register" className="btn-primary">
                  Get Started <ArrowRight className="h-4 w-4" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Split Editorial Hero matching screenshot */}
      <section className="relative overflow-hidden pt-12 pb-20 px-4 sm:px-6">
        <div className="absolute inset-0 pointer-events-none">
          <div className="absolute top-10 -left-24 w-[480px] h-[480px] rounded-full bg-[#F46049]/15 blur-[140px]" />
          <div className="absolute -top-24 right-0 w-[420px] h-[420px] rounded-full bg-[#F46049]/10 blur-[140px]" />
        </div>

        <div className="relative max-w-7xl mx-auto grid lg:grid-cols-12 gap-10 items-center">
          <div className="lg:col-span-5 space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-[#F46049]/30 bg-[#F46049]/10 px-3.5 py-1 text-xs font-semibold text-[#F46049]">
              <Cpu className="h-3.5 w-3.5" />
              AI-Powered • 8-Agent System
            </div>

            <h1 className="font-serif text-4xl sm:text-6xl font-medium tracking-tight leading-[1.08]">
              <span className="text-[#F46049] block text-2xl sm:text-3xl font-sans font-semibold mb-2">
                AI-Powered
              </span>
              Career Clarity.
              <br />
              Smarter Moves.
              <br />
              Stronger Futures.
            </h1>

            <p className="text-base text-slate-600 dark:text-slate-300 leading-relaxed max-w-md">
              Real-time intelligence. Personalized guidance. Better placement outcomes — powered by 8 autonomous career agents.
            </p>

            <div className="flex flex-wrap gap-3">
              <Link to={user ? "/dashboard" : "/auth?mode=register"} className="btn-primary px-6 py-3">
                Launch Command Center <ArrowRight className="h-4 w-4" />
              </Link>
              <a href="#architecture" className="btn-secondary px-5 py-3">
                Explore Agents
              </a>
            </div>
          </div>

          {/* Live Aesthetic Preview Card */}
          <div className="lg:col-span-7">
            <div className="rounded-3xl border border-slate-200 dark:border-white/10 bg-[#0B101B] text-slate-100 p-6 shadow-2xl">
              <div className="flex items-center justify-between border-b border-white/[0.07] pb-4 mb-5">
                <div className="flex items-center gap-2 text-xs font-semibold">
                  <span className="h-2.5 w-2.5 rounded-full bg-[#F46049]" />
                  <span>SmartHire.AI</span>
                </div>
                <span className="rounded-full border border-white/10 bg-white/[0.04] px-3 py-1 text-[11px] text-slate-300">
                  Career Intelligence Command Center
                </span>
              </div>

              <div className="grid sm:grid-cols-3 gap-4">
                <div className="cream-highlight-card p-4 flex flex-col justify-between">
                  <div className="text-xs font-medium text-slate-600">Career Goal</div>
                  <div className="font-serif text-xl font-semibold mt-2">AI / Full-Stack Engineer</div>
                  <div className="mt-4 inline-flex items-center gap-1.5 rounded-lg border border-black/15 px-2.5 py-1 text-[11px] font-medium w-fit">
                    Target Role
                  </div>
                </div>

                <div className="rounded-2xl border border-white/10 bg-[#111929] p-4 flex flex-col items-center justify-center">
                  <div className="text-[11px] text-slate-400 mb-2">Placement Readiness</div>
                  <div className="h-24 w-24 rounded-full border-[7px] border-[#F46049] flex flex-col items-center justify-center shadow-glow">
                    <span className="text-2xl font-bold">87%</span>
                    <span className="text-[10px] text-[#FB8D7D]">Strong Match</span>
                  </div>
                </div>

                <div className="rounded-2xl border border-white/10 bg-[#111929] p-4 space-y-2.5">
                  <div className="text-xs font-semibold">Skill Gap Map</div>
                  {[
                    { name: "Python & APIs", pct: 86, c: "bg-emerald-400" },
                    { name: "React & TS", pct: 74, c: "bg-emerald-400" },
                    { name: "System Design", pct: 58, c: "bg-amber-400" },
                    { name: "GenAI / RAG", pct: 45, c: "bg-[#F46049]" },
                  ].map((s) => (
                    <div key={s.name} className="space-y-1">
                      <div className="flex justify-between text-[10px] text-slate-300">
                        <span>{s.name}</span>
                        <span>{s.pct}%</span>
                      </div>
                      <div className="h-1.5 rounded-full bg-white/10 overflow-hidden">
                        <div className="h-full rounded-full bg-gradient-to-r from-[#F46049] to-[#FB856B]" style={{ width: `${s.pct}%` }} />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 pb-16">
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {[
            { icon: Briefcase, title: "Transparent Job Compatibility", desc: "0–100 scoring across skills (50%), education (15%), experience (15%), interests (10%), and location (10%)." },
            { icon: FileSearch, title: "Real PDF Resume Intelligence", desc: "PyMuPDF text extraction, ATS keyword audit, non-fabricated tailoring, and instant PDF resume export." },
            { icon: Target, title: "Automated Skill Gap & Roadmap", desc: "Pinpoints exact missing skills with learning resources and builds 30/60/90-day career roadmaps." },
            { icon: MessageSquareCode, title: "Interactive Mock Interviews", desc: "Role-tailored Technical & HR questions with scored evaluations, weak-area detection, and model answers." },
            { icon: Kanban, title: "Kanban Tracker & Reminders", desc: "Manage Saved, Applied, Assessment, Interview, Selected & Rejected stages with .ics calendar export." },
            { icon: ShieldCheck, title: "Human-in-the-Loop Safety", desc: "Never fabricates credentials and always requires explicit confirmation before external submissions or emails." },
          ].map(({ icon: Icon, title, desc }) => (
            <div key={title} className="saas-card p-6">
              <div className="h-10 w-10 rounded-xl bg-[#F46049]/15 text-[#F46049] flex items-center justify-center mb-4">
                <Icon className="h-5 w-5" />
              </div>
              <h3 className="font-semibold text-base">{title}</h3>
              <p className="mt-2 text-sm text-slate-600 dark:text-slate-400 leading-relaxed">{desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* Multi-Agent Architecture */}
      <section id="architecture" className="max-w-7xl mx-auto px-4 sm:px-6 pb-24">
        <div className="saas-card p-8 sm:p-10">
          <div className="text-center max-w-2xl mx-auto mb-10">
            <div className="inline-flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-[#F46049] mb-2">
              <Layers className="h-4 w-4" /> Central Orchestrator + 8 Agents
            </div>
            <h2 className="font-serif text-3xl sm:text-4xl font-semibold">How the Multi-Agent System Works</h2>
            <p className="mt-2 text-sm text-slate-600 dark:text-slate-400">
              Every autonomous workflow and chatbot query routes through the Central Orchestrator, logging traceable agent execution steps.
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4">
            {AGENTS.map((a) => (
              <div key={a.name} className="rounded-xl border border-slate-200 dark:border-white/[0.08] bg-slate-50/70 dark:bg-[#0B101B] p-4">
                <div className="flex items-center gap-2 text-sm font-semibold text-[#F46049]">
                  <Bot className="h-4 w-4 shrink-0" />
                  <span>{a.name}</span>
                </div>
                <p className="mt-1.5 text-xs text-slate-600 dark:text-slate-400 leading-relaxed">{a.desc}</p>
              </div>
            ))}
          </div>
          <div className="mt-8 flex flex-wrap items-center justify-center gap-6 text-xs text-slate-500 dark:text-slate-400">
            <span className="flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Google Gemini API Ready</span>
            <span className="flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Adzuna & JSearch Adapters</span>
            <span className="flex items-center gap-1.5"><CheckCircle2 className="h-4 w-4 text-emerald-400" /> Transparent Demo Fallback</span>
          </div>
        </div>
      </section>
    </div>
  );
}
