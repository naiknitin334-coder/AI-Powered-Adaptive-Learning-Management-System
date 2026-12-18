import { useEffect, useState } from "react";
import { Activity, Bot, Play, Send, Sparkles, User } from "lucide-react";
import { api } from "../api/client";
import { Badge, PageHeader } from "../components/ui/Primitives";
import { useToast } from "../context/ToastContext";

const QUICK_PROMPTS = [
  "Which jobs are suitable for me?",
  "Why am I not matching this job?",
  "What skills should I learn?",
  "How can I improve my resume?",
  "Prepare me for a technical interview.",
  "What should I do this week to improve placement readiness?",
];

interface ChatMsg {
  role: "assistant" | "user";
  content: string;
  agents?: string[];
  mode?: string;
}

export default function ChatbotPage() {
  const [messages, setMessages] = useState<ChatMsg[]>([
    {
      role: "assistant",
      content:
        "Hi! I am your SmartHire AI Career Assistant connected to all 8 specialized agents and your live student profile. Ask me anything or launch an autonomous workflow on the right.",
      agents: ["CentralOrchestrator"],
    },
  ]);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);

  const [wfQuery, setWfQuery] = useState("AI/ML Intern");
  const [wfRunning, setWfRunning] = useState(false);
  const [wfResult, setWfResult] = useState<any>(null);
  const [logs, setLogs] = useState<any[]>([]);

  const { showToast } = useToast();

  const loadLogs = () => {
    api.get<{ logs: any[] }>("/agents/logs?limit=15").then((d) => setLogs(d.logs || [])).catch(() => {});
  };

  useEffect(() => {
    loadLogs();
  }, []);

  const sendMessage = async (textOverride: string | null = null) => {
    const text = (textOverride ?? input).trim();
    if (!text) return;
    if (!textOverride) setInput("");

    const nextHist: ChatMsg[] = [...messages, { role: "user", content: text }];
    setMessages(nextHist);
    setSending(true);
    try {
      const res = await api.post<{ reply: string; agents_consulted: string[]; mode: string }>("/chatbot/ask", {
        message: text,
        history: nextHist.slice(-6).map((m) => ({ role: m.role, content: m.content })),
      });
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: res.reply, agents: res.agents_consulted, mode: res.mode },
      ]);
      loadLogs();
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setSending(false);
    }
  };

  const runWorkflow = async (workflow_type: "find_internships" | "prepare_interview" | "full_career_audit") => {
    setWfRunning(true);
    try {
      const res = await api.post<any>("/agents/workflow", { workflow_type, query: wfQuery });
      setWfResult(res);
      showToast(res.summary_report, "success");
      loadLogs();
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setWfRunning(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="AI Career Chatbot & Multi-Agent Workflows"
        subtitle="Converse with context-aware placement agents or trigger multi-step autonomous career pipelines."
      />

      <div className="grid lg:grid-cols-3 gap-6">
        <div className="saas-card lg:col-span-2 flex flex-col h-[620px]">
          <div className="p-4 border-b border-slate-200 dark:border-white/10 flex flex-wrap gap-1.5">
            {QUICK_PROMPTS.map((qp) => (
              <button
                key={qp}
                onClick={() => sendMessage(qp)}
                className="text-[11px] rounded-full border border-slate-200 dark:border-white/10 px-3 py-1 hover:border-[#F46049] hover:text-[#F46049] transition"
              >
                {qp}
              </button>
            ))}
          </div>

          <div className="flex-1 overflow-y-auto p-5 space-y-4">
            {messages.map((m, idx) => (
              <div key={idx} className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                {m.role === "assistant" && (
                  <div className="h-8 w-8 rounded-xl bg-[#F46049] text-white flex items-center justify-center shrink-0">
                    <Bot className="h-4 w-4" />
                  </div>
                )}
                <div
                  className={`max-w-[82%] rounded-2xl px-4 py-3 text-sm whitespace-pre-wrap leading-relaxed ${
                    m.role === "user"
                      ? "bg-[#F46049] text-white"
                      : "bg-slate-100 dark:bg-[#0B101B] border border-slate-200 dark:border-white/10 text-slate-800 dark:text-slate-100"
                  }`}
                >
                  {m.content}
                  {m.agents && (
                    <div className="mt-2 pt-2 border-t border-slate-200/50 dark:border-white/10 flex flex-wrap gap-1">
                      {m.agents.map((a) => (
                        <Badge key={a} variant="coral">{a}</Badge>
                      ))}
                    </div>
                  )}
                </div>
                {m.role === "user" && (
                  <div className="h-8 w-8 rounded-xl bg-slate-200 dark:bg-[#141D2F] flex items-center justify-center shrink-0">
                    <User className="h-4 w-4" />
                  </div>
                )}
              </div>
            ))}
            {sending && (
              <div className="text-xs text-slate-400 animate-pulse">Orchestrator consulting specialized agents...</div>
            )}
          </div>

          <form
            onSubmit={(e) => {
              e.preventDefault();
              sendMessage();
            }}
            className="p-4 border-t border-slate-200 dark:border-white/10 flex gap-2"
          >
            <input
              className="saas-input flex-1"
              placeholder="Ask about jobs, skill gaps, resume improvements, or interview prep..."
              value={input}
              onChange={(e) => setInput(e.target.value)}
            />
            <button type="submit" disabled={sending} className="btn-primary">
              <Send className="h-4 w-4" />
            </button>
          </form>
        </div>

        <div className="space-y-6">
          <div className="saas-card p-5 space-y-3">
            <div className="flex items-center gap-2 font-serif font-semibold text-lg">
              <Sparkles className="h-4 w-4 text-[#F46049]" /> Autonomous Workflows
            </div>
            <input
              className="saas-input text-xs"
              value={wfQuery}
              onChange={(e) => setWfQuery(e.target.value)}
              placeholder="Target query (e.g. AI/ML Intern)"
            />
            <div className="space-y-2">
              <button onClick={() => runWorkflow("find_internships")} disabled={wfRunning} className="btn-primary w-full text-xs">
                <Play className="h-3.5 w-3.5" /> Find Suitable Internships
              </button>
              <button onClick={() => runWorkflow("prepare_interview")} disabled={wfRunning} className="btn-secondary w-full text-xs">
                <Play className="h-3.5 w-3.5" /> Prepare Me for Interview
              </button>
              <button onClick={() => runWorkflow("full_career_audit")} disabled={wfRunning} className="btn-secondary w-full text-xs">
                <Play className="h-3.5 w-3.5" /> Run Full Career Audit
              </button>
            </div>

            {wfResult && (
              <div className="mt-3 rounded-xl bg-slate-100/80 dark:bg-[#0B101B] p-3 text-xs space-y-2">
                <div className="font-semibold text-[#F46049]">{wfResult.summary_report}</div>
                {(wfResult.steps || []).map((st: any, i: number) => (
                  <div key={i} className="border-l-2 border-[#F46049] pl-2">
                    <div className="font-semibold">{st.agent}</div>
                    <div className="text-slate-500">{st.detail}</div>
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="saas-card p-5 space-y-3">
            <div className="flex items-center gap-2 font-serif font-semibold text-lg">
              <Activity className="h-4 w-4 text-[#F46049]" /> Agent Execution Logs
            </div>
            <div className="space-y-2 max-h-60 overflow-y-auto">
              {logs.map((l) => (
                <div key={l.id} className="rounded-lg bg-slate-100/70 dark:bg-[#0B101B] px-3 py-2 text-[11px] flex justify-between gap-2">
                  <div className="truncate">
                    <span className="font-semibold">{l.agent_name}</span> • {l.action}
                  </div>
                  <span className="text-slate-400 shrink-0">{l.duration_ms}ms</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
