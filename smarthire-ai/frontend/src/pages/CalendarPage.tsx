import { useEffect, useState } from "react";
import { Bell, Calendar, CheckCheck, Download, Mail, Send } from "lucide-react";
import { api } from "../api/client";
import { Badge, ConfirmModal, PageHeader, SkeletonCard } from "../components/ui/Primitives";
import { useToast } from "../context/ToastContext";

export default function CalendarPage() {
  const [events, setEvents] = useState<any[]>([]);
  const [notifs, setNotifs] = useState<any[]>([]);
  const [apps, setApps] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const [emailForm, setEmailForm] = useState({ application_id: "", recipient_email: "", purpose: "follow_up" });
  const [confirmEmail, setConfirmEmail] = useState(false);
  const [draftResult, setDraftResult] = useState<any>(null);

  const { showToast } = useToast();

  const loadAll = () => {
    setLoading(true);
    Promise.all([
      api.get<{ events: any[] }>("/notifications/calendar"),
      api.get<{ notifications: any[] }>("/notifications"),
      api.get<{ applications: any[] }>("/applications"),
    ])
      .then(([calRes, nRes, aRes]) => {
        setEvents(calRes.events || []);
        setNotifs(nRes.notifications || []);
        const list = aRes.applications || [];
        setApps(list);
        if (list.length && !emailForm.application_id) {
          setEmailForm((f) => ({ ...f, application_id: String(list[0].id) }));
        }
      })
      .catch((e) => showToast(e.message, "error"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAll();
  }, []);

  const markRead = async (id: number) => {
    await api.post(`/notifications/${id}/read`, {});
    loadAll();
  };

  const markAllRead = async () => {
    await api.post("/notifications/read-all", {});
    showToast("All notifications marked as read.", "info");
    loadAll();
  };

  const downloadIcs = async (interviewId: number) => {
    try {
      const blob = await api.downloadBlob(`/notifications/calendar/ics/${interviewId}`, null, "GET");
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `interview_${interviewId}.ics`;
      a.click();
      URL.revokeObjectURL(url);
      showToast("Calendar .ics file downloaded!", "success");
    } catch (e: any) {
      showToast(e.message, "error");
    }
  };

  const handleGenerateDraft = async () => {
    setConfirmEmail(false);
    try {
      const res = await api.post("/notifications/email-draft", {
        application_id: Number(emailForm.application_id),
        recipient_email: emailForm.recipient_email,
        purpose: emailForm.purpose,
        confirmed: true,
      });
      setDraftResult(res);
      showToast("Email draft prepared safely!", "success");
    } catch (e: any) {
      showToast(e.message, "error");
    }
  };

  if (loading) return <SkeletonCard rows={6} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Calendar & Notification Center"
        subtitle="Track upcoming interviews, application deadlines, .ics calendar exports, and confirmation-gated follow-up emails."
        actions={
          <button onClick={markAllRead} className="btn-secondary">
            <CheckCheck className="h-4 w-4" /> Mark All Read
          </button>
        }
      />

      <div className="grid lg:grid-cols-2 gap-6">
        <div className="saas-card p-6 space-y-4">
          <h2 className="font-serif text-xl font-semibold flex items-center gap-2">
            <Calendar className="h-5 w-5 text-[#F46049]" /> Upcoming Interviews & Deadlines
          </h2>
          {events.length === 0 ? (
            <p className="text-sm text-slate-500 py-6 text-center">
              No scheduled interviews or deadlines yet. Add them from the Application Tracker.
            </p>
          ) : (
            <div className="space-y-3">
              {events.map((ev) => (
                <div key={ev.id} className="rounded-xl border border-slate-200 dark:border-white/10 p-3.5 flex items-center justify-between gap-3">
                  <div>
                    <div className="flex items-center gap-2">
                      <Badge variant={ev.event_type === "interview" ? "coral" : "amber"}>{ev.event_type}</Badge>
                      <span className="font-semibold text-sm">{ev.title}</span>
                    </div>
                    <div className="text-xs text-slate-500 mt-1">
                      {ev.subtitle} • {new Date(ev.date).toLocaleString()}
                    </div>
                  </div>
                  {ev.event_type === "interview" && (
                    <button onClick={() => downloadIcs(ev.raw_id)} className="btn-secondary text-xs">
                      <Download className="h-3.5 w-3.5" /> .ics
                    </button>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="saas-card p-6 space-y-4">
          <h2 className="font-serif text-xl font-semibold flex items-center gap-2">
            <Bell className="h-5 w-5 text-[#F46049]" /> Notification Center
          </h2>
          <div className="space-y-2.5 max-h-80 overflow-y-auto">
            {notifs.map((n) => (
              <div
                key={n.id}
                className={`rounded-xl border p-3.5 text-xs flex items-start justify-between gap-3 ${
                  n.is_read ? "border-slate-200/70 dark:border-white/[0.06] opacity-75" : "border-[#F46049]/40 bg-[#F46049]/5"
                }`}
              >
                <div>
                  <div className="font-semibold text-sm">{n.title}</div>
                  <p className="mt-1 text-slate-500 dark:text-slate-400">{n.message}</p>
                </div>
                {!n.is_read && (
                  <button onClick={() => markRead(n.id)} className="text-[#F46049] font-semibold shrink-0 hover:underline">
                    Read
                  </button>
                )}
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="saas-card p-6 space-y-4">
        <div className="flex items-center gap-2">
          <Mail className="h-5 w-5 text-[#F46049]" />
          <h2 className="font-serif text-xl font-semibold">Follow-Up Email Assistant (Confirmation-Gated)</h2>
        </div>
        {apps.length === 0 ? (
          <p className="text-xs text-slate-500">Add an application in the Tracker first to draft a tailored recruiter email.</p>
        ) : (
          <div className="grid sm:grid-cols-4 gap-3 items-end">
            <select className="saas-input" value={emailForm.application_id} onChange={(e) => setEmailForm({ ...emailForm, application_id: e.target.value })}>
              {apps.map((a) => <option key={a.id} value={a.id}>{a.company_name} — {a.role_title}</option>)}
            </select>
            <input
              type="email"
              className="saas-input"
              placeholder="Recruiter email (e.g. hr@company.com)"
              value={emailForm.recipient_email}
              onChange={(e) => setEmailForm({ ...emailForm, recipient_email: e.target.value })}
            />
            <select className="saas-input" value={emailForm.purpose} onChange={(e) => setEmailForm({ ...emailForm, purpose: e.target.value })}>
              <option value="follow_up">Application Follow-up</option>
              <option value="thank_you">Post-Interview Thank You</option>
              <option value="application_cover">Cover Email Draft</option>
            </select>
            <button
              onClick={() => setConfirmEmail(true)}
              disabled={!emailForm.recipient_email}
              className="btn-primary"
            >
              <Send className="h-4 w-4" /> Prepare Draft
            </button>
          </div>
        )}

        {draftResult && (
          <div className="rounded-xl border border-slate-200 dark:border-white/10 bg-slate-100/70 dark:bg-[#0B101B] p-4 space-y-2 text-xs">
            <div><strong>To:</strong> {draftResult.to}</div>
            <div><strong>Subject:</strong> {draftResult.subject}</div>
            <pre className="whitespace-pre-wrap font-sans text-slate-700 dark:text-slate-200 pt-2 border-t border-slate-200 dark:border-white/10">
              {draftResult.body}
            </pre>
            <Badge variant="amber">{draftResult.delivery_status.replace(/_/g, " ")}</Badge>
          </div>
        )}
      </div>

      <ConfirmModal
        open={confirmEmail}
        title="Confirm Email Draft Generation"
        message={`Prepare a recruiter email draft to ${emailForm.recipient_email}? SmartHire AI never sends external emails automatically without your explicit review and confirmation.`}
        confirmLabel="Confirm & Draft"
        onCancel={() => setConfirmEmail(false)}
        onConfirm={handleGenerateDraft}
      />
    </div>
  );
}
