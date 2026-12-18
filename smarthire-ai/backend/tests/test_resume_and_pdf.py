"""Tests for real PDF resume validation, PyMuPDF extraction, ATS scoring, and tailored PDF export."""
import fitz
from tests.conftest import register_and_get_headers


def _make_sample_pdf_bytes(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    pdf_bytes = doc.tobytes()
    doc.close()
    return pdf_bytes


def test_resume_upload_validation_and_tailoring(client):
    headers = register_and_get_headers(client, "resumeuser@example.com", "Meera")

    # Reject non-PDF payload disguised as .pdf
    bad_resp = client.post(
        "/api/v1/resume/upload",
        headers=headers,
        files={"file": ("fake.pdf", b"NOT_A_PDF_HEADER", "application/pdf")},
    )
    assert bad_resp.status_code == 400

    resume_text = (
        "Meera Nair\nmeera@example.com | +91 9876543210 | github.com/meera\n"
        "Education\nB.Tech Computer Science, 2027\n"
        "Technical Skills\nPython, FastAPI, React, SQL, Machine Learning, Git\n"
        "Projects\nBuilt an AI Career Portal using FastAPI and React improving match speed by 40%.\n"
    )
    pdf_bytes = _make_sample_pdf_bytes(resume_text)
    ok_resp = client.post(
        "/api/v1/resume/upload",
        headers=headers,
        files={"file": ("meera_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert ok_resp.status_code == 200, ok_resp.text
    resume_data = ok_resp.json()
    assert resume_data["ats_score"] > 40
    assert "Python" in resume_data["parsed_data"]["skills_found"]

    # Create job and tailor resume
    job_resp = client.post(
        "/api/v1/jobs/search",
        headers=headers,
        json={"query": "Full-Stack", "limit": 2},
    )
    job_id = job_resp.json()["jobs"][0]["id"]

    tailor = client.post(
        "/api/v1/resume/tailor",
        headers=headers,
        json={"resume_id": resume_data["id"], "job_id": job_id},
    )
    assert tailor.status_code == 200
    assert "tailored_markdown" in tailor.json()

    pdf_dl = client.post(
        "/api/v1/resume/tailor/download-pdf",
        headers=headers,
        json={"resume_id": resume_data["id"], "job_id": job_id},
    )
    assert pdf_dl.status_code == 200
    assert pdf_dl.content.startswith(b"%PDF-")
