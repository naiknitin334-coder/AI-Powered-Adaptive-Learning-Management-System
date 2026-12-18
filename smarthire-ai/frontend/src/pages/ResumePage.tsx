import { ChangeEvent, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { CheckCircle2, Download, FileText, Sparkles, Trash2, Upload } from "lucide-react";
import { api } from "../api/client";
import { Badge, EmptyState, PageHeader, SkeletonCard } from "../components/ui/Primitives";
import { useToast } from "../context/ToastContext";

export default function ResumePage() {
  const [params] = useSearchParams();
  const initialJobId = params.get("jobId") || "";

  const [resumes, setResumes] = useState<any[]>([]);
  const [jobs, setJobs] = useState<any[]>([]);
  const [selectedResumeId, setSelectedResumeId] = useState<number | null>(null);
  const [selectedJobId, setSelectedJobId] = useState(initialJobId);
  const [tailorResult, setTailorResult] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [tailoring, setTailoring] = useState(false);

  const { showToast } = useToast();

  const loadData = () => {
    setLoading(true);
    Promise.all([api.get<any[]>("/resume"), api.get<{ jobs: any[] }>("/jobs/recommendations")])
      .then(([resList, jobsRes]) => {
        setResumes(resList || []);
        if (resList?.length && !selectedResumeId) setSelectedResumeId(resList[0].id);
        const jList = jobsRes.jobs || [];
        setJobs(jList);
        if (!selectedJobId && jList.length) setSelectedJobId(String(jList[0].id));
      })
      .catch((e) => showToast(e.message, "error"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadData();
  }, []);

  const handleUpload = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    const fd = new FormData();
    fd.append("file", file);
    try {
      const uploaded = await api.upload<any>("/resume/upload", fd);
      setResumes((prev) => [uploaded, ...prev]);
      setSelectedResumeId(uploaded.id);
      showToast(`Parsed "${uploaded.filename}" — ATS Score: ${uploaded.ats_score}/100`, "success");
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setUploading(false);
    }
  };

  const handleDelete = async (id: number) => {
    try {
      await api.delete(`/resume/${id}`);
      const next = resumes.filter((r) => r.id !== id);
      setResumes(next);
      if (selectedResumeId === id) setSelectedResumeId(next[0]?.id || null);
      showToast("Resume deleted.", "info");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const handleTailor = async () => {
    if (!selectedResumeId || !selectedJobId) return;
    setTailoring(true);
    try {
      const res = await api.post("/resume/tailor", {
        resume_id: Number(selectedResumeId),
        job_id: Number(selectedJobId),
      });
      setTailorResult(res);
      showToast("Job-specific resume audit complete!", "success");
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setTailoring(false);
    }
  };

  const handleDownloadPdf = async () => {
    if (!selectedResumeId || !selectedJobId) return;
    try {
      const blob = await api.downloadBlob("/resume/tailor/download-pdf", {
        resume_id: Number(selectedResumeId),
        job_id: Number(selectedJobId),
      });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `SmartHire_Tailored_Resume.pdf`;
      a.click();
      URL.revokeObjectURL(url);
      showToast("Tailored ATS-friendly PDF downloaded!", "success");
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const activeResume = resumes.find((r) => r.id === selectedResumeId) || resumes[0];

  if (loading) return <SkeletonCard rows={6} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Resume Intelligence"
        subtitle="Upload text-based PDF resumes for real PyMuPDF extraction, ATS auditing, and non-fabricated job tailoring."
        actions={
          <label className="btn-primary cursor-pointer">
            <Upload className="h-4 w-4" />
            {uploading ? "Extracting PDF..." : "Upload PDF Resume"}
            <input type="file" accept=".pdf" onChange={handleUpload} className="hidden" disabled={uploading} />
          </label>
        }
      />

      {!activeResume ? (
        <EmptyState
          icon={FileText}
          title="No PDF resume uploaded yet"
          description="Upload your text-based PDF resume (up to 5 MB) to get an immediate ATS keyword score, section analysis, and tailored PDF exports."
        />
      ) : (
        <>
          <div className="grid lg:grid-cols-3 gap-6">
            <div className="saas-card p-5 space-y-3">
              <div className="text-xs font-semibold uppercase text-slate-500">Uploaded Resumes</div>
              {resumes.map((r) => (
                <div
                  key={r.id}
                  onClick={() => setSelectedResumeId(r.id)}
                  className={`cursor-pointer rounded-xl border p-3 flex items-center justify-between gap-2 transition ${
                    r.id === activeResume.id ? "border-[#F46049] bg-[#F46049]/10" : "border-slate-200 dark:border-white/10"
                  }`}
                >
                  <div className="min-w-0">
                    <div className="text-sm font-semibold truncate">{r.filename}</div>
                    <div className="text-xs text-slate-500">ATS: {r.ats_score}/100 • {(r.file_size_bytes / 1024).toFixed(1)} KB</div>
                  </div>
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      handleDelete(r.id);
                    }}
                    className="p-1.5 text-slate-400 hover:text-rose-500"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>

            <div className="saas-card p-6 lg:col-span-2 space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <h2 className="font-serif text-xl font-semibold">{activeResume.filename}</h2>
                  <p className="text-xs text-slate-500">
                    {activeResume.parsed_data?.word_count || 0} words •{" "}
                    {activeResume.parsed_data?.metrics_count || 0} quantified metrics •{" "}
                    {(activeResume.parsed_data?.action_verbs_found || []).length} action verbs
                  </p>
                </div>
                <div className="flex gap-4">
                  <div className="text-center">
                    <div className="text-xs text-slate-500">ATS Score</div>
                    <div className="font-serif text-2xl font-bold text-[#F46049]">{activeResume.ats_score}</div>
                  </div>
                  <div className="text-center">
                    <div className="text-xs text-slate-500">Structure</div>
                    <div className="font-serif text-2xl font-bold text-emerald-400">{activeResume.structure_score}</div>
                  </div>
                </div>
              </div>

              <div>
                <div className="text-xs font-semibold uppercase text-slate-500 mb-1.5">Extracted Technical Skills</div>
                <div className="flex flex-wrap gap-1.5">
                  {(activeResume.parsed_data?.skills_found || []).map((s: string) => (
                    <Badge key={s} variant="coral">{s}</Badge>
                  ))}
                </div>
              </div>

              <div>
                <div className="text-xs font-semibold uppercase text-slate-500 mb-1.5">ATS Improvement Suggestions</div>
                <div className="space-y-2">
                  {(activeResume.suggestions || []).map((s: any, idx: number) => (
                    <div key={idx} className="rounded-xl bg-slate-100/80 dark:bg-[#0B101B] px-3.5 py-2.5 text-xs flex items-start gap-2">
                      <Badge variant={s.priority === "high" ? "coral" : "amber"}>{s.area}</Badge>
                      <span className="text-slate-700 dark:text-slate-300">{s.recommendation}</span>
                    </div>
                  ))}
                </div>
              </div>
            </div>
          </div>

          <div className="saas-card p-6 space-y-4">
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h2 className="font-serif text-xl font-semibold">Compare & Tailor Resume for Target Job</h2>
                <p className="text-xs text-slate-500">
                  Strictly grounded in your real profile & resume — never fabricates experience or degrees.
                </p>
              </div>
              <div className="flex flex-wrap gap-2">
                <select
                  className="saas-input max-w-xs"
                  value={selectedJobId}
                  onChange={(e) => setSelectedJobId(e.target.value)}
                >
                  {jobs.map((j) => (
                    <option key={j.id} value={j.id}>
                      {j.title} @ {j.company}
                    </option>
                  ))}
                </select>
                <button onClick={handleTailor} disabled={tailoring || !selectedJobId} className="btn-primary">
                  <Sparkles className="h-4 w-4" /> {tailoring ? "Tailoring..." : "Compare & Tailor"}
                </button>
                {tailorResult && (
                  <button onClick={handleDownloadPdf} className="btn-secondary">
                    <Download className="h-4 w-4" /> Download Tailored PDF
                  </button>
                )}
              </div>
            </div>

            {tailorResult && (
              <div className="pt-4 border-t border-slate-200 dark:border-white/10 grid lg:grid-cols-2 gap-6">
                <div className="space-y-3">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold">Keyword Match Rate:</span>
                    <Badge variant="coral">{tailorResult.keyword_match_rate}%</Badge>
                  </div>
                  <div>
                    <div className="text-xs font-semibold text-emerald-400 mb-1">Present Keywords</div>
                    <div className="flex flex-wrap gap-1.5">
                      {(tailorResult.present_keywords || []).map((k: string) => <Badge key={k} variant="emerald">{k}</Badge>)}
                    </div>
                  </div>
                  <div>
                    <div className="text-xs font-semibold text-[#F46049] mb-1">Missing ATS Keywords</div>
                    <div className="flex flex-wrap gap-1.5">
                      {(tailorResult.missing_keywords || []).map((k: string) => <Badge key={k} variant="coral">{k}</Badge>)}
                    </div>
                  </div>
                  <div className="space-y-1.5 text-xs text-slate-600 dark:text-slate-300">
                    {(tailorResult.ats_feedback || []).concat(tailorResult.bullet_improvements || []).map((tip: string, i: number) => (
                      <div key={i} className="flex items-start gap-2">
                        <CheckCircle2 className="h-4 w-4 text-[#F46049] shrink-0 mt-0.5" />
                        <span>{tip}</span>
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <div className="text-xs font-semibold uppercase text-slate-500 mb-2">Tailored Resume Preview (Markdown)</div>
                  <pre className="rounded-xl bg-[#070B14] border border-white/10 text-slate-200 p-4 text-xs overflow-x-auto whitespace-pre-wrap max-h-80">
                    {tailorResult.tailored_markdown}
                  </pre>
                  <p className="mt-2 text-[11px] text-slate-500">{tailorResult.integrity_notice}</p>
                </div>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
