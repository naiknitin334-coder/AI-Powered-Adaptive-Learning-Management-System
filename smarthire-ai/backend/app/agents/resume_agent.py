"""Agent 5: Resume Intelligence Agent - analyzes PDF resumes, ATS keywords, and job tailoring."""
from typing import Any, Dict

from app.agents.base import AgentContext, BaseAgent
from app.agents.job_analysis_agent import job_analysis_agent
from app.models import Job, Resume, StudentProfile
from app.services.resume_service import compare_and_tailor_resume, parse_and_score_resume


class ResumeIntelligenceAgent(BaseAgent):
    name = "ResumeIntelligenceAgent"

    def analyze_resume(self, ctx: AgentContext, resume: Resume) -> Dict[str, Any]:
        def _exec():
            analysis = parse_and_score_resume(resume.extracted_text)
            resume.parsed_data = analysis["parsed_data"]
            resume.ats_score = analysis["ats_score"]
            resume.structure_score = analysis["structure_score"]
            resume.suggestions = analysis["suggestions"]
            ctx.db.commit()
            ctx.db.refresh(resume)

            return {
                "resume": resume,
                "ats_score": resume.ats_score,
                "structure_score": resume.structure_score,
                "mode": "deterministic_demo",
            }

        return self.run_logged(
            ctx,
            action="analyze_resume_ats",
            fn=_exec,
            input_summary={"resume_id": resume.id, "filename": resume.filename},
        )

    def tailor_for_job(
        self,
        ctx: AgentContext,
        resume: Resume,
        profile: StudentProfile,
        job: Job,
    ) -> Dict[str, Any]:
        def _exec():
            req_res = job_analysis_agent.analyze_job(ctx, job)
            req = req_res["requirements"]
            result = compare_and_tailor_resume(
                resume_text=resume.extracted_text,
                profile=profile,
                job=job,
                required_skills=req.required_skills or [],
                preferred_skills=req.preferred_skills or [],
            )
            return result

        return self.run_logged(
            ctx,
            action="tailor_resume_for_job",
            fn=_exec,
            input_summary={"resume_id": resume.id, "job_id": job.id},
        )


resume_intelligence_agent = ResumeIntelligenceAgent()
