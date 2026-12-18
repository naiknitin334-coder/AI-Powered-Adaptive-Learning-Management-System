# AI-Powered Personalized Learning and Assessment Platform

A full-stack educational web application built with **React (Vite + Tailwind CSS)** and **Django + Django REST Framework** that converts student-uploaded PDF study materials into AI-generated MCQ quizzes, evaluates attempts on the backend, tracks topic-level performance, and builds a personalized weekly study plan.

---

## Key Features

- **Authentication & Authorization:** Custom email-based user model (`accounts.CustomUser`), JWT access & refresh tokens with blacklisting on logout, profile viewing/editing, and strict object-level ownership enforcement.
- **PDF Material Ingestion:** Upload text-based PDFs (up to 10 MB), validate extension + `%PDF-` magic header + size, extract text via PyMuPDF (`pymupdf`), and surface clear status (`uploaded`, `processing`, `processed`, `failed`). Encrypted, corrupt, or image-only/scanned PDFs are rejected safely.
- **AI MCQ Generation (Backend-Only):** Google Gemini integration (`ai_engine`) with source-grounded prompting, untrusted-text isolation, strict JSON schema validation, single controlled retry on invalid output, configurable model/timeouts, and rate limiting.
- **Quiz Experience & Server-Side Scoring:** Single-question navigation, answered/unanswered indicator grid, countdown timer with auto-submit on expiry, `localStorage` + server resume on refresh, and server-side scoring. **Correct answers and explanations are never sent to the browser before submission.**
- **Performance Analytics & Weak-Topic Detection:** Topic-level aggregation using configurable thresholds (`WEAK_TOPIC_THRESHOLD=50`, `PRACTICE_TOPIC_THRESHOLD=75`, `MIN_TOPIC_SAMPLE=3`) with Recharts visualizations and explicit distinction between *"Not enough data"* and *"Needs revision"*.
- **Personalized Recommendations & Study Plan:** Rule-based recommendations linked to the student's uploaded materials plus a trackable weekly checklist (`pending` / `completed`).
- **Django Admin:** Registered models for users, materials, questions, quizzes, attempts, and study-plan items restricted to staff/superusers.

---

## Project Structure

```text
mini-project/
├── backend/
│   ├── config/             # Django settings, root URLs, ASGI/WSGI
│   ├── accounts/           # CustomUser, JWT auth, profile, permissions
│   ├── materials/          # PDF upload, validation, PyMuPDF extraction
│   ├── ai_engine/          # Gemini client, prompt grounding, JSON schema validator
│   ├── quizzes/            # Question, Quiz, QuizAttempt, AttemptAnswer, scoring
│   ├── analytics/          # Overview & topic-level aggregation
│   ├── recommendations/    # Rule-based recommendations & StudyPlanItem
│   ├── manage.py
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/
│   │   ├── api/            # Axios client with JWT refresh interceptor
│   │   ├── components/     # Common UI components & AppLayout/Navbar
│   │   ├── contexts/       # AuthContext
│   │   ├── pages/          # Login, Register, Dashboard, Materials, Quiz, Analytics, StudyPlan, Profile
│   │   └── routes/         # Protected & public React Router routes
│   ├── package.json
│   └── .env.example
├── docs/
│   └── demo-guide.md
└── README.md
```

---

## Setup & Installation

### 1. Backend Setup (Django + DRF)

```bash
cd backend
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
copy .env.example .env   # Or cp .env.example .env on macOS/Linux
```

#### Configure `backend/.env`

1. Set a secure `DJANGO_SECRET_KEY`.
2. **Database:**
   - **PostgreSQL (recommended):** Ensure PostgreSQL is running and set `DATABASE_URL=postgresql://postgres:password@localhost:5432/learning_platform`.
   - **Local Dev without PostgreSQL:** Uncomment `USE_SQLITE=True` in `backend/.env` to use SQLite (`db.sqlite3`).
3. **Gemini API Key:**
   - Set `GEMINI_API_KEY=<your-real-key>` and `GEMINI_MODEL=gemini-2.0-flash`.
   - Never commit `.env` or expose `GEMINI_API_KEY` in frontend code.
   - If you are running locally without a Gemini key and want to test the UI offline, you may set `ALLOW_DEV_AI_FALLBACK=True` in `backend/.env` (the UI will display a notice indicating offline fallback mode).

#### Run Migrations & Create Admin User

```bash
python manage.py migrate
python manage.py createsuperuser
```

#### Start Backend Server

```bash
python manage.py runserver
```

The API will be available at `http://localhost:8000/api/v1/` and Django Admin at `http://localhost:8000/admin/`.

---

### 2. Frontend Setup (React + Vite + Tailwind CSS)

```bash
cd frontend
npm install
copy .env.example .env   # Or cp .env.example .env on macOS/Linux
npm run dev
```

The frontend runs at `http://localhost:5173`.

---

## Running Tests & Quality Checks

### Backend Tests

```bash
cd backend
venv\Scripts\python manage.py test
```

### Frontend Build & Lint

```bash
cd frontend
npm run build
npm run lint
```

---

## Refresh & Re-Entry Behavior (Quizzes)

- When a student starts a quiz (`POST /api/v1/quizzes/{id}/start/`), a `QuizAttempt` is created with `started_at` and server-computed `remaining_seconds`.
- Selected options are saved in `localStorage` under `quiz_attempt_<attemptId>`.
- If the student refreshes or re-enters an unexpired `in_progress` attempt, the backend resumes the active attempt with accurate remaining server time and restores their selected answers.
- Once submitted (`submitted` or `expired`), the attempt is locked and cannot be re-scored. Choosing **Retake Quiz** explicitly starts a new `QuizAttempt`.

---

## API Overview (`/api/v1/`)

| Method | Endpoint | Purpose |
| ------ | -------- | ------- |
| POST | `/auth/register/` | Register a student account |
| POST | `/auth/login/` | Obtain JWT access & refresh tokens |
| POST | `/auth/refresh/` | Refresh access token |
| POST | `/auth/logout/` | Blacklist refresh token |
| GET / PATCH | `/auth/me/` | View or update own profile |
| GET / POST | `/materials/` | List own materials or upload a PDF |
| GET / DELETE | `/materials/{id}/` | View status/details or delete own material |
| POST | `/materials/{id}/generate-quiz/` | Generate AI MCQ quiz from processed material |
| GET | `/quizzes/` | List own quizzes |
| GET | `/quizzes/{id}/` | Get quiz questions (without answer keys) |
| POST | `/quizzes/{id}/start/` | Start or resume an attempt |
| POST | `/attempts/{id}/submit/` | Submit answers and score on server |
| GET | `/attempts/` | List own quiz attempt history |
| GET | `/attempts/{id}/` | View result and answer review (post-submission) |
| GET | `/analytics/overview/` | Dashboard summary metrics |
| GET | `/analytics/topics/` | Topic-level accuracy & classification |
| GET | `/recommendations/` | Personalized recommendations |
| GET | `/study-plan/` | List weekly study plan items |
| POST | `/study-plan/sync/` | Sync study plan from latest analytics |
| PATCH | `/study-plan/{id}/` | Update study plan item status |
| GET | `/courses/` | List published interactive courses (search, filter, sort, paginate) |
| GET | `/courses/{id}/` | Retrieve course details & curriculum outline |
| POST | `/courses/{id}/enroll/` | Enroll authenticated student in course |
| GET | `/my-courses/` | List student's enrolled courses & resume progress |
| GET | `/courses/{id}/curriculum/` | Retrieve modules, lessons & completion flags |
| GET | `/courses/{id}/progress/` | Retrieve dynamic course progress |
| GET | `/lessons/{id}/` | Retrieve protected lesson content & record last access |
| POST | `/lessons/{id}/complete/` | Mark lesson completed & recalculate course progress |
| POST | `/lessons/{id}/bookmark/` | Toggle lesson bookmark |
| GET | `/my-bookmarks/` | List student's bookmarked lessons |
| GET | `/my-learning-progress/` | Overall course completion & course-wise quiz accuracy |
| POST | `/lessons/{id}/assistant/` | Context-aware Gemini AI learning assistant |
| POST | `/lessons/{id}/generate-quiz/` | Generate MCQ quiz from lesson |
| POST | `/modules/{id}/generate-quiz/` | Generate MCQ quiz from module |
| POST | `/courses/{id}/generate-quiz/` | Generate MCQ quiz from full course |
