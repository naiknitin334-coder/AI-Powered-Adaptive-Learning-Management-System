import { FormEvent, useEffect, useState } from "react";
import { CalendarPlus, ExternalLink, Kanban, Plus, Trash2 } from "lucide-react";
import { api } from "../api/client";
import { Badge, ConfirmModal, PageHeader, SkeletonCard } from "../components/ui/Primitives";
import { useToast } from "../context/ToastContext";

const STAGES = ["Saved", "Applied", "Assessment", "Interview", "Selected", "Rejected"] as const;

export default function TrackerPage() {
  const [apps, setApps] = useState<any[]>([]);
  const [report, setReport] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [showAdd, setShowAdd] = useState(false);
  const [form, setForm] = useState({ company_name: "", role_title: "", location: "", apply_url: "", status: "Saved", deadline_date: "", notes: "" });
  const [ivModalApp, setIvModalApp] = useState<any>(null);
  const [ivForm, setIvForm] = useState({ round_name: "Technical Round 1", interview_type: "Technical", scheduled_at: "", meeting_link: "" });
  const [confirmApplied, setConfirmApplied] = useState<{ app: any; nextStatus: string } | null>(null);

  const { showToast } = useToast();

  const loadTracker = () => {
    setLoading(true);
    Promise.all([api.get<{ applications: any[] }>("/applications"), api.get<any>("/applications/report")])
      .then(([appRes, repRes]) => {
        setApps(appRes.applications || []);
        setReport(repRes);
      })
      .catch((e) => showToast(e.message, "error"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadTracker();
  }, []);

  const handleCreate = async (e: FormEvent) => {
    e.preventDefault();
    try {
      await api.post("/applications", {
        ...form,
        deadline_date: form.deadline_date ? new Date(form.deadline_date).toISOString() : null,
        confirmed: form.status === "Applied",
      });
      setShowAdd(false);
      setForm({ company_name: "", role_title: "", location: "", apply_url: "", status: "Saved", deadline_date: "", notes: "" });
      showToast("Application added to tracker!", "success");
      loadTracker();
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const handleStatusChange = async (app: any, nextStatus: string, confirmed = false) => {
    if (nextStatus === "Applied" && app.status === "Saved" && !confirmed) {
      setConfirmApplied({ app, nextStatus });
      return;
    }
    try {
      await api.patch(`/applications/${app.id}`, { status: nextStatus, confirmed });
      showToast(`Moved ${app.company_name} to ${nextStatus}`, "success");
      loadTracker();
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await api.delete(`/applications/${id}`);
      showToast("Removed from tracker.", "info");
      loadTracker();
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const handleScheduleInterview = async (e: FormEvent) => {
    e.preventDefault();
    if (!ivModalApp || !ivForm.scheduled_at) return;
    try {
      await api.post("/applications/interviews", {
        application_id: ivModalApp.id,
        round_name: ivForm.round_name,
        interview_type: ivForm.interview_type,
        scheduled_at: new Date(ivForm.scheduled_at).toISOString(),
        meeting_link: ivForm.meeting_link,
      });
      setIvModalApp(null);
      setIvForm({ round_name: "Technical Round 1", interview_type: "Technical", scheduled_at: "", meeting_link: "" });
      showToast("Interview scheduled & added to Calendar!", "success");
      loadTracker();
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  if (loading) return <SkeletonCard rows={6} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Application Tracker (Kanban)"
        subtitle="Manage every job from Saved to Selected, schedule interview rounds, and monitor conversion metrics."
        actions={
          <button onClick={() => setShowAdd(true)} className="btn-primary">
            <Plus className="h-4 w-4" /> Add Application
          </button>
        }
      />

      {report && (
        <div className="saas-card p-4 flex flex-wrap items-center justify-between gap-4 text-xs">
          <div className="flex items-center gap-2">
            <Kanban className="h-4 w-4 text-[#F46049]" />
            <span>{report.summary}</span>
          </div>
          <div className="flex gap-3">
            <Badge variant="coral">Submitted: {report.total_submitted}</Badge>
            <Badge variant="emerald">Conversion: {report.conversion_rate}%</Badge>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {STAGES.map((stage) => {
          const items = apps.filter((a) => a.status === stage);
          return (
            <div key={stage} className="saas-card p-4 flex flex-col min-h-[260px]">
              <div className="flex items-center justify-between mb-3 pb-2 border-b border-slate-200 dark:border-white/10">
                <span className="font-serif font-semibold text-base">{stage}</span>
                <Badge>{items.length}</Badge>
              </div>
              <div className="space-y-3 flex-1">
                {items.length === 0 ? (
                  <div className="text-xs text-slate-400 text-center py-8">No applications in {stage}</div>
                ) : (
                  items.map((app) => (
                    <div key={app.id} className="rounded-xl border border-slate-200 dark:border-white/10 bg-slate-50/70 dark:bg-[#0B101B] p-3.5 space-y-2">
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="font-semibold text-sm truncate">{app.role_title}</div>
                          <div className="text-xs text-slate-500">{app.company_name} • {app.location || "Remote"}</div>
                        </div>
                        <button onClick={() => handleDelete(app.id)} className="text-slate-400 hover:text-rose-500">
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>

                      {app.interviews?.length > 0 && (
                        <div className="text-[11px] text-[#F46049] font-medium">
                          Next: {app.interviews[0].round_name} ({new Date(app.interviews[0].scheduled_at).toLocaleDateString()})
                        </div>
                      )}

                      <div className="flex items-center gap-2 pt-1">
                        <select
                          className="saas-input py-1.5 text-xs flex-1"
                          value={app.status}
                          onChange={(e) => handleStatusChange(app, e.target.value)}
                        >
                          {STAGES.map((s) => (
                            <option key={s} value={s}>{s}</option>
                          ))}
                        </select>
                        <button
                          onClick={() => setIvModalApp(app)}
                          className="p-2 rounded-lg border border-slate-200 dark:border-white/10 hover:bg-[#F46049]/10 text-[#F46049]"
                          title="Schedule interview"
                        >
                          <CalendarPlus className="h-3.5 w-3.5" />
                        </button>
                        {app.apply_url && (
                          <a href={app.apply_url} target="_blank" rel="noreferrer" className="p-2 rounded-lg border border-slate-200 dark:border-white/10 text-slate-400 hover:text-[#F46049]">
                            <ExternalLink className="h-3.5 w-3.5" />
                          </a>
                        )}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          );
        })}
      </div>

      {showAdd && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 backdrop-blur-sm p-4">
          <form onSubmit={handleCreate} className="saas-card max-w-md w-full p-6 space-y-3 shadow-2xl">
            <h3 className="font-serif text-xl font-semibold">Add Job Application</h3>
            <input required className="saas-input" placeholder="Company Name" value={form.company_name} onChange={(e) => setForm({ ...form, company_name: e.target.value })} />
            <input required className="saas-input" placeholder="Role Title" value={form.role_title} onChange={(e) => setForm({ ...form, role_title: e.target.value })} />
            <input className="saas-input" placeholder="Location" value={form.location} onChange={(e) => setForm({ ...form, location: e.target.value })} />
            <input className="saas-input" placeholder="Original Apply URL" value={form.apply_url} onChange={(e) => setForm({ ...form, apply_url: e.target.value })} />
            <div className="grid grid-cols-2 gap-2">
              <select className="saas-input" value={form.status} onChange={(e) => setForm({ ...form, status: e.target.value })}>
                {STAGES.map((s) => <option key={s} value={s}>{s}</option>)}
              </select>
              <input type="date" className="saas-input" value={form.deadline_date} onChange={(e) => setForm({ ...form, deadline_date: e.target.value })} />
            </div>
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setShowAdd(false)} className="btn-secondary">Cancel</button>
              <button type="submit" className="btn-primary">Save Application</button>
            </div>
          </form>
        </div>
      )}

      {ivModalApp && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/65 backdrop-blur-sm p-4">
          <form onSubmit={handleScheduleInterview} className="saas-card max-w-md w-full p-6 space-y-3 shadow-2xl">
            <h3 className="font-serif text-xl font-semibold">Schedule Interview — {ivModalApp.company_name}</h3>
            <input required className="saas-input" placeholder="Round Name" value={ivForm.round_name} onChange={(e) => setIvForm({ ...ivForm, round_name: e.target.value })} />
            <select className="saas-input" value={ivForm.interview_type} onChange={(e) => setIvForm({ ...ivForm, interview_type: e.target.value })}>
              <option value="Technical">Technical</option>
              <option value="Coding">Coding</option>
              <option value="System Design">System Design</option>
              <option value="HR">HR</option>
            </select>
            <input required type="datetime-local" className="saas-input" value={ivForm.scheduled_at} onChange={(e) => setIvForm({ ...ivForm, scheduled_at: e.target.value })} />
            <input className="saas-input" placeholder="Meeting Link (optional)" value={ivForm.meeting_link} onChange={(e) => setIvForm({ ...ivForm, meeting_link: e.target.value })} />
            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setIvModalApp(null)} className="btn-secondary">Cancel</button>
              <button type="submit" className="btn-primary">Save Interview</button>
            </div>
          </form>
        </div>
      )}

      <ConfirmModal
        open={Boolean(confirmApplied)}
        title="Confirm External Application Submission"
        message={`Have you officially submitted your application to ${confirmApplied?.app?.company_name} for ${confirmApplied?.app?.role_title}? SmartHire AI requires confirmation before logging an external submission.`}
        confirmLabel="Yes, Mark Applied"
        onCancel={() => setConfirmApplied(null)}
        onConfirm={() => {
          if (!confirmApplied) return;
          const { app, nextStatus } = confirmApplied;
          setConfirmApplied(null);
          handleStatusChange(app, nextStatus, true);
        }}
      />
    </div>
  );
}
