"""Agent 1: Career Profile Agent - analyzes student background and recommends career paths."""
from typing import Any, Dict, List

from app.agents.base import AgentContext, BaseAgent
from app.models import Resume, StudentProfile
from app.services.ai_service import ai_service
from app.services.matching_service import collect_student_skills, extract_skills_from_text


class CareerProfileAgent(BaseAgent):
    name = "CareerProfileAgent"

    def analyze_profile(self, ctx: AgentContext, profile: StudentProfile) -> Dict[str, Any]:
        def _exec():
            latest_resume = (
                ctx.db.query(Resume)
                .filter(Resume.user_id == ctx.user_id)
                .order_by(Resume.created_at.desc())
                .first()
            )
            resume_skills = extract_skills_from_text(latest_resume.extracted_text) if latest_resume else []
            all_skills = sorted(collect_student_skills(profile, resume_skills))

            mode = "deterministic_demo"
            ai_data = None
            if ai_service.is_live_ai:
                system_prompt = (
                    "You are the Career Profile Agent. Analyze the student's academic background, skills, "
                    "projects, and interests. Return JSON with: structured_summary (string), "
                    "recommended_paths (list of objects with role, fit_reason, priority_skills)."
                )
                user_prompt = (
                    f"Degree: {profile.degree} in {profile.branch}, Sem: {profile.semester}, CGPA: {profile.cgpa}\n"
                    f"Skills: {all_skills}\n"
                    f"Interests: {profile.career_interests}\n"
                    f"Preferred Roles: {profile.preferred_roles}\n"
                    f"Projects: {profile.projects}"
                )
                ai_data, mode = ai_service.generate_json(system_prompt, user_prompt)

            if ai_data and isinstance(ai_data.get("recommended_paths"), list):
                summary = ai_data.get("structured_summary", "")
                paths = ai_data["recommended_paths"][:4]
            else:
                paths = self._deterministic_paths(all_skills, profile.career_interests or [], profile.preferred_roles or [])
                summary = (
                    f"{profile.degree} ({profile.branch}) candidate graduating {profile.graduation_year} "
                    f"with {len(all_skills)} identified skills"
                    + (f" including {', '.join(all_skills[:6])}" if all_skills else "")
                    + f". Top career direction: {paths[0]['role'] if paths else 'Software Engineering'}."
                )

            profile.structured_summary = summary
            profile.recommended_paths = paths
            ctx.db.commit()
            ctx.shared_state["skills"] = all_skills
            ctx.shared_state["recommended_paths"] = paths

            return {
                "structured_summary": summary,
                "recommended_paths": paths,
                "extracted_skills": all_skills,
                "mode": mode,
                "summary": summary,
            }

        return self.run_logged(
            ctx,
            action="analyze_career_profile",
            fn=_exec,
            input_summary={"branch": profile.branch, "degree": profile.degree},
        )

    @staticmethod
    def _deterministic_paths(skills: List[str], interests: List[str], pref_roles: List[str]) -> List[Dict[str, Any]]:
        blob = " ".join(skills + interests + pref_roles).lower()
        candidates: List[Dict[str, Any]] = []
        if any(k in blob for k in ["machine learning", "pytorch", "tensorflow", "nlp", "generative ai", "ai", "ml"]):
            candidates.append({
                "role": "AI / Machine Learning Engineer",
                "fit_reason": "Strong alignment with Python, ML, NLP, and AI-focused skills/interests.",
                "priority_skills": ["Python", "Machine Learning", "PyTorch", "NLP", "Generative AI"],
            })
        if any(k in blob for k in ["react", "javascript", "typescript", "fastapi", "django", "node", "full", "web"]):
            candidates.append({
                "role": "Full-Stack Software Engineer",
                "fit_reason": "Matches your frontend and backend API engineering stack.",
                "priority_skills": ["React", "TypeScript", "FastAPI", "SQL", "Git"],
            })
        if any(k in blob for k in ["sql", "data analysis", "pandas", "analytics", "data"]):
            candidates.append({
                "role": "Data Science & Analytics Associate",
                "fit_reason": "Fits analytical tooling, SQL querying, and data modeling skills.",
                "priority_skills": ["SQL", "Python", "Data Analysis", "Machine Learning"],
            })
        if any(k in blob for k in ["docker", "aws", "gcp", "linux", "cloud", "devops"]):
            candidates.append({
                "role": "Cloud & DevOps Engineer",
                "fit_reason": "Supported by containerization, Linux, and cloud infrastructure experience.",
                "priority_skills": ["Docker", "Linux", "AWS", "Python", "Git"],
            })
        if not candidates:
            candidates.append({
                "role": "Software Development Engineer (Fresher / Intern)",
                "fit_reason": "Core computer science engineering foundation suitable for entry-level SDE roles.",
                "priority_skills": ["Data Structures & Algorithms", "Python", "SQL", "Git"],
            })
        return candidates[:4]


career_profile_agent = CareerProfileAgent()
