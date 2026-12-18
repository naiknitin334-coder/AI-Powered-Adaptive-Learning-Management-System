"""Agent 8: Career Advisor Agent - builds 30/60/90-day plans, readiness score, and weekly advice."""
from typing import Any, Dict, List

from app.agents.base import AgentContext, BaseAgent
from app.models import (
    CareerRoadmap,
    InterviewResponse,
    JobMatch,
    Resume,
    StudentProfile,
)
from app.services.ai_service import ai_service
from app.services.matching_service import calculate_placement_readiness, collect_student_skills


class CareerAdvisorAgent(BaseAgent):
    name = "CareerAdvisorAgent"

    def build_roadmap_and_readiness(
        self,
        ctx: AgentContext,
        profile: StudentProfile,
        target_role: str,
        horizon_days: int = 30,
    ) -> Dict[str, Any]:
        def _exec():
            resumes = ctx.db.query(Resume).filter(Resume.user_id == ctx.user_id).all()
            matches = ctx.db.query(JobMatch).filter(JobMatch.user_id == ctx.user_id).all()
            responses = ctx.db.query(InterviewResponse).filter(InterviewResponse.user_id == ctx.user_id).all()

            readiness = calculate_placement_readiness(profile, resumes, matches, responses)
            skills = sorted(collect_student_skills(profile))

            mode = "deterministic_demo"
            ai_data = None
            if ai_service.is_live_ai:
                system_prompt = (
                    "You are the Career Advisor Agent. Generate a realistic 30/60/90-day career roadmap for a college student. "
                    "Return JSON with keys: plan_30 (list of action strings), plan_60 (list of strings), "
                    "plan_90 (list of strings), weekly_actions (list of 4 strings), "
                    "certifications (list of objects with name, provider, reason)."
                )
                user_prompt = (
                    f"Target Role: {target_role}\nCurrent Skills: {skills}\n"
                    f"Degree: {profile.degree} in {profile.branch}, Sem: {profile.semester}\n"
                    f"Placement Readiness Score: {readiness['overall_score']}/100"
                )
                ai_data, mode = ai_service.generate_json(system_prompt, user_prompt)

            if ai_data and isinstance(ai_data.get("plan_30"), list):
                plan_30 = ai_data.get("plan_30", [])[:6]
                plan_60 = ai_data.get("plan_60", [])[:6]
                plan_90 = ai_data.get("plan_90", [])[:6]
                weekly = ai_data.get("weekly_actions", [])[:5]
                certs = ai_data.get("certifications", [])[:4]
            else:
                plan_30, plan_60, plan_90, weekly, certs = self._deterministic_plans(target_role, skills, readiness["overall_score"])

            roadmap = CareerRoadmap(
                user_id=ctx.user_id,
                target_role=target_role,
                horizon_days=horizon_days,
                plan_30=plan_30,
                plan_60=plan_60,
                plan_90=plan_90,
                weekly_actions=weekly,
                certifications=certs,
                readiness_score=readiness["overall_score"],
                readiness_breakdown=readiness,
            )
            ctx.db.add(roadmap)
            ctx.db.commit()
            ctx.db.refresh(roadmap)

            return {
                "roadmap": roadmap,
                "readiness": readiness,
                "target_role": target_role,
                "score": readiness["overall_score"],
                "mode": mode,
            }

        return self.run_logged(
            ctx,
            action="generate_career_roadmap",
            fn=_exec,
            input_summary={"target_role": target_role, "horizon_days": horizon_days},
        )

    @staticmethod
    def _deterministic_plans(role: str, skills: List[str], readiness: float):
        top_missing_hint = "PyTorch / Docker / System Design" if "ai" in role.lower() or "ml" in role.lower() else "Docker / System Design / Testing"
        plan_30 = [
            f"Audit and close top 2 core skill gaps for {role} via hands-on mini-labs.",
            "Upload and optimize your primary resume for ATS keyword alignment (>75 score).",
            "Solve 25 targeted DSA & SQL problems and document solutions on GitHub.",
            "Complete 2 timed mock interviews (1 Technical + 1 HR) in SmartHire AI.",
        ]
        plan_60 = [
            f"Build and deploy 1 portfolio-grade end-to-end project tailored to {role} ({top_missing_hint}).",
            "Apply strategically to 10-15 high-compatibility roles (>70% match) and track in Kanban.",
            "Earn 1 verified industry certification relevant to your target track.",
            "Refine weak interview topics identified in your mock interview evaluations.",
        ]
        plan_90 = [
            "Conduct full-length mock interview loops with STAR behavioral stories.",
            "Expand open-source/GitHub README documentation with architecture diagrams and metrics.",
            "Follow up professionally on active applications and prepare company-specific deep dives.",
            "Re-evaluate placement readiness and target higher-tier roles.",
        ]
        weekly = [
            f"This week: Focus on strengthening {skills[0] if skills else 'Python'} + {top_missing_hint.split('/')[0].strip()}.",
            "Review 3 matched job descriptions and align your top project bullets truthfully.",
            "Practice 3 Technical and 2 HR questions in AI Interview Prep.",
            "Update application statuses and schedule follow-up reminders.",
        ]
        if readiness < 55:
            weekly.insert(0, "Priority: Complete your profile skills/projects and upload your PDF resume to raise readiness.")

        certs = [
            {"name": "Google Cloud / Generative AI Fundamentals", "provider": "Google Cloud Skills Boost", "reason": "Strong signal for AI & cloud engineering roles"},
            {"name": "AWS Certified Cloud Practitioner (or Free Skill Builder)", "provider": "AWS", "reason": "Validates cloud deployment fundamentals"},
            {"name": "DeepLearning.AI / Stanford Machine Learning", "provider": "Coursera", "reason": "Industry-recognized ML foundations"},
        ]
        return plan_30, plan_60, plan_90, weekly, certs


career_advisor_agent = CareerAdvisorAgent()
