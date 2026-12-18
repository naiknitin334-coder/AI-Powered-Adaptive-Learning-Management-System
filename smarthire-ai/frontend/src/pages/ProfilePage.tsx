import { ChangeEvent, FormEvent, useEffect, useState } from "react";
import { Plus, Save, Sparkles, Trash2, Upload } from "lucide-react";
import { api } from "../api/client";
import { Badge, PageHeader, SkeletonCard } from "../components/ui/Primitives";
import { useToast } from "../context/ToastContext";

export default function ProfilePage() {
  const [profile, setProfile] = useState<any>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [analyzing, setAnalyzing] = useState(false);

  const [newSkill, setNewSkill] = useState({ name: "", category: "technical", proficiency: 75 });
  const [newProject, setNewProject] = useState({ title: "", description: "", tech_stack: "", url: "" });
  const [newCert, setNewCert] = useState({ name: "", issuer: "", year: "2026" });

  const [langInput, setLangInput] = useState("");
  const [softInput, setSoftInput] = useState("");
  const [interestInput, setInterestInput] = useState("");
  const [locInput, setLocInput] = useState("");
  const [roleInput, setRoleInput] = useState("");

  const { showToast } = useToast();

  const loadProfile = () => {
    setLoading(true);
    api
      .get<any>("/profile")
      .then((p) => {
        setProfile(p);
        setLangInput((p.programming_languages || []).join(", "));
        setSoftInput((p.soft_skills || []).join(", "));
        setInterestInput((p.career_interests || []).join(", "));
        setLocInput((p.preferred_locations || []).join(", "));
        setRoleInput((p.preferred_roles || []).join(", "));
      })
      .catch((e) => showToast(e.message, "error"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadProfile();
  }, []);

  const splitCsv = (str: string) =>
    str
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean);

  const handleSaveProfile = async (e: FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      const updated = await api.put("/profile", {
        full_name: profile.full_name,
        phone: profile.phone,
        college: profile.college,
        degree: profile.degree,
        branch: profile.branch,
        semester: profile.semester,
        graduation_year: Number(profile.graduation_year) || 2027,
        cgpa: profile.cgpa ? Number(profile.cgpa) : null,
        experience_years: Number(profile.experience_years) || 0,
        bio: profile.bio,
        github_url: profile.github_url,
        linkedin_url: profile.linkedin_url,
        portfolio_url: profile.portfolio_url,
        programming_languages: splitCsv(langInput),
        soft_skills: splitCsv(softInput),
        career_interests: splitCsv(interestInput),
        preferred_locations: splitCsv(locInput),
        preferred_roles: splitCsv(roleInput),
        projects: profile.projects || [],
        certifications: profile.certifications || [],
      });
      setProfile(updated);
      showToast("Profile saved successfully.", "success");
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setSaving(false);
    }
  };

  const handleAddSkill = async () => {
    if (!newSkill.name.trim()) return;
    try {
      await api.post("/profile/skills", newSkill);
      setNewSkill({ name: "", category: "technical", proficiency: 75 });
      showToast("Skill added.", "success");
      loadProfile();
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const handleDeleteSkill = async (id: number) => {
    try {
      await api.delete(`/profile/skills/${id}`);
      loadProfile();
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  const handleAddProject = () => {
    if (!newProject.title.trim()) return;
    const item = {
      title: newProject.title.trim(),
      description: newProject.description.trim(),
      tech_stack: splitCsv(newProject.tech_stack),
      url: newProject.url.trim(),
    };
    setProfile((p: any) => ({ ...p, projects: [...(p.projects || []), item] }));
    setNewProject({ title: "", description: "", tech_stack: "", url: "" });
  };

  const handleAddCert = () => {
    if (!newCert.name.trim()) return;
    const item = { name: newCert.name.trim(), issuer: newCert.issuer.trim(), year: Number(newCert.year) || 2026 };
    setProfile((p: any) => ({ ...p, certifications: [...(p.certifications || []), item] }));
    setNewCert({ name: "", issuer: "", year: "2026" });
  };

  const handleAnalyzeCareer = async () => {
    setAnalyzing(true);
    try {
      await api.post("/profile/analyze");
      showToast("Career Profile Agent generated your career paths!", "success");
      loadProfile();
    } catch (err: any) {
      showToast(err.message, "error");
    } finally {
      setAnalyzing(false);
    }
  };

  const handleQuickResumeUpload = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    const fd = new FormData();
    fd.append("file", file);
    try {
      const res = await api.upload<{ ats_score: number }>("/resume/upload", fd);
      showToast(`Resume parsed! ATS Score: ${res.ats_score}/100. Skills synced.`, "success");
      loadProfile();
    } catch (err: any) {
      showToast(err.message, "error");
    }
  };

  if (loading || !profile) return <SkeletonCard rows={6} />;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Student Career Profile"
        subtitle="Maintain your academic background, skills, projects, and preferences so AI agents personalize every match."
        actions={
          <>
            <label className="btn-secondary cursor-pointer">
              <Upload className="h-4 w-4" /> Upload PDF Resume
              <input type="file" accept=".pdf" onChange={handleQuickResumeUpload} className="hidden" />
            </label>
            <button onClick={handleAnalyzeCareer} disabled={analyzing} className="btn-primary">
              <Sparkles className="h-4 w-4" />
              {analyzing ? "Analyzing..." : "Analyze Career Paths"}
            </button>
          </>
        }
      />

      {profile.structured_summary && (
        <div className="saas-card p-6 border-[#F46049]/30 bg-gradient-to-r from-[#F46049]/10 via-transparent to-transparent">
          <div className="text-xs font-semibold uppercase tracking-wider text-[#F46049] mb-1">
            Career Profile Agent Insights
          </div>
          <p className="text-sm text-slate-700 dark:text-slate-200">{profile.structured_summary}</p>
          {profile.recommended_paths?.length > 0 && (
            <div className="mt-4 grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {profile.recommended_paths.map((path: any, i: number) => (
                <div key={i} className="rounded-xl border border-slate-200 dark:border-white/10 bg-white/80 dark:bg-[#0B101B] p-3.5">
                  <div className="font-semibold text-sm text-[#F46049]">{path.role}</div>
                  <p className="mt-1 text-xs text-slate-500 dark:text-slate-400">{path.fit_reason}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      <form onSubmit={handleSaveProfile} className="space-y-6">
        <div className="saas-card p-6 space-y-4">
          <h2 className="font-serif text-xl font-semibold">Personal & Academic Information</h2>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            <div>
              <label className="text-xs font-medium text-slate-500">Full Name</label>
              <input className="saas-input mt-1" value={profile.full_name} onChange={(e) => setProfile({ ...profile, full_name: e.target.value })} />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">Phone</label>
              <input className="saas-input mt-1" value={profile.phone} onChange={(e) => setProfile({ ...profile, phone: e.target.value })} placeholder="+91 ..." />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">College / University</label>
              <input className="saas-input mt-1" value={profile.college} onChange={(e) => setProfile({ ...profile, college: e.target.value })} placeholder="e.g. VTU / NIT" />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">Degree</label>
              <input className="saas-input mt-1" value={profile.degree} onChange={(e) => setProfile({ ...profile, degree: e.target.value })} />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">Branch / Specialization</label>
              <input className="saas-input mt-1" value={profile.branch} onChange={(e) => setProfile({ ...profile, branch: e.target.value })} />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">Semester & Grad Year</label>
              <div className="flex gap-2 mt-1">
                <input className="saas-input" value={profile.semester} onChange={(e) => setProfile({ ...profile, semester: e.target.value })} placeholder="7th Sem" />
                <input type="number" className="saas-input w-24" value={profile.graduation_year} onChange={(e) => setProfile({ ...profile, graduation_year: e.target.value })} />
              </div>
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">CGPA (optional)</label>
              <input type="number" step="0.01" max="10" className="saas-input mt-1" value={profile.cgpa ?? ""} onChange={(e) => setProfile({ ...profile, cgpa: e.target.value })} placeholder="8.5" />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">Prior Experience (Years)</label>
              <input type="number" step="0.5" min="0" className="saas-input mt-1" value={profile.experience_years} onChange={(e) => setProfile({ ...profile, experience_years: e.target.value })} />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">GitHub URL</label>
              <input className="saas-input mt-1" value={profile.github_url} onChange={(e) => setProfile({ ...profile, github_url: e.target.value })} placeholder="https://github.com/..." />
            </div>
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-medium text-slate-500">LinkedIn URL</label>
              <input className="saas-input mt-1" value={profile.linkedin_url} onChange={(e) => setProfile({ ...profile, linkedin_url: e.target.value })} placeholder="https://linkedin.com/in/..." />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">Portfolio URL</label>
              <input className="saas-input mt-1" value={profile.portfolio_url} onChange={(e) => setProfile({ ...profile, portfolio_url: e.target.value })} placeholder="https://..." />
            </div>
          </div>
        </div>

        <div className="saas-card p-6 space-y-4">
          <h2 className="font-serif text-xl font-semibold">Languages, Soft Skills & Career Preferences</h2>
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="text-xs font-medium text-slate-500">Programming Languages (comma-separated)</label>
              <input className="saas-input mt-1" value={langInput} onChange={(e) => setLangInput(e.target.value)} placeholder="Python, JavaScript, SQL, C++" />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">Soft Skills</label>
              <input className="saas-input mt-1" value={softInput} onChange={(e) => setSoftInput(e.target.value)} placeholder="Communication, Teamwork, Leadership" />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">Career Interests</label>
              <input className="saas-input mt-1" value={interestInput} onChange={(e) => setInterestInput(e.target.value)} placeholder="AI/ML, Full-Stack, Cloud" />
            </div>
            <div>
              <label className="text-xs font-medium text-slate-500">Preferred Job Roles</label>
              <input className="saas-input mt-1" value={roleInput} onChange={(e) => setRoleInput(e.target.value)} placeholder="AI/ML Intern, Software Engineer" />
            </div>
            <div className="sm:col-span-2">
              <label className="text-xs font-medium text-slate-500">Preferred Locations</label>
              <input className="saas-input mt-1" value={locInput} onChange={(e) => setLocInput(e.target.value)} placeholder="Bengaluru, Hyderabad, Remote" />
            </div>
          </div>
        </div>

        <div className="grid lg:grid-cols-2 gap-6">
          <div className="saas-card p-6 space-y-4">
            <h2 className="font-serif text-xl font-semibold">Projects</h2>
            <div className="space-y-2">
              {(profile.projects || []).map((proj: any, idx: number) => (
                <div key={idx} className="rounded-xl border border-slate-200 dark:border-white/10 p-3 flex justify-between gap-2">
                  <div>
                    <div className="font-semibold text-sm">{proj.title}</div>
                    <p className="text-xs text-slate-500">{proj.description}</p>
                    <div className="mt-1 flex flex-wrap gap-1">
                      {(proj.tech_stack || []).map((t: string) => <Badge key={t} variant="coral">{t}</Badge>)}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={() => setProfile({ ...profile, projects: profile.projects.filter((_: any, i: number) => i !== idx) })}
                    className="text-rose-500 hover:bg-rose-500/10 p-1.5 rounded-lg h-fit"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>
            <div className="space-y-2 pt-2 border-t border-slate-200 dark:border-white/10">
              <input className="saas-input" placeholder="Project Title" value={newProject.title} onChange={(e) => setNewProject({ ...newProject, title: e.target.value })} />
              <input className="saas-input" placeholder="Short description & measurable outcome" value={newProject.description} onChange={(e) => setNewProject({ ...newProject, description: e.target.value })} />
              <div className="flex gap-2">
                <input className="saas-input" placeholder="Tech stack (Python, React, FastAPI)" value={newProject.tech_stack} onChange={(e) => setNewProject({ ...newProject, tech_stack: e.target.value })} />
                <button type="button" onClick={handleAddProject} className="btn-secondary shrink-0">
                  <Plus className="h-4 w-4" /> Add
                </button>
              </div>
            </div>
          </div>

          <div className="saas-card p-6 space-y-4">
            <h2 className="font-serif text-xl font-semibold">Certifications</h2>
            <div className="space-y-2">
              {(profile.certifications || []).map((c: any, idx: number) => (
                <div key={idx} className="rounded-xl border border-slate-200 dark:border-white/10 p-3 flex justify-between items-center">
                  <div>
                    <div className="font-semibold text-sm">{c.name}</div>
                    <div className="text-xs text-slate-500">{c.issuer} • {c.year}</div>
                  </div>
                  <button
                    type="button"
                    onClick={() => setProfile({ ...profile, certifications: profile.certifications.filter((_: any, i: number) => i !== idx) })}
                    className="text-rose-500 hover:bg-rose-500/10 p-1.5 rounded-lg"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>
            <div className="space-y-2 pt-2 border-t border-slate-200 dark:border-white/10">
              <input className="saas-input" placeholder="Certification Name" value={newCert.name} onChange={(e) => setNewCert({ ...newCert, name: e.target.value })} />
              <div className="flex gap-2">
                <input className="saas-input" placeholder="Issuer (Google, AWS, Coursera)" value={newCert.issuer} onChange={(e) => setNewCert({ ...newCert, issuer: e.target.value })} />
                <input className="saas-input w-24" placeholder="Year" value={newCert.year} onChange={(e) => setNewCert({ ...newCert, year: e.target.value })} />
                <button type="button" onClick={handleAddCert} className="btn-secondary shrink-0">
                  <Plus className="h-4 w-4" /> Add
                </button>
              </div>
            </div>
          </div>
        </div>

        <div className="flex justify-end">
          <button type="submit" disabled={saving} className="btn-primary px-6 py-3">
            <Save className="h-4 w-4" />
            {saving ? "Saving..." : "Save Full Profile"}
          </button>
        </div>
      </form>

      <div className="saas-card p-6 space-y-4">
        <h2 className="font-serif text-xl font-semibold">Verified Technical Skills Matrix</h2>
        <div className="flex flex-wrap gap-2">
          {(profile.skills || []).map((sk: any) => (
            <div key={sk.id} className="inline-flex items-center gap-2 rounded-xl border border-slate-200 dark:border-white/10 bg-slate-100/70 dark:bg-[#0B101B] px-3 py-1.5 text-xs">
              <span className="font-semibold">{sk.name}</span>
              <span className="text-[#F46049]">{sk.proficiency}%</span>
              {sk.verified_from_resume && <Badge variant="emerald">Resume</Badge>}
              <button onClick={() => handleDeleteSkill(sk.id)} className="text-slate-400 hover:text-rose-500">
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
        <div className="flex flex-wrap items-center gap-3 pt-2">
          <input
            className="saas-input max-w-xs"
            placeholder="Skill name (e.g. FastAPI, PyTorch, React)"
            value={newSkill.name}
            onChange={(e) => setNewSkill({ ...newSkill, name: e.target.value })}
          />
          <select
            className="saas-input max-w-[150px]"
            value={newSkill.category}
            onChange={(e) => setNewSkill({ ...newSkill, category: e.target.value })}
          >
            <option value="technical">Technical</option>
            <option value="language">Language</option>
            <option value="framework">Framework</option>
            <option value="tool">Tool</option>
            <option value="soft">Soft Skill</option>
          </select>
          <div className="flex items-center gap-2 text-xs">
            <span>Proficiency: {newSkill.proficiency}%</span>
            <input
              type="range"
              min="20"
              max="100"
              className="accent-[#F46049]"
              value={newSkill.proficiency}
              onChange={(e) => setNewSkill({ ...newSkill, proficiency: Number(e.target.value) })}
            />
          </div>
          <button type="button" onClick={handleAddSkill} className="btn-secondary">
            <Plus className="h-4 w-4" /> Add Skill
          </button>
        </div>
      </div>
    </div>
  );
}
