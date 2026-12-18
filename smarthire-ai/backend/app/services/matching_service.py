"""Transparent job compatibility matching, skill taxonomy, and placement readiness engine."""
import re
from typing import Any, Dict, List, Set, Tuple


# Canonical technical skill dictionary for deterministic extraction & partial matching
KNOWN_SKILLS: Dict[str, List[str]] = {
    "python": ["python", "py", "python3"],
    "java": ["java", "core java", "spring", "spring boot"],
    "javascript": ["javascript", "js", "es6", "typescript", "ts"],
    "typescript": ["typescript", "ts", "javascript"],
    "c++": ["c++", "cpp", "c/c++"],
    "sql": ["sql", "mysql", "postgresql", "postgres", "sqlite", "rdbms"],
    "react": ["react", "reactjs", "react.js", "next.js", "nextjs", "frontend"],
    "node.js": ["node.js", "nodejs", "express", "expressjs"],
    "fastapi": ["fastapi", "flask", "django", "rest api", "python backend"],
    "django": ["django", "drf", "fastapi", "flask"],
    "html/css": ["html", "css", "tailwind", "tailwindcss", "bootstrap"],
    "machine learning": ["machine learning", "ml", "scikit-learn", "sklearn", "regression", "classification"],
    "deep learning": ["deep learning", "neural networks", "pytorch", "tensorflow", "keras"],
    "pytorch": ["pytorch", "tensorflow", "deep learning"],
    "tensorflow": ["tensorflow", "keras", "pytorch", "deep learning"],
    "nlp": ["nlp", "natural language processing", "transformers", "llm", "langchain", "langgraph", "rag"],
    "generative ai": ["generative ai", "genai", "llm", "gemini", "openai", "prompt engineering", "rag", "agentic ai"],
    "data analysis": ["pandas", "numpy", "data analysis", "matplotlib", "seaborn", "power bi", "tableau", "excel"],
    "docker": ["docker", "containerization", "kubernetes", "k8s"],
    "git": ["git", "github", "gitlab", "version control"],
    "aws": ["aws", "amazon web services", "ec2", "s3", "lambda", "cloud"],
    "gcp": ["gcp", "google cloud", "cloud run", "vertex ai", "cloud"],
    "linux": ["linux", "bash", "shell scripting"],
    "data structures & algorithms": ["dsa", "data structures", "algorithms", "leetcode", "problem solving"],
    "mongodb": ["mongodb", "nosql", "firebase"],
    "communication": ["communication", "presentation", "teamwork", "collaboration", "leadership"],
}

SKILL_RESOURCES: Dict[str, List[Dict[str, str]]] = {
    "python": [{"title": "Python for Everybody", "platform": "freeCodeCamp / Coursera", "url": "https://www.freecodecamp.org/learn/scientific-computing-with-python/"}],
    "sql": [{"title": "SQLBolt Interactive Lessons", "platform": "SQLBolt", "url": "https://sqlbolt.com/"}],
    "react": [{"title": "Official React Learn Guide", "platform": "react.dev", "url": "https://react.dev/learn"}],
    "fastapi": [{"title": "FastAPI Official Tutorial", "platform": "Tiangolo Docs", "url": "https://fastapi.tiangolo.com/tutorial/"}],
    "machine learning": [{"title": "Machine Learning Crash Course", "platform": "Google Developers", "url": "https://developers.google.com/machine-learning/crash-course"}],
    "deep learning": [{"title": "Deep Learning with PyTorch", "platform": "PyTorch Tutorials", "url": "https://pytorch.org/tutorials/"}],
    "nlp": [{"title": "Hugging Face NLP Course", "platform": "Hugging Face", "url": "https://huggingface.co/learn/nlp-course"}],
    "generative ai": [{"title": "Gemini API Quickstart & Agent Guides", "platform": "Google AI for Developers", "url": "https://ai.google.dev/gemini-api/docs"}],
    "docker": [{"title": "Docker Getting Started Workshop", "platform": "Docker Docs", "url": "https://docs.docker.com/get-started/"}],
    "aws": [{"title": "AWS Cloud Practitioner Essentials", "platform": "AWS Skill Builder", "url": "https://explore.skillbuilder.aws/"}],
    "data structures & algorithms": [{"title": "NeetCode 150 Roadmap", "platform": "NeetCode", "url": "https://neetcode.io/roadmap"}],
    "git": [{"title": "Learn Git Branching", "platform": "Interactive Web", "url": "https://learngitbranching.js.org/"}],
}


def normalize_skill(skill: str) -> str:
    return re.sub(r"\s+", " ", skill.strip().lower())


def extract_skills_from_text(text: str) -> List[str]:
    """Deterministically extract canonical technical & soft skills present in text."""
    if not text:
        return []
    lowered = f" {text.lower()} "
    found: List[str] = []
    for canonical, aliases in KNOWN_SKILLS.items():
        for alias in aliases:
            pattern = r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])"
            if re.search(pattern, lowered):
                found.append(canonical.title() if len(canonical) > 3 else canonical.upper())
                break
    return sorted(set(found))


def collect_student_skills(profile: Any, resume_skills: List[str] | None = None) -> Set[str]:
    """Gather all normalized skills from StudentProfile, Skills table, languages, soft skills, projects, and resume."""
    bag: Set[str] = set()
    if profile:
        for s in getattr(profile, "skills", []) or []:
            bag.add(normalize_skill(s.name))
        for lang in getattr(profile, "programming_languages", []) or []:
            bag.add(normalize_skill(lang))
        for soft in getattr(profile, "soft_skills", []) or []:
            bag.add(normalize_skill(soft))
        for proj in getattr(profile, "projects", []) or []:
            for tech in (proj.get("tech_stack") or []):
                bag.add(normalize_skill(str(tech)))
    for rs in resume_skills or []:
        bag.add(normalize_skill(rs))
    return {s for s in bag if s}


def _skill_matches(student_skills: Set[str], target_skill: str) -> str:
    """Return 'exact', 'partial', or 'missing' using direct match and alias neighborhood."""
    t_norm = normalize_skill(target_skill)
    if not t_norm:
        return "missing"
    if t_norm in student_skills:
        return "exact"

    # Substring check
    for s in student_skills:
        if t_norm in s or s in t_norm:
            return "exact"

    # Related cluster check via KNOWN_SKILLS
    target_aliases = set()
    for canonical, aliases in KNOWN_SKILLS.items():
        if t_norm == canonical or t_norm in aliases:
            target_aliases.update(aliases)
            target_aliases.add(canonical)
    if target_aliases and (student_skills & target_aliases):
        return "partial"

    return "missing"


def calculate_job_compatibility(
    profile: Any,
    job: Any,
    required_skills: List[str],
    preferred_skills: List[str],
    resume_skills: List[str] | None = None,
) -> Dict[str, Any]:
    """
    Transparent 0-100 compatibility score using:
    - Skills similarity (50%)
    - Educational qualification (15%)
    - Experience compatibility (15%)
    - Interest/role similarity (10%)
    - Location preference (10%)
    """
    student_skills = collect_student_skills(profile, resume_skills)
    all_target = list(dict.fromkeys(required_skills + preferred_skills))
    if not all_target:
        all_target = extract_skills_from_text(getattr(job, "description", ""))

    matching: List[str] = []
    partial: List[str] = []
    missing: List[str] = []

    weighted_earned = 0.0
    weighted_total = 0.0
    req_set = {normalize_skill(s) for s in required_skills}

    for sk in all_target:
        weight = 1.5 if normalize_skill(sk) in req_set else 1.0
        weighted_total += weight
        status = _skill_matches(student_skills, sk)
        if status == "exact":
            matching.append(sk)
            weighted_earned += weight
        elif status == "partial":
            partial.append(sk)
            weighted_earned += weight * 0.55
        else:
            missing.append(sk)

    skill_score = (weighted_earned / weighted_total * 100.0) if weighted_total > 0 else 50.0

    # Education score (15%)
    degree = (getattr(profile, "degree", "") or "").lower()
    branch = (getattr(profile, "branch", "") or "").lower()
    cgpa = getattr(profile, "cgpa", None)
    edu_score = 72.0
    jd_lower = (getattr(job, "description", "") + " " + getattr(job, "title", "")).lower()
    if any(k in degree or k in branch for k in ["b.tech", "b.e", "bca", "mca", "m.tech", "computer", "ai", "data", "it", "software"]):
        edu_score = 88.0
    if any(k in jd_lower for k in ["phd", "doctorate"]) and "phd" not in degree:
        edu_score = 55.0
    if cgpa is not None:
        if cgpa >= 8.0:
            edu_score = min(100.0, edu_score + 12.0)
        elif cgpa >= 7.0:
            edu_score = min(100.0, edu_score + 6.0)
        elif cgpa < 6.0:
            edu_score = max(45.0, edu_score - 12.0)

    # Experience score (15%)
    student_exp = float(getattr(profile, "experience_years", 0.0) or 0.0)
    min_exp = float(getattr(job, "min_experience_years", 0.0) or 0.0)
    exp_cat = (getattr(job, "experience_category", "") or "").lower()
    if min_exp <= student_exp or exp_cat in {"internship", "fresher"} and min_exp <= 1.0:
        exp_score = 95.0
    elif min_exp - student_exp <= 1.0:
        exp_score = 75.0
    else:
        exp_score = max(30.0, 80.0 - (min_exp - student_exp) * 20.0)

    # Interest & preferred role similarity (10%)
    interests = [i.lower() for i in (getattr(profile, "career_interests", []) or [])]
    pref_roles = [r.lower() for r in (getattr(profile, "preferred_roles", []) or [])]
    title_lower = (getattr(job, "title", "") or "").lower()
    interest_hits = sum(1 for term in interests + pref_roles if term and (term in title_lower or term in jd_lower))
    interest_score = min(100.0, 55.0 + interest_hits * 22.5) if (interests or pref_roles) else 65.0

    # Location preference (10%)
    pref_locs = [l.lower() for l in (getattr(profile, "preferred_locations", []) or [])]
    job_loc = (getattr(job, "location", "") or "").lower()
    is_remote = bool(getattr(job, "is_remote", False)) or "remote" in job_loc
    if not pref_locs:
        location_score = 80.0
    elif is_remote and any("remote" in l for l in pref_locs):
        location_score = 100.0
    elif any(l in job_loc or job_loc in l for l in pref_locs if l):
        location_score = 100.0
    elif is_remote:
        location_score = 85.0
    else:
        location_score = 45.0

    total = round(
        skill_score * 0.50
        + edu_score * 0.15
        + exp_score * 0.15
        + interest_score * 0.10
        + location_score * 0.10,
        1,
    )

    reasons = []
    if matching:
        reasons.append(f"Matched {len(matching)} key skill(s): {', '.join(matching[:5])}")
    if partial:
        reasons.append(f"{len(partial)} related skill(s): {', '.join(partial[:3])}")
    if missing:
        reasons.append(f"Gap in {len(missing)} skill(s): {', '.join(missing[:4])}")
    if location_score >= 85:
        reasons.append("Strong location/remote alignment")
    if exp_score >= 90:
        reasons.append("Experience level fits requirement")

    return {
        "compatibility_score": total,
        "skill_score": round(skill_score, 1),
        "education_score": round(edu_score, 1),
        "experience_score": round(exp_score, 1),
        "interest_score": round(interest_score, 1),
        "location_score": round(location_score, 1),
        "matching_skills": matching,
        "partial_skills": partial,
        "missing_skills": missing,
        "explanation": ". ".join(reasons) + "." if reasons else "Compatibility computed from profile and job description.",
    }


def get_learning_resources_for_skills(missing_skills: List[str]) -> List[Dict[str, Any]]:
    resources: List[Dict[str, Any]] = []
    for sk in missing_skills:
        norm = normalize_skill(sk)
        matched_items = SKILL_RESOURCES.get(norm)
        if not matched_items:
            for key, items in SKILL_RESOURCES.items():
                if key in norm or norm in key:
                    matched_items = items
                    break
        if matched_items:
            for item in matched_items:
                resources.append({
                    "skill": sk,
                    "title": item["title"],
                    "platform": item["platform"],
                    "url": item["url"],
                    "completed": False,
                })
        else:
            resources.append({
                "skill": sk,
                "title": f"{sk} Official Documentation & Hands-on Practice",
                "platform": "Docs / GitHub",
                "url": f"https://www.google.com/search?q={sk.replace(' ', '+')}+tutorial",
                "completed": False,
            })
    return resources


def calculate_placement_readiness(
    profile: Any,
    resumes: List[Any],
    job_matches: List[Any],
    interview_responses: List[Any],
) -> Dict[str, Any]:
    """
    Transparent Placement Readiness Score (0-100):
    - Technical skills (25%)
    - Resume quality (20%)
    - Interview performance (20%)
    - Relevant projects & certifications (20%)
    - Job compatibility (15%)
    """
    skills_list = getattr(profile, "skills", []) or []
    langs = getattr(profile, "programming_languages", []) or []
    skill_count = len(skills_list) + len(langs)
    avg_prof = (
        sum(s.proficiency for s in skills_list) / len(skills_list)
        if skills_list
        else 55.0
    )
    tech_component = min(100.0, (min(skill_count, 10) / 10.0) * 65.0 + (avg_prof / 100.0) * 35.0)

    if resumes:
        best_resume_ats = max(float(r.ats_score or 0.0) for r in resumes)
        resume_component = best_resume_ats
    else:
        resume_component = 0.0

    if interview_responses:
        interview_component = sum(float(r.score or 0.0) for r in interview_responses) / len(interview_responses)
    else:
        interview_component = 0.0

    projects = getattr(profile, "projects", []) or []
    certs = getattr(profile, "certifications", []) or []
    portfolio_component = min(100.0, len(projects) * 25.0 + len(certs) * 15.0 + (10.0 if getattr(profile, "github_url", "") else 0.0))

    if job_matches:
        top_matches = sorted([float(m.compatibility_score or 0.0) for m in job_matches], reverse=True)[:5]
        match_component = sum(top_matches) / len(top_matches)
    else:
        match_component = 0.0

    overall = round(
        tech_component * 0.25
        + resume_component * 0.20
        + interview_component * 0.20
        + portfolio_component * 0.20
        + match_component * 0.15,
        1,
    )

    return {
        "overall_score": overall,
        "breakdown": {
            "technical_skills": {"score": round(tech_component, 1), "weight": "25%"},
            "resume_quality": {"score": round(resume_component, 1), "weight": "20%"},
            "interview_performance": {"score": round(interview_component, 1), "weight": "20%"},
            "projects_and_certifications": {"score": round(portfolio_component, 1), "weight": "20%"},
            "job_compatibility": {"score": round(match_component, 1), "weight": "15%"},
        },
        "disclaimer": (
            "Placement readiness is an advisory score derived from your skills, resume ATS audit, "
            "mock interview evaluations, projects/certifications, and job match scores. "
            "It is not a guarantee of employment."
        ),
    }
