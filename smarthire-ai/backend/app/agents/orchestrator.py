"""Central Agent Orchestrator coordinating all 8 agents, autonomous workflows, and AI Career Chatbot."""
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from app.agents.application_agent import application_management_agent
from app.agents.base import AgentContext
from app.agents.career_advisor_agent import career_advisor_agent
from app.agents.career_agent import career_profile_agent
from app.agents.interview_agent import interview_prep_agent
from app.agents.job_analysis_agent import job_analysis_agent
from app.agents.job_search_agent import job_search_agent
from app.agents.resume_agent import resume_intelligence_agent
from app.agents.skill_matching_agent import skill_matching_agent
from app.models import (
    Application,
    Interview,
    InterviewResponse,
    Job,
    JobMatch,
    Resume,
    StudentProfile,
)
from app.services.ai_service import ai_service
from app.services.matching_service import calculate_placement_readiness, collect_student_skills
from app.services.notification_service import create_notification


class CentralOrchestrator:
    """Coordinates multi-agent pipelines, logs every step, and builds unified responses."""

    def execute_autonomous_workflow(
        self,
        db: Session,
        user_id: int,
        workflow_type: str,
        query: str = "",
        job_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        ctx = AgentContext(db=db, user_id=user_id)
        profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
        if not profile:
            raise ValueError("Student profile not found.")

        steps_trace: List[Dict[str, Any]] = []

        if workflow_type == "find_internships":
            # Step 1: Analyze Profile (Agent 1)
            prof_res = career_profile_agent.analyze_profile(ctx, profile)
            steps_trace.append({"agent": "CareerProfileAgent", "status": "completed", "detail": prof_res["structured_summary"]})

            # Step 2: Search Relevant Jobs (Agent 2)
            search_query = query.strip() or (" ".join(profile.career_interests or profile.preferred_roles or ["AI ML Intern"]))
            search_res = job_search_agent.search_and_persist(
                ctx,
                query=search_query,
                experience_category="Internship" if "intern" in search_query.lower() else "",
                limit=10,
            )
            jobs: List[Job] = search_res["jobs"]
            steps_trace.append({
                "agent": "JobSearchAgent",
                "status": "completed",
                "detail": f"Discovered {len(jobs)} unique opportunities via {search_res['provider_used']}.",
            })

            # Step 3 & 4: Analyze each JD (Agent 3) + Score & Skill Gap (Agent 4)
            ranked: List[Dict[str, Any]] = []
            for j in jobs[:6]:
                match_res = skill_matching_agent.match_job(ctx, profile, j, create_gap_report=False)
                m: JobMatch = match_res["match"]
                ranked.append({
                    "job_id": j.id,
                    "title": j.title,
                    "company": j.company,
                    "location": j.location,
                    "job_type": j.job_type,
                    "apply_url": j.apply_url,
                    "compatibility_score": m.compatibility_score,
                    "matching_skills": m.matching_skills,
                    "missing_skills": m.missing_skills,
                    "explanation": m.explanation,
                })

            ranked.sort(key=lambda x: x["compatibility_score"], reverse=True)
            steps_trace.append({
                "agent": "JobAnalysisAgent + SkillMatchingAgent",
                "status": "completed",
                "detail": f"Analyzed and ranked {len(ranked)} jobs against your profile.",
            })

            # Step 5: Save top recommendation notification (Agent 7)
            if ranked:
                top = ranked[0]
                create_notification(
                    db,
                    user_id=user_id,
                    title=f"Top AI Match ({top['compatibility_score']}%): {top['title']}",
                    message=f"{top['company']} ({top['location']}) matched your autonomous job search '{search_query}'.",
                    category="recommendation",
                    action_url="/jobs",
                )
            steps_trace.append({
                "agent": "ApplicationManagementAgent",
                "status": "completed",
                "detail": "Saved ranked matches and generated notification summary.",
            })

            return {
                "workflow_id": ctx.workflow_id,
                "workflow_type": workflow_type,
                "provider_used": search_res["provider_used"],
                "steps": steps_trace,
                "recommendations": ranked,
                "summary_report": (
                    f"Evaluated {len(ranked)} opportunities for '{search_query}'. "
                    + (f"Top match: {ranked[0]['title']} at {ranked[0]['company']} ({ranked[0]['compatibility_score']}% match)." if ranked else "No matching listings found.")
                ),
            }

        elif workflow_type == "prepare_interview":
            job = db.query(Job).filter(Job.id == job_id).first() if job_id else None
            if not job:
                top_match = (
                    db.query(JobMatch)
                    .filter(JobMatch.user_id == user_id)
                    .order_by(JobMatch.compatibility_score.desc())
                    .first()
                )
                if top_match:
                    job = db.query(Job).filter(Job.id == top_match.job_id).first()
            if not job:
                job = db.query(Job).first()

            role_name = job.title if job else (query.strip() or "Software Engineer")

            if job:
                jd_res = job_analysis_agent.analyze_job(ctx, job)
                steps_trace.append({"agent": "JobAnalysisAgent", "status": "completed", "detail": jd_res["summary"]})
                match_res = skill_matching_agent.match_job(ctx, profile, job, create_gap_report=True)
                steps_trace.append({
                    "agent": "SkillMatchingAgent",
                    "status": "completed",
                    "detail": f"Compatibility: {match_res['compatibility_score']}%. Missing: {', '.join(match_res['match'].missing_skills[:4]) or 'None'}.",
                })

            q_res = interview_prep_agent.generate_questions(
                ctx, role_title=role_name, job=job, question_type="Mixed", difficulty="Medium", count=6
            )
            steps_trace.append({
                "agent": "InterviewPrepAgent",
                "status": "completed",
                "detail": f"Generated {q_res['count']} tailored Technical & HR questions.",
            })

            adv_res = career_advisor_agent.build_roadmap_and_readiness(ctx, profile, target_role=role_name, horizon_days=30)
            steps_trace.append({
                "agent": "CareerAdvisorAgent",
                "status": "completed",
                "detail": f"Prepared 30-day interview readiness plan (Readiness: {adv_res['score']}/100).",
            })

            return {
                "workflow_id": ctx.workflow_id,
                "workflow_type": workflow_type,
                "target_role": role_name,
                "job_id": job.id if job else None,
                "steps": steps_trace,
                "questions_generated": [
                    {
                        "id": q.id,
                        "question_type": q.question_type,
                        "topic": q.topic,
                        "question_text": q.question_text,
                    }
                    for q in q_res["questions"]
                ],
                "preparation_plan": adv_res["roadmap"].plan_30,
                "summary_report": f"Interview prep kit ready for {role_name}: {q_res['count']} questions generated and 30-day prep plan saved.",
            }

        elif workflow_type == "full_career_audit":
            prof_res = career_profile_agent.analyze_profile(ctx, profile)
            steps_trace.append({"agent": "CareerProfileAgent", "status": "completed", "detail": prof_res["structured_summary"]})

            latest_resume = (
                db.query(Resume)
                .filter(Resume.user_id == user_id)
                .order_by(Resume.created_at.desc())
                .first()
            )
            if latest_resume:
                res_audit = resume_intelligence_agent.analyze_resume(ctx, latest_resume)
                steps_trace.append({
                    "agent": "ResumeIntelligenceAgent",
                    "status": "completed",
                    "detail": f"Resume ATS score: {res_audit['ats_score']}/100.",
                })
            else:
                steps_trace.append({
                    "agent": "ResumeIntelligenceAgent",
                    "status": "skipped",
                    "detail": "No resume uploaded yet; upload a PDF resume for ATS auditing.",
                })

            app_res = application_management_agent.generate_progress_report(ctx)
            steps_trace.append({"agent": "ApplicationManagementAgent", "status": "completed", "detail": app_res["summary"]})

            target_role = (profile.preferred_roles or ["Software Engineer"])[0]
            adv_res = career_advisor_agent.build_roadmap_and_readiness(ctx, profile, target_role=target_role, horizon_days=30)
            steps_trace.append({
                "agent": "CareerAdvisorAgent",
                "status": "completed",
                "detail": f"Placement readiness: {adv_res['score']}/100.",
            })

            return {
                "workflow_id": ctx.workflow_id,
                "workflow_type": workflow_type,
                "steps": steps_trace,
                "readiness": adv_res["readiness"],
                "application_report": app_res,
                "summary_report": f"Full Career Audit complete. Placement readiness is {adv_res['score']}/100.",
            }

        raise ValueError(f"Unsupported workflow_type: {workflow_type}")

    def handle_chat(
        self,
        db: Session,
        user_id: int,
        message: str,
        job_id: Optional[int] = None,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> Dict[str, Any]:
        ctx = AgentContext(db=db, user_id=user_id)
        profile = db.query(StudentProfile).filter(StudentProfile.user_id == user_id).first()
        resumes = db.query(Resume).filter(Resume.user_id == user_id).order_by(Resume.created_at.desc()).all()
        matches = (
            db.query(JobMatch)
            .filter(JobMatch.user_id == user_id)
            .order_by(JobMatch.compatibility_score.desc())
            .limit(5)
            .all()
        )
        apps = db.query(Application).filter(Application.user_id == user_id).all()
        interviews = db.query(Interview).filter(Interview.user_id == user_id, Interview.status == "Scheduled").all()
        responses = db.query(InterviewResponse).filter(InterviewResponse.user_id == user_id).all()

        skills = sorted(collect_student_skills(profile))
        readiness = calculate_placement_readiness(profile, resumes, matches, responses)
        selected_job = db.query(Job).filter(Job.id == job_id).first() if job_id else None

        agents_consulted = ["CentralOrchestrator"]
        msg_lower = message.lower()
        if any(k in msg_lower for k in ["job", "suitable", "match", "role", "internship"]):
            agents_consulted.extend(["JobSearchAgent", "SkillMatchingAgent"])
        if any(k in msg_lower for k in ["resume", "ats", "cv"]):
            agents_consulted.append("ResumeIntelligenceAgent")
        if any(k in msg_lower for k in ["interview", "question", "mock", "hr", "technical"]):
            agents_consulted.append("InterviewPrepAgent")
        if any(k in msg_lower for k in ["week", "learn", "skill", "roadmap", "readiness", "plan"]):
            agents_consulted.append("CareerAdvisorAgent")
        if len(agents_consulted) == 1:
            agents_consulted.append("CareerProfileAgent")

        top_match_lines = []
        for m in matches:
            j = db.query(Job).filter(Job.id == m.job_id).first()
            if j:
                top_match_lines.append(
                    f"- {j.title} @ {j.company}: {m.compatibility_score}% (Missing: {', '.join(m.missing_skills[:3]) or 'None'})"
                )

        mode = "deterministic_demo"
        reply = None
        if ai_service.is_live_ai:
            system_prompt = (
                "You are SmartHire AI Career Assistant, coordinating specialized placement agents for a student. "
                "Answer concisely, practically, and accurately using ONLY the provided student context. "
                "Never invent student qualifications or guarantee employment."
            )
            context_block = (
                f"Student: {profile.degree if profile else ''} in {profile.branch if profile else ''}, "
                f"Grad: {profile.graduation_year if profile else ''}, CGPA: {profile.cgpa if profile else 'N/A'}\n"
                f"Skills: {skills}\n"
                f"Preferred Roles: {profile.preferred_roles if profile else []}\n"
                f"Latest Resume ATS: {resumes[0].ats_score if resumes else 'No resume uploaded'}\n"
                f"Placement Readiness: {readiness['overall_score']}/100\n"
                f"Applications Tracked: {len(apps)}, Upcoming Interviews: {len(interviews)}\n"
                f"Top Job Matches:\n" + ("\n".join(top_match_lines) or "None scored yet") + "\n"
                + (f"Selected Job Focus: {selected_job.title} at {selected_job.company}\n" if selected_job else "")
            )
            recent_hist = "\n".join(
                f"{h.get('role', 'user')}: {h.get('content', '')}" for h in (history or [])[-4:]
            )
            user_prompt = f"Context:\n{context_block}\nRecent Conversation:\n{recent_hist}\n\nStudent Question: {message}"
            reply, mode = ai_service.generate_text(system_prompt, user_prompt)

        if not reply:
            reply = self._deterministic_chat_reply(
                msg_lower=msg_lower,
                profile=profile,
                skills=skills,
                resumes=resumes,
                matches=matches,
                top_match_lines=top_match_lines,
                apps=apps,
                interviews=interviews,
                readiness=readiness,
                selected_job=selected_job,
                db=db,
            )

        # Log orchestrator chat turn
        from app.agents.base import BaseAgent
        BaseAgent().run_logged(
            ctx,
            action="chatbot_orchestration",
            fn=lambda: {"mode": mode, "summary": f"Consulted {', '.join(agents_consulted)}"},
            input_summary={"query": message[:120], "agents": agents_consulted},
        )

        return {
            "reply": reply,
            "agents_consulted": agents_consulted,
            "mode": mode,
            "readiness_score": readiness["overall_score"],
        }

    @staticmethod
    def _deterministic_chat_reply(
        msg_lower: str,
        profile: Optional[StudentProfile],
        skills: List[str],
        resumes: List[Resume],
        matches: List[JobMatch],
        top_match_lines: List[str],
        apps: List[Application],
        interviews: List[Interview],
        readiness: Dict[str, Any],
        selected_job: Optional[Job],
        db: Session,
    ) -> str:
        if "suitable" in msg_lower or "which job" in msg_lower:
            if top_match_lines:
                return (
                    "Based on your profile skills (" + (", ".join(skills[:6]) or "none listed yet") + "), "
                    "here are your strongest current job matches:\n" + "\n".join(top_match_lines)
                    + "\n\nTip: Open **Smart Job Search** and run the *Find Internships* autonomous workflow to refresh recommendations."
                )
            return (
                "I don't have scored job matches for you yet. Add your technical skills in **Student Profile** "
                "and run a search in **Smart Job Search** so I can compute 0-100 compatibility scores."
            )

        if "not matching" in msg_lower or "why" in msg_lower and "match" in msg_lower:
            target_match = None
            if selected_job:
                target_match = next((m for m in matches if m.job_id == selected_job.id), None)
            if not target_match and matches:
                target_match = matches[0]
            if target_match:
                j = db.query(Job).filter(Job.id == target_match.job_id).first()
                return (
                    f"Compatibility breakdown for **{j.title if j else 'Selected Role'}**: **{target_match.compatibility_score}%**.\n"
                    f"- Skills Score: {target_match.skill_score}% | Experience: {target_match.experience_score}% | Location: {target_match.location_score}%\n"
                    f"- Missing skills causing the gap: {', '.join(target_match.missing_skills) or 'None'}\n"
                    f"- Reason: {target_match.explanation}"
                )
            return "Select or score a job in **Smart Job Search** or **AI Job Analysis** first, and I will explain every missing skill and weight."

        if "resume" in msg_lower or "ats" in msg_lower:
            if resumes:
                r = resumes[0]
                top_tips = [s["recommendation"] for s in (r.suggestions or [])[:3]]
                return (
                    f"Your latest resume (`{r.filename}`) has an **ATS Score of {r.ats_score}/100** and **Structure Score of {r.structure_score}/100**.\n"
                    + ("Top improvements:\n- " + "\n- ".join(top_tips) if top_tips else "Structure looks solid! Tailor it against specific jobs in **Resume Intelligence**.")
                )
            return "You haven't uploaded a PDF resume yet. Upload your text-based PDF in **Resume Intelligence** for real ATS parsing and job-specific tailoring."

        if "interview" in msg_lower or "prepare" in msg_lower:
            return (
                f"To prepare effectively (you currently have {len(interviews)} scheduled interview(s)):\n"
                "1. Open **AI Interview Prep** and generate Technical + HR questions for your target job.\n"
                "2. Answer them in the Mock Interview box to get concept-level feedback.\n"
                "3. Review STAR behavioral stories for your top 2 projects."
            )

        if "skill" in msg_lower or "learn" in msg_lower or "week" in msg_lower or "readiness" in msg_lower:
            missing_pool = []
            for m in matches:
                missing_pool.extend(m.missing_skills or [])
            unique_missing = list(dict.fromkeys(missing_pool))[:5]
            return (
                f"Your current **Placement Readiness Score is {readiness['overall_score']}/100** "
                f"(Tracking {len(apps)} applications).\n"
                "Recommended actions for this week:\n"
                + (f"- Priority skills to learn from your target jobs: **{', '.join(unique_missing)}**\n" if unique_missing else "- Add target roles in Profile and match jobs to identify missing skills.\n")
                + f"- Resume ATS status: {f'{resumes[0].ats_score}/100' if resumes else 'Upload PDF resume'}\n"
                "- Complete 2 mock interview answers and generate a 30-day roadmap in **Skill Gap & Roadmap**."
            )

        return (
            f"Hello! Your Placement Readiness is **{readiness['overall_score']}/100** with **{len(skills)}** skills, "
            f"**{len(apps)}** tracked applications, and **{len(matches)}** matched jobs.\n\n"
            "Try asking me:\n"
            "- *Which jobs are suitable for me?*\n"
            "- *What skills should I learn?*\n"
            "- *How can I improve my resume?*\n"
            "- *What should I do this week to improve placement readiness?*"
        )


orchestrator = CentralOrchestrator()
