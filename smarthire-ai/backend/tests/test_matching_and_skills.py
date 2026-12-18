"""Tests for job search, JD analysis, transparent compatibility scoring, and skill gap reports."""
from tests.conftest import register_and_get_headers


def test_job_search_analysis_and_skill_gap(client):
    headers = register_and_get_headers(client, "matcher@example.com", "Kiran")
    client.put(
        "/api/v1/profile",
        headers=headers,
        json={
            "programming_languages": ["Python", "SQL"],
            "career_interests": ["AI/ML", "NLP"],
            "preferred_locations": ["Bengaluru", "Remote"],
        },
    )
    client.post(
        "/api/v1/profile/skills",
        headers=headers,
        json={"name": "Machine Learning", "category": "technical", "proficiency": 85},
    )

    search = client.post(
        "/api/v1/jobs/search",
        headers=headers,
        json={"query": "AI", "experience_category": "Internship", "limit": 5},
    )
    assert search.status_code == 200
    data = search.json()
    assert data["count"] >= 1
    job = data["jobs"][0]
    assert 0 <= job["match"]["compatibility_score"] <= 100
    assert len(job["match"]["explanation"]) > 10

    # Deep JD analysis
    analyzed = client.post(f"/api/v1/jobs/{job['id']}/analyze", headers=headers)
    assert analyzed.status_code == 200
    assert analyzed.json()["requirements"]["required_skills"]

    # Save job toggle
    save_res = client.post(f"/api/v1/jobs/{job['id']}/save", headers=headers)
    assert save_res.status_code == 200
    assert save_res.json()["is_saved"] is True

    # Skill gap report & roadmap
    gap = client.post("/api/v1/skill-analysis/gap-report", headers=headers, json={"job_id": job["id"]})
    assert gap.status_code == 200
    report = gap.json()["report"]
    assert "matching_skills" in report
    assert "missing_skills" in report

    roadmap = client.post(
        "/api/v1/skill-analysis/roadmap",
        headers=headers,
        json={"target_role": "AI/ML Engineer", "horizon_days": 30},
    )
    assert roadmap.status_code == 200
    assert len(roadmap.json()["roadmap"]["plan_30"]) >= 3
