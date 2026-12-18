"""Exhaustive end-to-end feature verification covering all 10 routers, 8 agents, and safety gates."""
from datetime import datetime, timedelta, timezone
import fitz
from tests.conftest import register_and_get_headers


def _make_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_every_feature_end_to_end(client):
    # Health
    health = client.get("/api/v1/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"

    # Auth: register, duplicate check, bad login
    headers = register_and_get_headers(client, "e2e_student@college.edu", "Ananya Rao")
    dup = client.post(
        "/api/v1/auth/register",
        json={"email": "e2e_student@college.edu", "full_name": "Dup", "password": "Password123!"},
    )
    assert dup.status_code == 400
    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "e2e_student@college.edu", "password": "WrongPassword"},
    )
    assert bad_login.status_code == 401

    # Profile & Skills CRUD + CareerProfileAgent
    prof_res = client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "college": "RV College of Engineering",
            "degree": "B.E",
            "branch": "CSE (AI & ML)",
            "semester": "7th Semester",
            "graduation_year": 2027,
            "cgpa": 8.9,
            "programming_languages": ["Python", "SQL", "JavaScript"],
            "soft_skills": ["Communication", "Leadership"],
            "career_interests": ["AI/ML", "Full-Stack", "NLP"],
            "preferred_locations": ["Bengaluru", "Remote"],
            "preferred_roles": ["AI/ML Intern", "Full-Stack Engineer"],
            "projects": [{"title": "DocuQuery", "description": "FastAPI + React RAG assistant", "tech_stack": ["Python", "FastAPI", "React"], "url": ""}],
            "certifications": [{"name": "Google Cloud GenAI", "issuer": "Google", "year": 2026, "url": ""}],
        },
    )
    assert prof_res.status_code == 200
    assert prof_res.json()["cgpa"] == 8.9

    sk = client.post("/api/v1/profile/skills", headers=headers, json={"name": "FastAPI", "category": "framework", "proficiency": 85})
    assert sk.status_code == 200
    analyzed_prof = client.post("/api/v1/profile/analyze", headers=headers)
    assert analyzed_prof.status_code == 200
    assert analyzed_prof.json()["recommended_paths"]

    # Job Providers, Search Filters, Manual JD, Save, Recommendations
    providers = client.get("/api/v1/jobs/providers", headers=headers)
    assert providers.status_code == 200
    assert providers.json()["demo_catalog_available"] is True

    search_remote = client.post(
        "/api/v1/jobs/search",
        headers=headers,
        json={"query": "AI", "remote_only": True, "job_type": "Internship", "limit": 5},
    )
    assert search_remote.status_code == 200
    assert search_remote.json()["count"] >= 1
    assert all(j["is_remote"] for j in search_remote.json()["jobs"])

    manual_job = client.post(
        "/api/v1/jobs/manual",
        headers=headers,
        json={
            "title": "GenAI Backend Intern",
            "company": "Apex Systems",
            "location": "Bengaluru",
            "job_type": "Internship",
            "experience_category": "Internship",
            "description": "Required Skills: Python, FastAPI, NLP, SQL, Git. Preferred Skills: Docker, React.",
        },
    )
    assert manual_job.status_code == 200
    job_id = manual_job.json()["id"]
    assert client.get(f"/api/v1/jobs/{job_id}", headers=headers).status_code == 200
    assert client.post(f"/api/v1/jobs/{job_id}/analyze", headers=headers).status_code == 200
    assert client.post(f"/api/v1/jobs/{job_id}/save", headers=headers).json()["is_saved"] is True
    assert len(client.get("/api/v1/jobs/saved", headers=headers).json()["jobs"]) >= 1
    assert len(client.get("/api/v1/jobs/recommendations", headers=headers).json()["jobs"]) >= 1

    # Resume Upload, List, Tailor, Download PDF, Delete
    pdf_bytes = _make_pdf(
        "Ananya Rao\nananya@college.edu | +91 9876501234 | github.com/ananya\n"
        "Education\nB.E CSE AI & ML, RVCE 2027\n"
        "Technical Skills\nPython, FastAPI, React, SQL, Machine Learning, NLP, Git\n"
        "Projects\nBuilt DocuQuery RAG search engine reducing query latency by 45%."
    )
    up = client.post("/api/v1/resume/upload", headers=headers, files={"file": ("ananya.pdf", pdf_bytes, "application/pdf")})
    assert up.status_code == 200
    resume_id = up.json()["id"]
    assert len(client.get("/api/v1/resume", headers=headers).json()) == 1

    tailor = client.post("/api/v1/resume/tailor", headers=headers, json={"resume_id": resume_id, "job_id": job_id})
    assert tailor.status_code == 200
    assert "integrity_notice" in tailor.json()
    dl = client.post("/api/v1/resume/tailor/download-pdf", headers=headers, json={"resume_id": resume_id, "job_id": job_id})
    assert dl.status_code == 200 and dl.content.startswith(b"%PDF-")

    # Skill Gap Reports, Resource Toggle & Roadmaps
    gap_role = client.post("/api/v1/skill-analysis/gap-report", headers=headers, json={"target_role": "AI / ML Engineer"})
    assert gap_role.status_code == 200
    rep_id = gap_role.json()["report"]["id"]
    resources = gap_role.json()["report"]["recommended_resources"]
    if resources:
        tog = client.post("/api/v1/skill-analysis/resource-progress", headers=headers, json={"report_id": rep_id, "resource_index": 0, "completed": True})
        assert tog.status_code == 200
        assert tog.json()["report"]["recommended_resources"][0]["completed"] is True
    assert len(client.get("/api/v1/skill-analysis/reports", headers=headers).json()["reports"]) >= 1

    rm = client.post("/api/v1/skill-analysis/roadmap", headers=headers, json={"target_role": "AI / ML Engineer", "horizon_days": 60})
    assert rm.status_code == 200
    assert len(rm.json()["roadmap"]["plan_60"]) >= 3
    assert len(client.get("/api/v1/skill-analysis/roadmaps", headers=headers).json()["roadmaps"]) >= 1

    # Interview Generate, List, Evaluate
    gen = client.post("/api/v1/interview/generate", headers=headers, json={"job_id": job_id, "question_type": "Mixed", "difficulty": "Medium", "count": 4})
    assert gen.status_code == 200
    q_id = gen.json()["questions"][0]["id"]
    ev = client.post("/api/v1/interview/evaluate", headers=headers, json={"question_id": q_id, "user_answer": "FastAPI uses Starlette ASGI and Pydantic validation with automatic OpenAPI schemas."})
    assert ev.status_code == 200 and ev.json()["evaluation"]["score"] > 0
    q_list = client.get("/api/v1/interview/questions", headers=headers).json()
    assert q_list["stats"]["total_answered"] >= 1

    # Applications Kanban, Confirmation Gate, Schedule Interview, ICS, Notifications, Email Draft
    app_saved = client.post("/api/v1/applications", headers=headers, json={"job_id": job_id, "company_name": "Apex Systems", "role_title": "GenAI Backend Intern", "status": "Saved"})
    assert app_saved.status_code == 201
    app_id = app_saved.json()["id"]

    assert client.patch(f"/api/v1/applications/{app_id}", headers=headers, json={"status": "Applied", "confirmed": False}).status_code == 409
    assert client.patch(f"/api/v1/applications/{app_id}", headers=headers, json={"status": "Applied", "confirmed": True}).status_code == 200

    iv_time = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    iv_res = client.post("/api/v1/applications/interviews", headers=headers, json={"application_id": app_id, "round_name": "Round 1", "interview_type": "Technical", "scheduled_at": iv_time})
    assert iv_res.status_code == 201
    iv_id = iv_res.json()["id"]

    assert client.get("/api/v1/applications/report", headers=headers).status_code == 200
    assert len(client.get("/api/v1/applications", headers=headers).json()["applications"]) == 1

    cal = client.get("/api/v1/notifications/calendar", headers=headers)
    assert cal.status_code == 200 and len(cal.json()["events"]) >= 1
    ics = client.get(f"/api/v1/notifications/calendar/ics/{iv_id}", headers=headers)
    assert ics.status_code == 200 and b"BEGIN:VCALENDAR" in ics.content

    notifs = client.get("/api/v1/notifications", headers=headers).json()["notifications"]
    assert len(notifs) >= 1
    assert client.post(f"/api/v1/notifications/{notifs[0]['id']}/read", headers=headers).status_code == 200
    assert client.post("/api/v1/notifications/read-all", headers=headers).status_code == 200

    draft = client.post("/api/v1/notifications/email-draft", headers=headers, json={"application_id": app_id, "recipient_email": "hr@apex.com", "purpose": "thank_you", "confirmed": True})
    assert draft.status_code == 200 and "Thank You" in draft.json()["subject"]

    # Chatbot & All 3 Autonomous Workflows + Dashboard Overview
    for prompt in [
        "Which jobs are suitable for me?",
        "Why am I not matching this job?",
        "How can I improve my resume?",
        "What should I do this week to improve placement readiness?",
    ]:
        c_res = client.post("/api/v1/chatbot/ask", headers=headers, json={"message": prompt, "job_id": job_id})
        assert c_res.status_code == 200 and len(c_res.json()["reply"]) > 20

    assert client.post("/api/v1/agents/workflow", headers=headers, json={"workflow_type": "full_career_audit"}).status_code == 200
    dash = client.get("/api/v1/agents/dashboard-overview", headers=headers)
    assert dash.status_code == 200 and dash.json()["placement_readiness"]["overall_score"] > 0

    # Cleanup checks
    assert client.delete(f"/api/v1/applications/{app_id}", headers=headers).status_code == 200
    assert client.delete(f"/api/v1/resume/{resume_id}", headers=headers).status_code == 200
