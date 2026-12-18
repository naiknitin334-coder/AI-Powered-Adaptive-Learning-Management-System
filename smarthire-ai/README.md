# SmartHire AI — Agentic AI-Based Smart Job Application Assistant

**Discover. Match. Prepare. Get Hired.**

SmartHire AI is a full-stack multi-agent career management platform built with **Python FastAPI**, **SQLAlchemy**, **Google Gemini API**, **PyMuPDF**, and **React (Vite + Tailwind CSS + Recharts)**. It coordinates **8 specialized AI agents** through a **Central Agent Orchestrator** to help students discover relevant jobs, analyze job descriptions, audit PDF resumes, detect skill gaps, practice mock interviews, and manage applications end-to-end.

---

## Multi-Agent Architecture

| # | Agent | Responsibility |
|---|-------|----------------|
| 1 | `CareerProfileAgent` | Analyzes education, skills, projects & interests; builds structured summary and career path recommendations. |
| 2 | `JobSearchAgent` | Queries configurable job providers (Adzuna, JSearch RapidAPI, Remotive, or Demo Catalog), deduplicates & categorizes roles. |
| 3 | `JobAnalysisAgent` | Extracts required/preferred skills, tools, qualifications, responsibilities, keywords & plain-English JD summaries. |
| 4 | `SkillMatchingAgent` | Computes transparent 0–100 compatibility scores (Skills 50%, Education 15%, Experience 15%, Interests 10%, Location 10%) and gap reports. |
| 5 | `ResumeIntelligenceAgent` | Validates & extracts text from PDF resumes via PyMuPDF, audits ATS/structure scores, compares against JDs, and exports tailored PDFs without fabricating qualifications. |
| 6 | `InterviewPrepAgent` | Generates role-tailored Technical & HR questions, model answers, and evaluates mock interview responses with weak-area feedback. |
| 7 | `ApplicationManagementAgent` | Manages the 6-stage Kanban pipeline (`Saved`, `Applied`, `Assessment`, `Interview`, `Selected`, `Rejected`), schedules rounds & syncs reminders. |
| 8 | `CareerAdvisorAgent` | Generates 30/60/90-day career roadmaps, weekly action plans, certifications, and advisory Placement Readiness Scores. |

All agent runs and orchestrator workflows (`find_internships`, `prepare_interview`, `full_career_audit`) are logged in `ai_agent_execution_logs` for full traceability.

---

## Database Schema (15 Tables)

1. `users`
2. `student_profiles`
3. `skills`
4. `resumes`
5. `jobs`
6. `job_requirements`
7. `job_matches`
8. `skill_gap_reports`
9. `applications`
10. `interviews`
11. `notifications`
12. `interview_questions`
13. `interview_responses`
14. `career_roadmaps`
15. `ai_agent_execution_logs`

---

## Demo Mode vs Live AI & Job APIs

- **Zero-Key Demo Intelligence Mode:** If `GEMINI_API_KEY` is omitted, SmartHire AI runs real deterministic NLP/keyword extraction, weighted scoring, PDF parsing, and rubric evaluation using your actual input data — and clearly labels responses and UI badges as **Demo Intelligence Mode**.
- **Job Search Adapters:** Supports **Adzuna Jobs API** (`ADZUNA_APP_ID` / `ADZUNA_APP_KEY`), **JSearch RapidAPI** (`RAPIDAPI_KEY`), optional **Remotive Public API**, and a clearly labeled **Demo Sample Job Catalog** fallback.
- **Safety Gates:** External application submissions (`Saved` → `Applied`) and recruiter email drafts require explicit user confirmation (`confirmed: true`). Uploaded PDFs and external JDs are sanitized and isolated from system instructions.

---

## Windows PowerShell Setup & Execution

### 1. Backend Setup (FastAPI + SQLite/PostgreSQL)

```powershell
cd c:\Users\naikn\Downloads\mini-project\smarthire-ai\backend
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

Edit `backend\.env` to add your optional `GEMINI_API_KEY`, `ADZUNA_APP_ID`, `ADZUNA_APP_KEY`, or `RAPIDAPI_KEY` (and set a strong `SECRET_KEY`).
By default, SQLite (`smarthire.db`) is created automatically on startup. To use PostgreSQL instead, set `DATABASE_URL=postgresql://postgres:password@localhost:5432/smarthire_ai` in `backend\.env`.

Start the FastAPI server:

```powershell
uvicorn app.main:app --reload --port 8000
```

Interactive Swagger API docs: `http://localhost:8000/docs`

### 2. Frontend Setup (React + Vite + Tailwind CSS)

Open a second PowerShell terminal:

```powershell
cd c:\Users\naikn\Downloads\mini-project\smarthire-ai\frontend
npm install
Copy-Item .env.example .env
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## Testing Instructions

### Backend Automated Test Suite (Pytest)

```powershell
cd c:\Users\naikn\Downloads\mini-project\smarthire-ai\backend
.\venv\Scripts\Activate.ps1
pytest -v
```

### Frontend Production Build Check

```powershell
cd c:\Users\naikn\Downloads\mini-project\smarthire-ai\frontend
npm run build
```
