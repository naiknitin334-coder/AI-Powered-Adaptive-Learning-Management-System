"""Multi-provider Job Search service with Adzuna, JSearch (RapidAPI), Remotive, and Demo Catalog."""
from abc import ABC, abstractmethod
import logging
import re
from typing import Any, Dict, List, Tuple
import httpx

from app.config import get_settings
from app.utils.rate_limit import TTLCache


logger = logging.getLogger(__name__)
_job_cache = TTLCache(default_ttl=600, max_items=128)


def _categorize_job(title: str, description: str, contract_type: str = "") -> Tuple[str, str, float]:
    """Return (job_type, experience_category, min_experience_years)."""
    blob = f"{title} {contract_type} {description[:500]}".lower()
    if any(k in blob for k in ["intern", "internship", "trainee", "summer analyst"]):
        return "Internship", "Internship", 0.0
    if any(k in blob for k in ["fresher", "entry level", "entry-level", "junior", "graduate", "0-1 year", "0-2 year", "new grad"]):
        return "Full-time", "Fresher", 0.0
    m = re.search(r"(\d+)\s*\+?\s*years?", blob)
    if m:
        yrs = float(m.group(1))
        if yrs >= 2:
            return contract_type or "Full-time", "Experienced", yrs
    return contract_type or "Full-time", "Fresher", 0.5


class BaseJobProvider(ABC):
    name: str

    @abstractmethod
    def is_available(self) -> bool:
        pass

    @abstractmethod
    def search(self, query: str, location: str, limit: int) -> List[Dict[str, Any]]:
        pass


class AdzunaProvider(BaseJobProvider):
    name = "adzuna"

    def is_available(self) -> bool:
        return get_settings().adzuna_enabled

    def search(self, query: str, location: str, limit: int) -> List[Dict[str, Any]]:
        settings = get_settings()
        url = f"https://api.adzuna.com/v1/api/jobs/{settings.ADZUNA_COUNTRY}/search/1"
        params = {
            "app_id": settings.ADZUNA_APP_ID,
            "app_key": settings.ADZUNA_APP_KEY,
            "results_per_page": min(limit, 30),
            "what": query or "software developer",
            "content-type": "application/json",
        }
        if location:
            params["where"] = location

        with httpx.Client(timeout=15.0) as client:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()

        results = []
        for item in data.get("results", []):
            title = item.get("title", "Software Engineer")
            desc = item.get("description", "")
            loc_name = (item.get("location") or {}).get("display_name", location or "India")
            sal_min = item.get("salary_min")
            sal_max = item.get("salary_max")
            sal = f"{int(sal_min):,} - {int(sal_max):,}" if sal_min and sal_max else "Not Disclosed"
            jtype, exp_cat, min_exp = _categorize_job(title, desc, item.get("contract_type", ""))
            results.append({
                "external_id": f"adzuna_{item.get('id')}",
                "source_provider": self.name,
                "title": title,
                "company": (item.get("company") or {}).get("display_name", "Hiring Company"),
                "location": loc_name,
                "is_remote": "remote" in (title + " " + loc_name + " " + desc).lower(),
                "job_type": jtype,
                "experience_category": exp_cat,
                "min_experience_years": min_exp,
                "salary_display": sal,
                "apply_url": item.get("redirect_url", ""),
                "description": desc,
                "posted_at": str(item.get("created", ""))[:10],
            })
        return results


class JSearchProvider(BaseJobProvider):
    name = "jsearch"

    def is_available(self) -> bool:
        return get_settings().jsearch_enabled

    def search(self, query: str, location: str, limit: int) -> List[Dict[str, Any]]:
        settings = get_settings()
        url = "https://jsearch.p.rapidapi.com/search"
        q_str = f"{query or 'software intern'} {location}".strip()
        headers = {
            "X-RapidAPI-Key": settings.RAPIDAPI_KEY,
            "X-RapidAPI-Host": "jsearch.p.rapidapi.com",
        }
        params = {"query": q_str, "page": "1", "num_pages": "1"}
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(url, headers=headers, params=params)
            resp.raise_for_status()
            data = resp.json()

        results = []
        for item in (data.get("data") or [])[:limit]:
            title = item.get("job_title", "Software Engineer")
            desc = item.get("job_description", "")
            city = item.get("job_city") or ""
            country = item.get("job_country") or ""
            loc_name = ", ".join([x for x in [city, country] if x]) or ("Remote" if item.get("job_is_remote") else "Unspecified")
            jtype, exp_cat, min_exp = _categorize_job(title, desc, item.get("job_employment_type", ""))
            sal_min = item.get("job_min_salary")
            sal_max = item.get("job_max_salary")
            curr = item.get("job_salary_currency") or ""
            sal = f"{curr} {sal_min}-{sal_max}".strip() if sal_min and sal_max else "Not Disclosed"
            results.append({
                "external_id": f"jsearch_{item.get('job_id')}",
                "source_provider": self.name,
                "title": title,
                "company": item.get("employer_name", "Hiring Organization"),
                "location": loc_name,
                "is_remote": bool(item.get("job_is_remote")),
                "job_type": jtype,
                "experience_category": exp_cat,
                "min_experience_years": min_exp,
                "salary_display": sal,
                "apply_url": item.get("job_apply_link", ""),
                "description": desc,
                "posted_at": str(item.get("job_posted_at_datetime_utc", ""))[:10],
            })
        return results


class RemotiveProvider(BaseJobProvider):
    name = "remotive"

    def is_available(self) -> bool:
        return bool(get_settings().ENABLE_REMOTIVE_PUBLIC_API)

    def search(self, query: str, location: str, limit: int) -> List[Dict[str, Any]]:
        url = "https://remotive.com/api/remote-jobs"
        params = {"search": query or "software", "limit": min(limit, 25)}
        with httpx.Client(timeout=15.0) as client:
            resp = client.get(url, params=params)
            resp.raise_for_status()
            data = resp.json()

        results = []
        for item in (data.get("jobs") or [])[:limit]:
            title = item.get("title", "Remote Developer")
            raw_desc = re.sub(r"<[^>]+>", " ", item.get("description", ""))
            desc = re.sub(r"\s+", " ", raw_desc).strip()
            jtype, exp_cat, min_exp = _categorize_job(title, desc, item.get("job_type", ""))
            results.append({
                "external_id": f"remotive_{item.get('id')}",
                "source_provider": self.name,
                "title": title,
                "company": item.get("company_name", "Remote Company"),
                "location": item.get("candidate_required_location", "Remote"),
                "is_remote": True,
                "job_type": jtype,
                "experience_category": exp_cat,
                "min_experience_years": min_exp,
                "salary_display": item.get("salary") or "Not Disclosed",
                "apply_url": item.get("url", ""),
                "description": desc[:5000],
                "posted_at": str(item.get("publication_date", ""))[:10],
            })
        return results


DEMO_JOBS_CATALOG: List[Dict[str, Any]] = [
    {
        "external_id": "demo_aiml_intern_01",
        "source_provider": "demo_catalog",
        "title": "AI / Machine Learning Intern",
        "company": "NeuralPulse Labs",
        "location": "Bengaluru, India (Hybrid)",
        "is_remote": False,
        "job_type": "Internship",
        "experience_category": "Internship",
        "min_experience_years": 0.0,
        "salary_display": "INR 35,000 / month",
        "apply_url": "https://example.com/careers/neuralpulse-aiml-intern",
        "posted_at": "2026-12-10",
        "description": (
            "NeuralPulse Labs is seeking final-year B.Tech/M.Tech students for a 6-month AI/ML Internship. "
            "Responsibilities: Build and evaluate NLP and RAG pipelines using Python, PyTorch, Hugging Face, and Gemini/LLM APIs; "
            "design REST endpoints with FastAPI; preprocess datasets using Pandas, NumPy, and SQL. "
            "Required Skills: Python, Machine Learning, NLP, SQL, Git. "
            "Preferred Skills: PyTorch, FastAPI, Docker, Generative AI. "
            "Qualifications: Pursuing B.Tech/B.E in CS, AI/ML, or Data Science with strong DSA fundamentals."
        ),
    },
    {
        "external_id": "demo_fullstack_fresher_02",
        "source_provider": "demo_catalog",
        "title": "Junior Full-Stack Engineer (React + FastAPI)",
        "company": "CloudScale Systems",
        "location": "Hyderabad, India",
        "is_remote": False,
        "job_type": "Full-time",
        "experience_category": "Fresher",
        "min_experience_years": 0.0,
        "salary_display": "INR 8.5 - 12 LPA",
        "apply_url": "https://example.com/careers/cloudscale-fullstack",
        "posted_at": "2026-12-09",
        "description": (
            "Join CloudScale Systems as a Junior Full-Stack Engineer building SaaS analytics dashboards. "
            "Responsibilities: Develop responsive UI modules in React, TypeScript, and Tailwind CSS; "
            "build scalable REST APIs using Python FastAPI and PostgreSQL; write unit tests and collaborate via Git. "
            "Required Skills: React, JavaScript, Python, FastAPI, SQL, HTML/CSS, Git. "
            "Preferred Skills: TypeScript, Docker, AWS. "
            "Qualifications: 0-1 years experience; B.Tech/BCA/MCA graduates welcome."
        ),
    },
    {
        "external_id": "demo_genai_intern_03",
        "source_provider": "demo_catalog",
        "title": "Agentic AI & LLM Engineering Intern",
        "company": "Veloce AI",
        "location": "Remote",
        "is_remote": True,
        "job_type": "Internship",
        "experience_category": "Internship",
        "min_experience_years": 0.0,
        "salary_display": "INR 40,000 / month",
        "apply_url": "https://example.com/careers/veloce-agentic-intern",
        "posted_at": "2026-12-11",
        "description": (
            "Build multi-agent workflows and tool-using AI assistants at Veloce AI. "
            "Responsibilities: Implement structured prompting, agent orchestration with Python and LangGraph/FastAPI, "
            "and evaluate LLM output quality. "
            "Required Skills: Python, Generative AI, NLP, FastAPI, Git. "
            "Preferred Skills: React, Docker, GCP, Communication. "
            "Qualifications: College students with demonstrable AI/LLM projects on GitHub."
        ),
    },
    {
        "external_id": "demo_data_analyst_04",
        "source_provider": "demo_catalog",
        "title": "Data Science & Analytics Trainee",
        "company": "FinSight Analytics",
        "location": "Pune, India",
        "is_remote": False,
        "job_type": "Internship",
        "experience_category": "Internship",
        "min_experience_years": 0.0,
        "salary_display": "INR 28,000 / month",
        "apply_url": "https://example.com/careers/finsight-data-trainee",
        "posted_at": "2026-12-08",
        "description": (
            "Work with product and risk teams to transform financial telemetry into predictive models. "
            "Responsibilities: Write complex SQL queries, clean data with Pandas/NumPy, build ML classification baselines, "
            "and present insights clearly to stakeholders. "
            "Required Skills: Python, SQL, Data Analysis, Machine Learning, Communication. "
            "Preferred Skills: AWS, Git, Deep Learning. "
            "Qualifications: Strong statistical reasoning and B.Tech/B.Sc/M.Sc background."
        ),
    },
    {
        "external_id": "demo_backend_sde_05",
        "source_provider": "demo_catalog",
        "title": "Software Development Engineer - Backend (Fresher)",
        "company": "NexaPay Technologies",
        "location": "Bengaluru, India",
        "is_remote": False,
        "job_type": "Full-time",
        "experience_category": "Fresher",
        "min_experience_years": 0.0,
        "salary_display": "INR 10 - 14 LPA",
        "apply_url": "https://example.com/careers/nexapay-sde-backend",
        "posted_at": "2026-12-07",
        "description": (
            "Build high-throughput payment microservices and developer APIs. "
            "Responsibilities: Implement clean API services in Python (FastAPI/Django) or Java, optimize PostgreSQL queries, "
            "containerize services with Docker, and apply strong Data Structures & Algorithms. "
            "Required Skills: Data Structures & Algorithms, Python, SQL, Git, Linux. "
            "Preferred Skills: FastAPI, Docker, AWS, Java. "
            "Qualifications: 2025/2026/2027 Computer Science graduates with strong problem solving."
        ),
    },
    {
        "external_id": "demo_frontend_intern_06",
        "source_provider": "demo_catalog",
        "title": "Frontend Engineering Intern (React / TypeScript)",
        "company": "PixelCraft Studio",
        "location": "Remote",
        "is_remote": True,
        "job_type": "Internship",
        "experience_category": "Internship",
        "min_experience_years": 0.0,
        "salary_display": "INR 25,000 / month",
        "apply_url": "https://example.com/careers/pixelcraft-frontend",
        "posted_at": "2026-12-11",
        "description": (
            "Craft modern SaaS user interfaces with smooth animations, dark/light themes, and data visualizations. "
            "Responsibilities: Build reusable React components, integrate REST APIs, and optimize Lighthouse performance. "
            "Required Skills: React, JavaScript, TypeScript, HTML/CSS, Git. "
            "Preferred Skills: Node.js, Communication. "
            "Qualifications: Portfolio or GitHub demonstrating clean React UI work."
        ),
    },
    {
        "external_id": "demo_cloud_devops_07",
        "source_provider": "demo_catalog",
        "title": "Cloud & DevOps Associate Engineer",
        "company": "InfraGrid Cloud",
        "location": "Mumbai, India",
        "is_remote": False,
        "job_type": "Full-time",
        "experience_category": "Fresher",
        "min_experience_years": 0.0,
        "salary_display": "INR 7 - 10 LPA",
        "apply_url": "https://example.com/careers/infragrid-devops",
        "posted_at": "2026-12-06",
        "description": (
            "Automate CI/CD pipelines, container deployments, and cloud monitoring. "
            "Responsibilities: Manage Docker containers, write Python/Bash automation scripts, configure AWS/GCP workloads, "
            "and ensure high availability on Linux servers. "
            "Required Skills: Linux, Docker, Git, Python, AWS. "
            "Preferred Skills: GCP, SQL, Communication. "
            "Qualifications: Freshers with cloud certifications or hands-on homelab/deployment projects."
        ),
    },
    {
        "external_id": "demo_ml_engineer_exp_08",
        "source_provider": "demo_catalog",
        "title": "Machine Learning Engineer (2+ Years)",
        "company": "Aether Vision AI",
        "location": "Delhi NCR, India",
        "is_remote": False,
        "job_type": "Full-time",
        "experience_category": "Experienced",
        "min_experience_years": 2.0,
        "salary_display": "INR 18 - 25 LPA",
        "apply_url": "https://example.com/careers/aether-ml-eng",
        "posted_at": "2026-12-05",
        "description": (
            "Productionize computer vision and multimodal deep learning models at scale. "
            "Responsibilities: Train PyTorch/TensorFlow models, serve inference via FastAPI + Docker on AWS, "
            "and monitor drift. Requires 2+ years of industry ML deployment experience. "
            "Required Skills: Python, PyTorch, Deep Learning, Machine Learning, Docker, AWS. "
            "Preferred Skills: TensorFlow, FastAPI, Linux, Git. "
            "Qualifications: B.Tech/M.Tech with 2+ years production ML engineering experience."
        ),
    },
]


class DemoCatalogProvider(BaseJobProvider):
    name = "demo_catalog"

    def is_available(self) -> bool:
        return True

    def search(self, query: str, location: str, limit: int) -> List[Dict[str, Any]]:
        q_tokens = [t for t in re.split(r"\W+", (query or "").lower()) if t]
        loc_lower = (location or "").strip().lower()

        scored = []
        for job in DEMO_JOBS_CATALOG:
            blob = f"{job['title']} {job['company']} {job['description']} {job['job_type']}".lower()
            if loc_lower and loc_lower not in job["location"].lower() and not (loc_lower == "remote" and job["is_remote"]):
                continue
            hits = sum(1 for tok in q_tokens if tok in blob) if q_tokens else 1
            if q_tokens and hits == 0:
                continue
            scored.append((hits, dict(job)))

        if not scored and not loc_lower:
            scored = [(1, dict(j)) for j in DEMO_JOBS_CATALOG]

        scored.sort(key=lambda x: x[0], reverse=True)
        return [item for _, item in scored[:limit]]


class JobService:
    def __init__(self):
        self.adzuna = AdzunaProvider()
        self.jsearch = JSearchProvider()
        self.remotive = RemotiveProvider()
        self.demo = DemoCatalogProvider()

    def provider_status(self) -> Dict[str, Any]:
        return {
            "adzuna_configured": self.adzuna.is_available(),
            "jsearch_configured": self.jsearch.is_available(),
            "remotive_enabled": self.remotive.is_available(),
            "demo_catalog_available": True,
            "active_default_provider": (
                "adzuna" if self.adzuna.is_available()
                else "jsearch" if self.jsearch.is_available()
                else "remotive" if self.remotive.is_available()
                else "demo_catalog"
            ),
        }

    def search_jobs(
        self,
        query: str = "",
        location: str = "",
        company: str = "",
        job_type: str = "",
        experience_category: str = "",
        remote_only: bool = False,
        provider: str = "auto",
        limit: int = 20,
    ) -> Tuple[List[Dict[str, Any]], str]:
        cache_key = f"{provider}|{query}|{location}|{company}|{job_type}|{experience_category}|{remote_only}|{limit}".lower()
        cached = _job_cache.get(cache_key)
        if cached is not None:
            return cached

        raw_jobs: List[Dict[str, Any]] = []
        used_provider = "demo_catalog"

        try:
            if provider == "adzuna" and self.adzuna.is_available():
                raw_jobs = self.adzuna.search(query, location, limit)
                used_provider = "adzuna"
            elif provider == "jsearch" and self.jsearch.is_available():
                raw_jobs = self.jsearch.search(query, location, limit)
                used_provider = "jsearch"
            elif provider == "remotive" and self.remotive.is_available():
                raw_jobs = self.remotive.search(query, location, limit)
                used_provider = "remotive"
            elif provider == "auto":
                if self.adzuna.is_available():
                    raw_jobs = self.adzuna.search(query, location, limit)
                    used_provider = "adzuna"
                elif self.jsearch.is_available():
                    raw_jobs = self.jsearch.search(query, location, limit)
                    used_provider = "jsearch"
                elif self.remotive.is_available():
                    raw_jobs = self.remotive.search(query, location, limit)
                    used_provider = "remotive"
        except Exception as exc:
            logger.warning("External job provider '%s' failed (%s); falling back to demo_catalog", provider, exc)
            raw_jobs = []

        if not raw_jobs:
            raw_jobs = self.demo.search(query, location, limit)
            used_provider = "demo_catalog"

        # Deduplicate by normalized (title, company) and apply extra filters
        seen = set()
        filtered: List[Dict[str, Any]] = []
        for item in raw_jobs:
            key = (re.sub(r"\W+", "", item["title"].lower()), re.sub(r"\W+", "", item["company"].lower()))
            if key in seen:
                continue
            seen.add(key)

            if company and company.lower() not in item["company"].lower():
                continue
            if job_type and job_type.lower() != item["job_type"].lower():
                continue
            if experience_category and experience_category.lower() != item["experience_category"].lower():
                continue
            if remote_only and not item["is_remote"]:
                continue

            filtered.append(item)

        result = (filtered[:limit], used_provider)
        _job_cache.set(cache_key, result)
        return result


job_service = JobService()
