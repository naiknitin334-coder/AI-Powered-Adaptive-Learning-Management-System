"""Tests for authentication, password reset, user isolation, and student profile CRUD."""
from tests.conftest import register_and_get_headers


def test_register_login_and_forgot_password(client):
    headers = register_and_get_headers(client, "student1@example.com", "Riya Patel")
    me = client.get("/api/v1/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "student1@example.com"

    # Forgot & reset password
    forgot = client.post("/api/v1/auth/forgot-password", json={"email": "student1@example.com"})
    assert forgot.status_code == 200
    token = forgot.json()["dev_reset_token"]
    assert token

    reset = client.post(
        "/api/v1/auth/reset-password",
        json={"email": "student1@example.com", "reset_token": token, "new_password": "NewPass456!"},
    )
    assert reset.status_code == 200

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "student1@example.com", "password": "NewPass456!"},
    )
    assert login.status_code == 200
    assert "access_token" in login.json()


def test_profile_update_skills_and_isolation(client):
    h1 = register_and_get_headers(client, "alice@example.com", "Alice")
    h2 = register_and_get_headers(client, "bob@example.com", "Bob")

    upd = client.put(
        "/api/v1/profile",
        headers=h1,
        json={
            "college": "NIT Surathkal",
            "degree": "B.Tech",
            "branch": "AI & DS",
            "cgpa": 8.7,
            "programming_languages": ["Python", "SQL"],
            "preferred_roles": ["AI/ML Intern"],
            "projects": [{"title": "SmartRAG", "description": "Built RAG bot", "tech_stack": ["Python", "FastAPI"], "url": ""}],
        },
    )
    assert upd.status_code == 200
    assert upd.json()["college"] == "NIT Surathkal"

    sk = client.post(
        "/api/v1/profile/skills",
        headers=h1,
        json={"name": "PyTorch", "category": "framework", "proficiency": 80, "years_used": 1.0},
    )
    assert sk.status_code == 200
    skill_id = sk.json()["id"]

    # Bob cannot delete Alice's skill
    del_other = client.delete(f"/api/v1/profile/skills/{skill_id}", headers=h2)
    assert del_other.status_code == 404

    analysis = client.post("/api/v1/profile/analyze", headers=h1)
    assert analysis.status_code == 200
    assert len(analysis.json()["recommended_paths"]) >= 1
