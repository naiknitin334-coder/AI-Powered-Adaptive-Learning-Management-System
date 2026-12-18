"""Agent 4: AI Skill Matching Agent - scores compatibility & creates actionable skill gap reports."""
from typing import Any, Dict

from app.agents.base import AgentContext, BaseAgent
from app.agents.job_analysis_agent import job_analysis_agent
from app.models import Job, JobMatch, Resume, SkillGapReport, StudentProfile
from app.services.matching_service import (
    calculate_job_compatibility,
    extract_skills_from_text,
    get_learning_resources_for_skills,
)


class SkillMatchingAgent(BaseAgent):
    name = "SkillMatchingAgent"

    def match_job(
        self,
        ctx: AgentContext,
        profile: StudentProfile,
        job: Job,
        create_gap_report: bool = False,
    ) -> Dict[str, Any]:
        def _exec():
            req_result = job_analysis_agent.analyze_job(ctx, job)
            req = req_result["requirements"]

            latest_resume = (
                ctx.db.query(Resume)
                .filter(Resume.user_id == ctx.user_id)
                .order_by(Resume.created_at.desc())
                .first()
            )
            resume_skills = extract_skills_from_text(latest_resume.extracted_text) if latest_resume else []

            scores = calculate_job_compatibility(
                profile=profile,
                job=job,
                required_skills=req.required_skills or [],
                preferred_skills=req.preferred_skills or [],
                resume_skills=resume_skills,
            )

            match_obj = (
                ctx.db.query(JobMatch)
                .filter(JobMatch.user_id == ctx.user_id, JobMatch.job_id == job.id)
                .first()
            )
            if not match_obj:
                match_obj = JobMatch(user_id=ctx.user_id, job_id=job.id)
                ctx.db.add(match_obj)

            match_obj.compatibility_score = scores["compatibility_score"]
            match_obj.skill_score = scores["skill_score"]
            match_obj.education_score = scores["education_score"]
            match_obj.experience_score = scores["experience_score"]
            match_obj.interest_score = scores["interest_score"]
            match_obj.location_score = scores["location_score"]
            match_obj.matching_skills = scores["matching_skills"]
            match_obj.partial_skills = scores["partial_skills"]
            match_obj.missing_skills = scores["missing_skills"]
            match_obj.explanation = scores["explanation"]

            gap_report = None
            if create_gap_report:
                priorities = []
                req_lower = {s.lower() for s in (req.required_skills or [])}
                for sk in scores["missing_skills"]:
                    is_req = sk.lower() in req_lower
                    priorities.append({
                        "skill": sk,
                        "priority": "High" if is_req else "Medium",
                        "reason": "Core required skill in job description" if is_req else "Preferred skill that strengthens candidacy",
                        "estimated_hours": 14 if is_req else 8,
                        "completed": False,
                    })
                for sk in scores["partial_skills"]:
                    priorities.append({
                        "skill": sk,
                        "priority": "Refine",
                        "reason": "You have adjacent/related experience; bridge syntax & project depth",
                        "estimated_hours": 6,
                        "completed": False,
                    })

                resources = get_learning_resources_for_skills(scores["missing_skills"] + scores["partial_skills"])
                gap_report = SkillGapReport(
                    user_id=ctx.user_id,
                    job_id=job.id,
                    target_role=f"{job.title} @ {job.company}",
                    compatibility_percentage=scores["compatibility_score"],
                    matching_skills=scores["matching_skills"],
                    partial_skills=scores["partial_skills"],
                    missing_skills=scores["missing_skills"],
                    learning_priorities=priorities,
                    recommended_resources=resources,
                    summary=scores["explanation"],
                )
                ctx.db.add(gap_report)

            ctx.db.commit()
            ctx.db.refresh(match_obj)
            if gap_report:
                ctx.db.refresh(gap_report)

            return {
                "match": match_obj,
                "gap_report": gap_report,
                "compatibility_score": scores["compatibility_score"],
                "mode": req_result.get("mode", "deterministic_demo"),
            }

        return self.run_logged(
            ctx,
            action="match_skills_and_score_job",
            fn=_exec,
            input_summary={"job_id": job.id, "create_gap_report": create_gap_report},
        )


skill_matching_agent = SkillMatchingAgent()
