"""Tests for multi-agent workflows, mock interviews, Kanban tracker, confirmation gates, and chatbot."""
from datetime import datetime, timedelta, timezone
from tests.conftest import register_and_get_headers


def test_autonomous_workflows_interview_and_tracker(client):
    headers = register_and_get_headers(client, "agentuser@example.com", "Dev")

    # 1. Autonomous workflow: Find Internships
    wf1 = client.post(
        "/api/v1/agents/workflow",
        headers=headers,
        json={"workflow_type": "find_internships", "query": "AI/ML Intern"},
    )
    assert wf1.status_code == 200
    assert len(wf1.json()["steps"]) >= 4
    assert len(wf1.json()["recommendations"]) >= 1

    # 2. Autonomous workflow: Prepare Interview
    wf2 = client.post(
        "/api/v1/agents/workflow",
        headers=headers,
        json={"workflow_type": "prepare_interview", "query": "AI/ML Intern"},
    )
    assert wf2.status_code == 200
    questions = wf2.json()["questions_generated"]
    assert len(questions) >= 4

    # 3. Evaluate Mock Interview answer
    eval_resp = client.post(
        "/api/v1/interview/evaluate",
        headers=headers,
        json={
            "question_id": questions[0]["id"],
            "user_answer": "Python uses reference counting and garbage collection; generators yield lazily using O(1) memory.",
        },
    )
    assert eval_resp.status_code == 200
    assert eval_resp.json()["evaluation"]["score"] > 0

    # 4. Application Tracker + Confirmation Gate
    unconfirmed = client.post(
        "/api/v1/applications",
        headers=headers,
        json={"company_name": "NeuralPulse", "role_title": "AI Intern", "status": "Applied", "confirmed": False},
    )
    assert unconfirmed.status_code == 409

    created = client.post(
        "/api/v1/applications",
        headers=headers,
        json={"company_name": "NeuralPulse", "role_title": "AI Intern", "status": "Saved"},
    )
    assert created.status_code == 201
    app_id = created.json()["id"]

    # Schedule interview
    dt = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    iv = client.post(
        "/api/v1/applications/interviews",
        headers=headers,
        json={"application_id": app_id, "round_name": "Tech Round 1", "interview_type": "Technical", "scheduled_at": dt},
    )
    assert iv.status_code == 201

    # Email draft confirmation gate
    draft_unconfirmed = client.post(
        "/api/v1/notifications/email-draft",
        headers=headers,
        json={"application_id": app_id, "recipient_email": "hr@neuralpulse.com", "purpose": "follow_up", "confirmed": False},
    )
    assert draft_unconfirmed.status_code == 409

    draft_ok = client.post(
        "/api/v1/notifications/email-draft",
        headers=headers,
        json={"application_id": app_id, "recipient_email": "hr@neuralpulse.com", "purpose": "follow_up", "confirmed": True},
    )
    assert draft_ok.status_code == 200
    assert "subject" in draft_ok.json()

    # 5. Chatbot & Dashboard Overview
    chat = client.post(
        "/api/v1/chatbot/ask",
        headers=headers,
        json={"message": "Which jobs are suitable for me?"},
    )
    assert chat.status_code == 200
    assert len(chat.json()["reply"]) > 20

    dash = client.get("/api/v1/agents/dashboard-overview", headers=headers)
    assert dash.status_code == 200
    assert dash.json()["metrics"]["upcoming_interviews"] >= 1

    logs = client.get("/api/v1/agents/logs", headers=headers)
    assert logs.status_code == 200
    assert len(logs.json()["logs"]) >= 4
