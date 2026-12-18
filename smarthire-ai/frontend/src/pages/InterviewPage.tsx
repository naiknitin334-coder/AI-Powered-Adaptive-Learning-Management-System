import { FormEvent, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Award, CheckCircle2, Eye, MessageSquareCode, Send, Sparkles } from "lucide-react";
import { api } from "../api/client";
import { Badge, EmptyState, PageHeader, SkeletonCard } from "../components/ui/Primitives";
import { useToast } from "../context/ToastContext";

export default function InterviewPage() {
  const [params] = useSearchParams();
  const initialJobId = params.get("jobId") || "";

  const [jobs, setJobs] = useState<any[]>([]);
  const [selectedJobId, setSelectedJobId] = useState(initialJobId);
  const [roleTitle, setRoleTitle] = useState("Software / AI Engineer");
  const [qType, setQType] = useState("Mixed");
  const [difficulty, setDifficulty] = useState("Medium");

  const [questions, setQuestions] = useState<any[]>([]);
  const [stats, setStats] = useState<{ total_answered: number; average_score: number; common_weak_areas: string[] }>({
    total_answered: 0,
    average_score: 0,
    common_weak_areas: [],
  });
  const [activeQ, setActiveQ] = useState<any>(null);
  const [answerText, setAnswerText] = useState("");
  const [evalResult, setEvalResult] = useState<any>(null);
  const [showModel, setShowModel] = useState(false);

  const [loading, setLoading] = useState(true);
  const [generating, setGenerating] = useState(false);
  const [evaluating, setEvaluating] = useState(false);

  const { showToast } = useToast();

  const loadQuestions = () => {
    api
      .get<any>("/interview/questions")
      .then((res) => {
        const list = res.questions || [];
        setQuestions(list);
        setStats(res.stats || { total_answered: 0, average_score: 0, common_weak_areas: [] });
        if (list.length && !activeQ) {
          setActiveQ(list[0]);
          setEvalResult(list[0].latest_evaluation || null);
        }
      })
      .catch((e) => showToast(e.message, "error"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    api.get<{ jobs: any[] }>("/jobs/recommendations").then((r) => setJobs(r.jobs || [])).catch(() => {});
    loadQuestions();
  }, []);

  const handleGenerate = async () => {
    setGenerating(true);
    try {
      const res = await api.post<{ questions: any[] }>("/interview/generate", {
        job_id: selectedJobId ? Number(selectedJobId) : null,
        role_title: roleTitle,
        question_type: qType,
        difficulty,
        count: 5,
      });
      showToast(`Generated ${res.questions.length} interview questions!`, "success");
      loadQuestions();
      if (res.questions?.length) {
        setActiveQ(res.questions[0]);
        setEvalResult(null);
        setAnswerText("");
        setShowModel(false);
      }
    } catch (e: any) {
      showToast(e.message, "error");
    } finally {
      setGenerating(false);
    }
  };

  const handleEvaluate = async (e: FormEvent) => {
    e.preventDefault();
    if (!activeQ) return;
    setEvaluating(true);
    try {
      const res = await api.post<{ evaluation: any }>("/interview/evaluate", {
        question_id: activeQ.id,
        user_answer: answerText,
      });
      setEvalResult(res.evaluation);
      showToast(`Evaluated! Score: ${res.evaluation.score}/100`, "success");
      loadQuestions();
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setEvaluating(false);
    }
  };

  if (loading) return <SkeletonCard rows={6} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Interview Preparation & Mock Simulator"
        subtitle="Generate job-specific Technical & HR questions, practice answers, and receive scored feedback."
      />

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="saas-card p-5 space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold">
            <Award className="h-4 w-4 text-[#F46049]" /> Mock Interview Analytics
          </div>
          <div className="grid grid-cols-2 gap-3">
            <div className="rounded-xl bg-slate-100 dark:bg-[#0B101B] p-3">
              <div className="text-xs text-slate-500">Answered</div>
              <div className="font-serif text-2xl font-bold">{stats.total_answered}</div>
            </div>
            <div className="rounded-xl bg-slate-100 dark:bg-[#0B101B] p-3">
              <div className="text-xs text-slate-500">Avg Score</div>
              <div className="font-serif text-2xl font-bold text-[#F46049]">{stats.average_score}%</div>
            </div>
          </div>
          {stats.common_weak_areas?.length > 0 && (
            <div className="text-xs text-slate-500">
              <strong>Focus Areas:</strong> {stats.common_weak_areas.slice(0, 3).join("; ")}
            </div>
          )}
        </div>

        <div className="saas-card p-5 lg:col-span-2 grid sm:grid-cols-2 lg:grid-cols-4 gap-3 items-end">
          <div className="sm:col-span-2">
            <label className="text-xs font-medium text-slate-500">Target Job (Optional)</label>
            <select className="saas-input mt-1" value={selectedJobId} onChange={(e) => setSelectedJobId(e.target.value)}>
              <option value="">Custom Role Title</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>{j.title} @ {j.company}</option>
              ))}
            </select>
          </div>
          <div>
            <label className="text-xs font-medium text-slate-500">Type</label>
            <select className="saas-input mt-1" value={qType} onChange={(e) => setQType(e.target.value)}>
              <option value="Mixed">Mixed (Tech + HR)</option>
              <option value="Technical">Technical Only</option>
              <option value="HR">HR / Behavioral</option>
            </select>
          </div>
          <div>
            <label className="text-xs font-medium text-slate-500">Difficulty</label>
            <select className="saas-input mt-1" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
              <option value="Easy">Easy</option>
              <option value="Medium">Medium</option>
              <option value="Hard">Hard</option>
            </select>
          </div>
          {!selectedJobId && (
            <div className="sm:col-span-2 lg:col-span-3">
              <input
                className="saas-input"
                value={roleTitle}
                onChange={(e) => setRoleTitle(e.target.value)}
                placeholder="Role title (e.g. AI/ML Intern, Backend Developer)"
              />
            </div>
          )}
          <button onClick={handleGenerate} disabled={generating} className="btn-primary sm:col-span-2 lg:col-span-1">
            <Sparkles className="h-4 w-4" /> {generating ? "Generating..." : "Generate Set"}
          </button>
        </div>
      </div>

      {questions.length === 0 ? (
        <EmptyState
          icon={MessageSquareCode}
          title="No interview questions generated yet"
          description="Select a target job or role above and click Generate Set to start a tailored mock interview."
        />
      ) : (
        <div className="grid lg:grid-cols-3 gap-6">
          <div className="saas-card p-4 space-y-2 max-h-[540px] overflow-y-auto">
            <div className="text-xs font-semibold uppercase text-slate-500 px-1">Question Queue</div>
            {questions.map((q) => (
              <button
                key={q.id}
                onClick={() => {
                  setActiveQ(q);
                  setEvalResult(q.latest_evaluation || null);
                  setAnswerText(q.latest_evaluation?.user_answer || "");
                  setShowModel(false);
                }}
                className={`w-full text-left rounded-xl border p-3 text-xs transition ${
                  activeQ?.id === q.id
                    ? "border-[#F46049] bg-[#F46049]/10"
                    : "border-slate-200 dark:border-white/10 hover:bg-slate-100/60 dark:hover:bg-white/[0.04]"
                }`}
              >
                <div className="flex items-center justify-between gap-1 mb-1">
                  <Badge variant={q.question_type === "Technical" ? "coral" : "amber"}>{q.question_type}</Badge>
                  {q.latest_evaluation && <Badge variant="emerald">{q.latest_evaluation.score}%</Badge>}
                </div>
                <div className="font-semibold line-clamp-2 text-slate-800 dark:text-slate-100">{q.question_text}</div>
                <div className="mt-1 text-[11px] text-slate-500">{q.topic} • {q.difficulty}</div>
              </button>
            ))}
          </div>

          {activeQ && (
            <div className="saas-card p-6 lg:col-span-2 space-y-5">
              <div>
                <div className="flex flex-wrap items-center gap-2 mb-2">
                  <Badge variant="coral">{activeQ.question_type}</Badge>
                  <Badge>{activeQ.topic}</Badge>
                  <Badge variant="amber">{activeQ.difficulty}</Badge>
                </div>
                <h2 className="font-serif text-xl font-semibold leading-snug">{activeQ.question_text}</h2>
              </div>

              <form onSubmit={handleEvaluate} className="space-y-3">
                <label className="text-xs font-semibold text-slate-500">Your Mock Interview Response</label>
                <textarea
                  required
                  minLength={5}
                  rows={5}
                  className="saas-input"
                  placeholder="Type your detailed answer as if speaking to an interviewer..."
                  value={answerText}
                  onChange={(e) => setAnswerText(e.target.value)}
                />
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <button type="button" onClick={() => setShowModel((s) => !s)} className="btn-secondary text-xs">
                    <Eye className="h-3.5 w-3.5" /> {showModel ? "Hide Model Answer" : "View Model Answer"}
                  </button>
                  <button type="submit" disabled={evaluating} className="btn-primary">
                    <Send className="h-4 w-4" /> {evaluating ? "Evaluating..." : "Submit & Evaluate Answer"}
                  </button>
                </div>
              </form>

              {evalResult && (
                <div className="rounded-xl border border-[#F46049]/30 bg-[#F46049]/5 p-4 space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="text-sm font-bold">Evaluation Result</span>
                    <Badge variant={evalResult.score >= 70 ? "emerald" : "amber"}>Score: {evalResult.score}/100</Badge>
                  </div>
                  <p className="text-xs text-slate-700 dark:text-slate-200">{evalResult.feedback}</p>
                  {evalResult.weak_areas?.length > 0 && (
                    <div className="text-xs text-[#F46049]">
                      <strong>Weak Areas:</strong> {evalResult.weak_areas.join(" • ")}
                    </div>
                  )}
                  {evalResult.improvement_tips?.length > 0 && (
                    <div className="space-y-1 text-xs text-slate-600 dark:text-slate-300">
                      {evalResult.improvement_tips.map((t: string, i: number) => (
                        <div key={i} className="flex items-start gap-1.5">
                          <CheckCircle2 className="h-3.5 w-3.5 text-emerald-400 shrink-0 mt-0.5" />
                          <span>{t}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}

              {showModel && (
                <div className="rounded-xl border border-slate-200 dark:border-white/10 bg-slate-100/70 dark:bg-[#0B101B] p-4 space-y-1.5 text-xs">
                  <div className="font-bold text-[#F46049]">Model Answer</div>
                  <p className="text-slate-700 dark:text-slate-200 leading-relaxed">{activeQ.model_answer}</p>
                  {activeQ.explanation && (
                    <p className="text-slate-500 pt-1"><strong>Why interviewers ask this:</strong> {activeQ.explanation}</p>
                  )}
                </div>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
