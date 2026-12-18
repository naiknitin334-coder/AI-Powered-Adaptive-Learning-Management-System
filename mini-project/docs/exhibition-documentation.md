# StudyPulse (AI Studio) — Point-by-Point Exhibition Documentation

> **Project Title:** StudyPulse — AI-Powered Personalized Learning & Assessment Platform  
> **Codebase:** `React 19 + Vite + Tailwind CSS v4` (Frontend) & `Django 6 + Django REST Framework + PyMuPDF + Google Gemini` (Backend)  
> **Purpose of this Document:** A structured, point-by-point guide designed for explaining the project clearly to judges, faculty, and visitors during a live exhibition.

---

## 1. 30-Second Elevator Pitch (How to Open Your Explanation)

- **What it is:** StudyPulse is a full-stack AI learning and assessment platform that turns any student-uploaded PDF study material or syllabus topic into interactive study notes, an AI study chatbot, timed MCQ quizzes, performance analytics, a personalized weekly study plan, and verifiable PDF certificates.
- **Core problem solved:** Students have static lecture PDFs and syllabus topics, but lack an automated way to extract exam-ready notes, test themselves under real exam timing without seeing answer keys early, identify statistically weak topics, and get an actionable revision plan.
- **What makes it engineering-grade (not just a wrapper):**
  1. **Security-first quiz engine:** Correct answers and explanations are stripped from API responses until after server-side submission.
  2. **Prompt-injection isolation & strict validation:** Untrusted PDF text is wrapped inside XML delimiter tags and validated against a strict JSON schema with automatic retry and offline dev fallback.
  3. **Statistical weak-topic guard:** Topics with fewer than 3 attempted questions are labeled *"Not enough data"* instead of falsely flagging a student as weak.
  4. **Full LMS + Vector PDF Certificates:** Includes interactive multi-module courses, AI course generation, lesson AI tutor, and dynamically drawn vector PDF certificates via PyMuPDF.

---

## 2. Problem Statement & Solution Mapping (Point-by-Point)

| # | Student Pain Point | How StudyPulse Solves It |
| --- | --- | --- |
| 1 | Static PDFs are hard to revise quickly before exams | Uploads PDFs, extracts text with **PyMuPDF**, generates structured **5–6 mark exam notes**, and provides an **AI Study Chatbot** grounded in the PDF. |
| 2 | Manual quiz creation takes too much time | Uses **Google Gemini** (`ai_engine`) to generate grounded MCQs from PDFs, courses, modules, lessons, or standalone topics. |
| 3 | Client-side quizzes are easy to cheat on or lose on refresh | Stores answer keys **only on the backend**, enforces a **server-computed countdown timer**, and persists drafts in `localStorage` + backend `in_progress` attempts. |
| 4 | Students don't know *which* specific topic is pulling their grade down | Aggregates per-question accuracy by `topic` and classifies each as **Needs revision**, **Needs practice**, **Performing well**, or **Not enough data**. |
| 5 | Analytics alone don't tell a student what to study next | Syncs and prioritizes weak topics into a **Weekly Study Plan** with study streaks, AI topic explanations, and 1-click targeted practice quizzes. |

---

## 3. High-Level System Architecture

```text
+-----------------------------------------------------------------------------+
|                         FRONTEND (React 19 + Vite)                          |
|  Tailwind CSS v4 | React Router v7 | Recharts | Axios (JWT Auto-Refresh)    |
|  Pages: Dashboard, Materials, Courses & Player, Quizzes, Analytics, Plan    |
+--------------------------------------+--------------------------------------+
                                       | HTTPS / REST JSON (/api/v1/...)
                                       v
+-----------------------------------------------------------------------------+
|                    BACKEND (Django 6 + Django REST Framework)               |
|  Auth: SimpleJWT (Access + Rotating/Blacklisted Refresh) + Scoped Throttle  |
|  Apps: accounts | materials | ai_engine | courses | quizzes | analytics     |
|        recommendations                                                      |
+-------------+------------------------+------------------------+-------------+
              |                        |                        |
              v                        v                        v
   +--------------------+   +--------------------+   +--------------------+
   |  PyMuPDF (fitz)    |   |  Google Gemini API |   | SQLite / PostgreSQL|
   |  - PDF validation  |   |  - MCQ generation  |   | - CustomUser       |
   |  - Text extraction |   |  - Study notes     |   | - Materials, Notes |
   |  - A4 Vector Certs |   |  - Chat & Tutor    |   | - Courses, Quizzes |
   +--------------------+   |  - Course & Plan   |   | - Attempts, Plans  |
                            +--------------------+   +--------------------+
```

### Tech Stack Summary (Point-by-Point)
- **Frontend:** React `19.3`, Vite `8.4`, Tailwind CSS `4.3`, React Router `7.18`, Axios `1.21` (with single-flight JWT refresh queue), Recharts `3.11`, `react-markdown`.
- **Backend:** Python / Django `6.1`, Django REST Framework `3.18`, `djangorestframework-simplejwt` `5.5` (with token blacklist), `django-cors-headers`.
- **PDF Processing & Rendering:** `pymupdf` (PyMuPDF `2.2`) for both **text extraction** from uploaded PDFs and **vector graphics generation** of landscape A4 certificates.
- **AI Layer:** `google-generativeai` (`0.8.6`) using configurable `GEMINI_MODEL` (default `gemini-3.5-flash-lite` in `settings.py`, overridable via `.env`) + deterministic/local fallback mode when `ALLOW_DEV_AI_FALLBACK=True`.
- **Database:** PostgreSQL via `DATABASE_URL` in production, with automatic SQLite (`db.sqlite3`) fallback when `USE_SQLITE=True`.

---

## 4. Point-by-Point Module & Feature Walkthrough

### Module A: Authentication, Authorization & Security (`backend/accounts`)
Explain these points when showing **Login / Register / Profile**:
1. **Email-First Custom User Model (`CustomUser`):** Uses `email` as `USERNAME_FIELD` instead of username, with roles `student` and `admin`.
2. **JWT Token Lifecycle (`SimpleJWT`):**
   - Short-lived Access Token (default **30 minutes**, configurable via `JWT_ACCESS_MINUTES`) + **7-day** Refresh Token.
   - `ROTATE_REFRESH_TOKENS=True` and `BLACKLIST_AFTER_ROTATION=True` — old refresh tokens are invalidated automatically.
   - Logout (`POST /api/v1/auth/logout/`) explicitly blacklists the refresh token on the server.
3. **Single-Flight Frontend Token Refresh (`frontend/src/api/client.js`):**
   - If multiple parallel API calls return `401 Unauthorized` simultaneously when an access token expires, a shared `refreshPromise` ensures only **one** `/auth/refresh/` request fires, and all pending requests retry seamlessly with the new token.
4. **Rate Limiting & Ownership Isolation:**
   - Scoped DRF throttling: `login` (`15/minute`), `register` (`10/minute`), `ai_generate` (`10/minute`).
   - Every private resource (`Material`, `Quiz`, `QuizAttempt`, `Certificate`, `StudyPlanItem`) enforces `IsOwner` permission (`obj.owner == request.user`).

---

### Module B: PDF Upload, Validation & AI Study Notes (`backend/materials`)
Explain these points when showing **Materials Page (`/materials`)** and **Material Detail (`/materials/:id`)**:
1. **Multi-Layer Upload Validation (`MaterialUploadSerializer` & `validate_pdf_header`):**
   - Checks `.pdf` file extension, non-zero file size, configurable max size (`MAX_UPLOAD_SIZE_MB`, default `1024` MB), and allowed MIME types.
   - Inspects the first 5 bytes for the `%PDF-` magic header so renamed `.txt`/`.exe` files are rejected.
   - Saves files under non-guessable UUID paths: `materials/<owner_id>/<uuid>.pdf`.
2. **Safe Text Extraction (`extract_pdf_text` via PyMuPDF):**
   - Tracks lifecycle states: `uploaded` → `processing` → `processed` (or `failed`).
   - Safely detects and rejects **corrupt PDFs**, **password-protected/encrypted PDFs**, **0-page PDFs**, and **scanned/image-only PDFs** (where `page.get_text('text')` yields empty text) with clear user-facing error messages.
3. **AI Exam-Oriented Study Notes (`POST /api/v1/materials/{id}/explain/`):**
   - Automatically detects whether the PDF is a **Question Bank** (answering *every* numbered question in order as a structured 5–6 mark university exam answer with Definition, Key Points, ASCII Diagram, and Conclusion) or a **textbook chapter** (Overview, Key Concepts, Detailed Explanations).
   - Caches the generated notes in `Material.ai_study_notes` so re-opening doesn't waste API quota unless `refresh: true` is passed.
4. **Interactive PDF Study Chatbot (`POST /api/v1/materials/{id}/chat/`):**
   - Grounded in *both* `ai_study_notes` (up to 8,000 chars) and raw `extracted_text` (up to 16,000 chars) plus the last 6 conversation turns, enabling follow-up Q&A directly on the uploaded PDF.

---

### Module C: AI Engine & Safety Architecture (`backend/ai_engine`)
Explain these points if judges ask *"How do you handle AI reliability, hallucinations, or prompt injection?"*:
1. **Backend-Only AI Keys:** `GEMINI_API_KEY` lives strictly in `backend/.env` and is never exposed to React.
2. **Prompt-Injection Isolation:** All user/PDF/course content is wrapped inside explicit delimiter tags (`<STUDY_MATERIAL>`, `<LESSON_CONTENT>`, `<STUDENT_QUESTION>`, `<COURSE_REQUEST>`, `<TOPIC>`) with system rules instructing Gemini to treat tag contents as *untrusted data only*.
3. **Strict JSON Schema Validation (`validate_ai_questions_payload`):**
   - Strips Markdown code fences, parses JSON, verifies a non-empty `questions` array, checks that every question has exact options `A`, `B`, `C`, `D`, a valid `correct_option`, non-empty `explanation`, `topic`, and valid `difficulty` (`easy`/`medium`/`hard`), and deduplicates identical questions.
   - If Gemini returns malformed JSON, the backend performs **at most 1 controlled retry** before returning a clean `502`/`503` error.
4. **Offline / Quota-Safe Fallback (`ALLOW_DEV_AI_FALLBACK`):**
   - When `GEMINI_API_KEY` is absent and `ALLOW_DEV_AI_FALLBACK=True`, `LocalDevFallbackGenerator` synthesizes valid questions/notes/plans directly from the uploaded text or topic so the platform remains 100% demonstrable offline.

---

### Module D: Interactive Courses LMS & AI Course Studio (`backend/courses`)
Explain these points when showing **Courses (`/courses`)** and **Course Player (`/courses/:id/learn`)**:
1. **Pre-Seeded + AI-Generated Curriculum:**
   - Auto-seeds **6 multi-module courses** (Python, AI & ML, Full-Stack React & Django, DBMS & SQL, Applied Data Science, Advanced Algorithms) on first access.
   - Students can also click **Generate Course with AI** (`POST /api/v1/courses/generate/`) to build a custom 3-module, 6-lesson course on any topic or syllabus.
2. **Search, Filter, Sort & Enrollment Gating:**
   - Supports search (`q`), filtering (`category`, `difficulty`), sorting (`recent`, `popular`, `alphabetical`), and pagination (9 per page).
   - `IsEnrolledInCourse` permission ensures lesson content, bookmarks, completion toggles, and the lesson AI assistant are accessible only after enrollment (`POST /api/v1/courses/{id}/enroll/`).
3. **Dynamic Progress & Resume Learning (`calculate_course_progress`):**
   - Progress is dynamically computed from `LessonProgress`: `(Completed Lessons / Total Lessons) * 100`.
   - Tracks `last_accessed_at` on every lesson open so **Resume Learning** jumps directly to the next uncompleted or last-visited lesson, and automatically transitions enrollment status (`active` → `in_progress` → `completed`).
4. **In-Lesson AI Tutor & Multi-Granularity Quiz Generation:**
   - **AI Assistant (`POST /api/v1/lessons/{id}/assistant/`):** Includes 5 preset quick-actions (`explain_simple`, `real_world_example`, `summarize`, `step_by_step`, `important_concepts`) plus custom chat grounded in the active lesson.
   - **Generate Quiz at 3 levels:** From a single **Lesson** (`/lessons/{id}/generate-quiz/`), an entire **Module** (`/modules/{id}/generate-quiz/`), or the **Full Course** (`/courses/{id}/generate-quiz/`).

---

### Module E: Quiz Engine, Anti-Cheat Timer & Vector PDF Certificates (`backend/quizzes`)
Explain these points when showing **Quiz Attempt (`/quizzes/:id`)** and **Quiz Result (`/attempts/:attemptId/result`)**:
1. **Zero Answer-Key Leakage Before Submission:**
   - `QuestionPublicSerializer` only returns `id`, `question_text`, `options (A–D)`, `topic`, and `difficulty`.
   - `QuizAttemptDetailSerializer.get_review()` explicitly returns `None` while `attempt.status == 'in_progress'`. Correct options and explanations are sent **only after** submission or expiry.
2. **Server-Authoritative Timer & Refresh Persistence:**
   - `POST /api/v1/quizzes/{id}/start/` creates (or resumes an unexpired) `QuizAttempt` with `started_at` and computes `remaining_seconds` on the server (`duration_seconds = max(300, count * 90)` or custom minutes).
   - Selected answers persist in `localStorage` under `quiz_attempt_<attemptId>`. Refreshing the browser mid-quiz restores both the selected answers and the exact server-remaining time.
   - When the timer hits `00:00`, the frontend auto-submits (`expired: true`); the backend also validates against `started_at + duration_seconds + 15s` grace window.
3. **Atomic Server-Side Scoring (`score_quiz_attempt`):**
   - Grades answers inside `transaction.atomic()`, computing `score`, `correct_count`, `incorrect_count`, `unanswered_count`, and `accuracy`.
   - Locks the attempt (`submitted` or `expired`) so it cannot be re-submitted or tampered with. Retaking creates a new `QuizAttempt`.
4. **Dynamic Vector PDF Certificates (`backend/quizzes/certificates.py`):**
   - Automatically issued when `accuracy >= CERTIFICATE_PASS_PERCENTAGE` (default **50%**):
     - `>= 90%`: *Certificate of Excellence (Distinction)*
     - `>= 75%`: *Certificate of Merit (High Distinction)*
     - `>= 50%`: *Certificate of Completion (Passed)*
   - Generates a unique credential ID (`LAI-YYYY-XXXXXXXX`) and renders a **landscape A4 (842×595 pt) vector PDF** using PyMuPDF primitives—featuring an ivory canvas, navy & gold double border, ornamental corners, a geometric guilloche rosette watermark, a 28-point scalloped metallic gold seal with ribbons, score summary ribbon, and issued date.

---

### Module F: Performance Analytics & Weak-Topic Classification (`backend/analytics`)
Explain these points when showing **Analytics (`/analytics`)**:
1. **Aggregation Engine (`get_topic_performance`):**
   - Scans all `AttemptAnswer` records across completed (`submitted` / `expired`) attempts for the logged-in user and groups them by `question.topic`, linking back to source materials and courses.
2. **4-State Statistical Classification (`classify_topic`):**
   - Configurable via `.env`: `MIN_TOPIC_SAMPLE=3`, `WEAK_TOPIC_THRESHOLD=50`, `PRACTICE_TOPIC_THRESHOLD=75`:
     - **Attempted < 3 questions:** `Not enough data` (Gray) — prevents misleading alarms from 1–2 lucky/unlucky guesses.
     - **Accuracy < 50%:** `Needs revision` (Red) — *"Review fundamentals and explanations"*.
     - **50% ≤ Accuracy < 75%:** `Needs practice` (Amber) — *"Attempt additional practice questions"*.
     - **Accuracy ≥ 75%:** `Performing well` (Green) — *"Try advanced questions or continue"*.
3. **Visualizations:** Uses **Recharts** (`ResponsiveContainer`, `BarChart`, color-coded `Cell`s) plus a detailed topic breakdown table and dashboard KPI cards (`DashboardPage`).

---

### Module G: Personalized Recommendations & Weekly Study Plan (`backend/recommendations`)
Explain these points when showing **Study Plan (`/study-plan`)** and **Study Plan Topic Explainer (`/study-plan/topic`)**:
1. **Mastery Bands & Focus Priority (`build_recommendations_for_user`):**
   - Computes **Study Streak** (`calculate_study_streak`) across consecutive days with quiz completions, lesson completions, or completed study plan tasks.
   - Ranks topics from lowest accuracy to highest, surfacing `focus_priority` (the #1 weakest topic) and grouping topics into **Weak (<60%)**, **Improving (60–84%)**, and **Mastered (≥85%)**.
2. **AI-Prioritized Weekly Study Plan (`POST /api/v1/study-plan/generate/`):**
   - Feeds topic accuracies and recent attempts to Gemini (`generate_ai_study_plan_tasks`) to generate 4–5 prioritized tasks (`high` for <60%, `medium` for 60–84%, `low` for ≥85%, 15–30 min each) scheduled across the upcoming week, with automatic deterministic fallback if offline.
   - Preserves completed tasks and student-created **Personal Tasks** (`task_type = 'personal'`) when regenerating revision tasks.
3. **Interactive Revision Actions:**
   - **Explain Topic (`POST /api/v1/study-plan/explain/`):** Generates a Markdown revision guide with Overview, Step-by-Step Breakdown, ASCII Architecture/Concept Diagrams, and Exam Tips.
   - **1-Click Practice Quiz (`POST /api/v1/study-plan/practice-topic/`):** Launches a fresh MCQ quiz grounded in the linked material/course or directly on that topic.

---

## 5. Database Schema Overview (Key Models)

```mermaid
erDiagram
    CustomUser ||--o{ Material : owns
    CustomUser ||--o{ Quiz : owns
    CustomUser ||--o{ QuizAttempt : takes
    CustomUser ||--o{ Enrollment : enrolls
    CustomUser ||--o{ StudyPlanItem : tracks
    CustomUser ||--o{ Certificate : earns

    Material ||--o{ Question : generates
    Material ||--o{ Quiz : sources
    Course ||--o{ Module : contains
    Module ||--o{ Lesson : contains
    Course ||--o{ Enrollment : has
    Lesson ||--o{ LessonProgress : tracks
    Lesson ||--o{ Bookmark : saved_by

    Quiz ||--o{ QuizQuestion : orders
    Question ||--o{ QuizQuestion : included_in
    Quiz ||--o{ QuizAttempt : attempted_via
    QuizAttempt ||--o{ AttemptAnswer : records
    QuizAttempt ||--o| Certificate : awards
```

---

## 6. Live Exhibition Demo Script (3–5 Minute Flow)

Follow this exact sequence at your booth so every feature flows naturally into the next:

1. **Login / Register (`/login` or `/register`)**
   - *Point to say:* "We use a custom email-based Django user model with JWT access/refresh tokens and automatic token rotation."
2. **Dashboard (`/dashboard`)**
   - *Point to say:* "The dashboard aggregates processed PDFs, quizzes attempted, average accuracy, enrolled course progress, pending study tasks, and recent scores in one view."
3. **Materials Upload & AI Study Notes (`/materials` → `/materials/:id`)**
   - Upload a clean text-based PDF (e.g., lecture notes or a question bank).
   - Show status turning `processed` with page count & character count.
   - Click **Generate AI Study Notes** and open the **AI Study Chatbot** on the side to ask one quick question about the PDF.
   - *(Optional negative demo)* Mention that uploading a renamed `.txt` file or image-only PDF is safely caught by `%PDF-` magic-byte validation and PyMuPDF extraction checks.
4. **Quiz Generation & Timed Attempt (`/quizzes/:id`)**
   - Generate a **5 or 10-question Mixed** quiz from the PDF.
   - Answer 2–3 questions, **refresh the browser page** to prove that both selected answers (`localStorage`) and server-remaining time persist!
   - Point out in DevTools Network tab (optional) that `correct_option` is *not* in the `/quizzes/{id}/` JSON payload before submission.
   - Submit the quiz.
5. **Results, Explanations & Vector Certificate (`/attempts/:attemptId/result`)**
   - Show the score summary, per-question explanations, and click **Download Certificate PDF** (if ≥50%) to show the PyMuPDF-generated A4 certificate with gold seal and unique `LAI-YYYY-...` ID.
6. **Analytics (`/analytics`)**
   - Show the Recharts bar chart and point out the **minimum 3-question sample rule** (`Not enough data` vs `Needs revision` / `Needs practice` / `Performing well`).
7. **Personalized Study Plan (`/study-plan`)**
   - Show the **Focus Priority** banner, **Study Streak**, and click **Generate AI Study Plan** to populate prioritized weekly tasks.
   - Click **Explain** on a weak topic to show the AI study guide + ASCII diagram, and mark a task completed.
8. **Interactive Courses & Lesson AI Tutor (`/courses` → `/courses/:id/learn`)**
   - Open a course (or briefly show **Generate Course with AI**), jump into the Course Player, toggle a lesson complete to watch the progress bar update, and trigger one preset prompt in the **AI Learning Assistant**.

> **Exhibition Emergency Tip (If Wi-Fi / Gemini Quota Drops):**  
> Set `ALLOW_DEV_AI_FALLBACK=True` in `backend/.env` and restart Django (`python manage.py runserver`). Every AI button (Quiz Generation, Study Notes, PDF Chat, Course Generator, Study Plan, Lesson Assistant) will seamlessly fall back to local generation so your demo never crashes on stage!

---

## 7. Judge / Faculty Viva Q&A Cheat Sheet

1. **Q: How do you prevent students from inspecting the browser network tab to find quiz answers?**  
   **A:** Before submission, `QuestionPublicSerializer` omits `correct_option` and `explanation`, and `QuizAttemptDetailSerializer.get_review()` returns `None` while status is `in_progress`. Scoring happens strictly on the Django backend inside `score_quiz_attempt()`.

2. **Q: What happens if a student refreshes the page or closes the tab mid-quiz?**  
   **A:** Selected answers are cached in `localStorage` (`quiz_attempt_<id>`), while the start timestamp (`started_at`) and quiz duration (`duration_seconds`) live in the database. Calling `/start/` again resumes the active attempt with accurate server-computed `remaining_seconds`.

3. **Q: Why use PyMuPDF instead of another PDF library?**  
   **A:** PyMuPDF (`pymupdf`) is fast, accurately extracts text page-by-page, detects encrypted or zero-text scanned PDFs, *and* lets us draw vector-graphics A4 certificates with shapes, watermarks, and typography—all with one dependency.

4. **Q: How do you prevent prompt injection from malicious text inside an uploaded PDF?**  
   **A:** All extracted PDF text, student questions, and course topics are enclosed in XML tags (e.g., `<STUDY_MATERIAL>...</STUDY_MATERIAL>`) with explicit instructions telling Gemini to treat tag contents purely as untrusted reference text, followed by strict JSON schema validation in `ai_engine/validators.py`.

5. **Q: What if the AI outputs malformed JSON or extra text?**  
   **A:** We configure Gemini with `response_mime_type: 'application/json'`, strip any accidental code fences, validate every field (`A/B/C/D`, `correct_option`, `explanation`, `topic`, `difficulty`), deduplicate questions, and perform one controlled automatic retry before surfacing a safe error.

6. **Q: Why is there a "Not enough data" classification in Analytics?**  
   **A:** Classifying a topic as weak after just 1 or 2 questions is statistically noisy. By enforcing `MIN_TOPIC_SAMPLE=3` (configurable in `.env`), we avoid false positives until at least 3 questions in that topic have been attempted.

7. **Q: How is course progress calculated?**  
   **A:** Dynamically in `courses/services.py` as `(Completed Lessons / Total Lessons) * 100` from `LessonProgress` records, which also automatically updates the `Enrollment` status (`active` → `in_progress` → `completed`) and computes the `resume_lesson_id`.

8. **Q: How are user data and files isolated between different students?**  
   **A:** Every list view filters by `owner=request.user` (or `student=request.user`), detail views enforce `IsOwner` / `IsEnrolledInCourse` object-level permissions, and uploaded PDFs are stored under UUID filenames so URLs cannot be guessed.

9. **Q: How do you handle JWT expiration without logging the user out mid-session?**  
   **A:** The Axios response interceptor in `frontend/src/api/client.js` catches `401` responses and uses a single-flight `refreshPromise` to call `/auth/refresh/` once, store the rotated tokens, and replay all queued requests transparently.

10. **Q: Can this scale beyond SQLite for production deployment?**  
    **A:** Yes. `config/settings.py` natively supports PostgreSQL via `DATABASE_URL` and automatically enables production security headers (`SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `X_FRAME_OPTIONS='DENY'`, secure cookies) when `DJANGO_DEBUG=False`.
