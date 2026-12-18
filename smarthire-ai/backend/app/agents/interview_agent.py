"""Agent 6: AI Interview Preparation Agent - generates job-specific questions & evaluates answers."""
import re
from typing import Any, Dict, List, Optional

from app.agents.base import AgentContext, BaseAgent
from app.models import InterviewQuestion, InterviewResponse, Job
from app.services.ai_service import ai_service
from app.services.matching_service import extract_skills_from_text


TECH_QUESTION_BANK: Dict[str, Dict[str, Any]] = {
    "Python": {
        "question": "Explain how Python manages memory and the difference between a list, tuple, and generator for large datasets.",
        "model_answer": "Python uses reference counting plus a cyclic garbage collector. Lists are mutable dynamic arrays stored in memory; tuples are immutable; generators yield items lazily on demand using O(1) memory.",
        "explanation": "Interviewers check whether you understand memory efficiency and Pythonic iteration patterns.",
        "keywords": ["reference counting", "garbage", "mutable", "immutable", "lazy", "memory"],
    },
    "FastAPI": {
        "question": "How does FastAPI achieve high performance and automatic request validation compared to traditional synchronous Python frameworks?",
        "model_answer": "FastAPI builds on Starlette (ASGI) for async concurrency and Pydantic v2 for type-hint-driven validation and serialization, automatically generating OpenAPI schemas.",
        "explanation": "Demonstrates real backend architecture knowledge including ASGI vs WSGI and Pydantic.",
        "keywords": ["asgi", "async", "starlette", "pydantic", "validation", "openapi"],
    },
    "React": {
        "question": "How do you prevent unnecessary re-renders in a complex React dashboard, and when would you choose useMemo or useCallback?",
        "model_answer": "Lift state carefully, split components, key list items stably, and apply React.memo with useCallback/useMemo only when profiling shows expensive computations or prop-reference churn.",
        "explanation": "Shows practical frontend optimization rather than blind memoization.",
        "keywords": ["state", "re-render", "memo", "usecallback", "usememo", "keys", "profiling"],
    },
    "SQL": {
        "question": "What is the difference between INNER JOIN and LEFT JOIN, and how do database indexes speed up slow queries?",
        "model_answer": "INNER JOIN returns only matching rows from both tables; LEFT JOIN keeps all left-table rows with NULLs when unmatched. B-tree indexes reduce lookup complexity from O(N) table scans to O(log N).",
        "explanation": "Core SQL fundamentals tested in almost every fresher and backend interview.",
        "keywords": ["inner", "left", "null", "index", "b-tree", "scan", "complexity"],
    },
    "Machine Learning": {
        "question": "How do you detect and fix overfitting in a supervised machine learning model?",
        "model_answer": "Overfitting shows low training error but high validation error. Fix it via cross-validation, more data, feature selection, regularization (L1/L2), dropout, or early stopping.",
        "explanation": "Evaluates practical model evaluation and bias-variance tradeoff understanding.",
        "keywords": ["validation", "variance", "regularization", "cross-validation", "dropout", "early stopping"],
    },
    "NLP": {
        "question": "How does Retrieval-Augmented Generation (RAG) reduce LLM hallucinations compared to standard prompting?",
        "model_answer": "RAG retrieves relevant verified chunks from an external knowledge base using embeddings/search and grounds the LLM prompt with retrieved context and citations.",
        "explanation": "Key architecture question for modern AI/LLM engineering internships.",
        "keywords": ["retrieval", "embeddings", "context", "grounding", "hallucination", "chunks"],
    },
    "Data Structures & Algorithms": {
        "question": "Given an array of integers, how would you find two numbers adding to a target in O(n) time, and why is a hash map preferred over sorting here?",
        "model_answer": "Iterate once while storing seen value->index in a hash map; check if (target - num) exists in O(1) average lookup. Sorting takes O(n log n) and loses original indices unless tracked.",
        "explanation": "Tests time-space tradeoff reasoning cleanly.",
        "keywords": ["hash", "o(n)", "lookup", "o(1)", "complement", "index"],
    },
}

HR_QUESTIONS: List[Dict[str, Any]] = [
    {
        "topic": "Self Introduction & Motivation",
        "question": "Walk me through a project you built recently, the hardest technical bug you solved, and why this role excites you.",
        "model_answer": "Use the STAR method: Context of the project, specific bottleneck/bug you diagnosed, concrete fix with metrics, and connect your skills directly to the company's domain.",
        "explanation": "Assesses clarity, ownership, and genuine alignment with the role.",
        "keywords": ["project", "problem", "solution", "result", "learned", "role"],
    },
    {
        "topic": "Teamwork & Conflict Resolution",
        "question": "Tell me about a time you disagreed with a teammate on a technical approach. How did you resolve it?",
        "model_answer": "Explain how you listened objectively, compared tradeoffs with benchmarks or criteria, reached consensus respectfully, and kept delivery on schedule.",
        "explanation": "Evaluates maturity, communication, and engineering collaboration.",
        "keywords": ["tradeoff", "listened", "data", "consensus", "team", "outcome"],
    },
    {
        "topic": "Learning Agility",
        "question": "Describe a situation where you had to learn an unfamiliar technology under a tight deadline.",
        "model_answer": "Detail how you broke the topic into minimal deliverables, consulted official docs, built a working prototype, and delivered on time.",
        "explanation": "Crucial for college freshers adapting to production codebases.",
        "keywords": ["deadline", "documentation", "prototype", "structured", "delivered"],
    },
]


class InterviewPrepAgent(BaseAgent):
    name = "InterviewPrepAgent"

    def generate_questions(
        self,
        ctx: AgentContext,
        role_title: str,
        job: Optional[Job],
        question_type: str = "Mixed",
        difficulty: str = "Medium",
        count: int = 5,
    ) -> Dict[str, Any]:
        def _exec():
            target_role = job.title if job else role_title
            skills = extract_skills_from_text(job.description if job else role_title)
            if job and job.requirements and job.requirements.required_skills:
                skills = list(dict.fromkeys((job.requirements.required_skills or []) + skills))

            mode = "deterministic_demo"
            generated_items: List[Dict[str, Any]] = []

            if ai_service.is_live_ai:
                system_prompt = (
                    "You are an AI Interview Preparation Agent. Generate realistic interview questions tailored to the role. "
                    "Return JSON with key 'questions', a list of objects each containing: "
                    "question_type ('Technical' or 'HR'), topic (string), difficulty (string), "
                    "question_text (string), model_answer (string), explanation (string), expected_keywords (list of strings)."
                )
                user_prompt = (
                    f"Role: {target_role}\nCompany: {job.company if job else 'Tech Company'}\n"
                    f"Question Type: {question_type}\nDifficulty: {difficulty}\nCount: {count}\n"
                    f"Key Skills: {skills[:10]}\n"
                    f"JD Summary: {job.ai_summary if job else target_role}"
                )
                ai_data, mode = ai_service.generate_json(system_prompt, user_prompt)
                if ai_data and isinstance(ai_data.get("questions"), list):
                    generated_items = ai_data["questions"][:count]

            if not generated_items:
                generated_items = self._deterministic_questions(target_role, skills, question_type, difficulty, count)

            saved_questions: List[InterviewQuestion] = []
            for item in generated_items:
                q = InterviewQuestion(
                    user_id=ctx.user_id,
                    job_id=job.id if job else None,
                    role_title=target_role,
                    question_type=item.get("question_type", "Technical"),
                    difficulty=item.get("difficulty", difficulty),
                    topic=item.get("topic", "Core Engineering"),
                    question_text=item.get("question_text", ""),
                    model_answer=item.get("model_answer", ""),
                    explanation=item.get("explanation", ""),
                    expected_keywords=item.get("expected_keywords", []),
                )
                ctx.db.add(q)
                saved_questions.append(q)

            ctx.db.commit()
            for q in saved_questions:
                ctx.db.refresh(q)

            return {
                "questions": saved_questions,
                "count": len(saved_questions),
                "mode": mode,
            }

        return self.run_logged(
            ctx,
            action="generate_interview_questions",
            fn=_exec,
            input_summary={"role": role_title, "job_id": job.id if job else None, "type": question_type},
        )

    def evaluate_answer(
        self,
        ctx: AgentContext,
        question: InterviewQuestion,
        user_answer: str,
    ) -> Dict[str, Any]:
        def _exec():
            mode = "deterministic_demo"
            eval_data = None

            if ai_service.is_live_ai:
                system_prompt = (
                    "You are an AI Mock Interview Evaluator. Score the student's answer objectively from 0 to 100. "
                    "Return JSON with: score (number 0-100), feedback (string), weak_areas (list of strings), "
                    "improvement_tips (list of strings)."
                )
                user_prompt = (
                    f"Question ({question.question_type} - {question.topic}): {question.question_text}\n"
                    f"Model Reference: {question.model_answer}\n"
                    f"Student Answer: {user_answer}"
                )
                eval_data, mode = ai_service.generate_json(system_prompt, user_prompt)

            if not eval_data or "score" not in eval_data:
                eval_data = self._deterministic_evaluate(question, user_answer)

            resp_obj = InterviewResponse(
                question_id=question.id,
                user_id=ctx.user_id,
                user_answer=user_answer,
                score=float(min(100.0, max(0.0, eval_data.get("score", 50.0)))),
                feedback=str(eval_data.get("feedback", "")),
                weak_areas=eval_data.get("weak_areas", []),
                improvement_tips=eval_data.get("improvement_tips", []),
            )
            ctx.db.add(resp_obj)
            ctx.db.commit()
            ctx.db.refresh(resp_obj)

            return {
                "evaluation": resp_obj,
                "score": resp_obj.score,
                "mode": mode,
            }

        return self.run_logged(
            ctx,
            action="evaluate_mock_interview_answer",
            fn=_exec,
            input_summary={"question_id": question.id},
        )

    @staticmethod
    def _deterministic_questions(
        role: str, skills: List[str], q_type: str, difficulty: str, count: int
    ) -> List[Dict[str, Any]]:
        results: List[Dict[str, Any]] = []
        tech_topics = [s for s in skills if s in TECH_QUESTION_BANK] or list(TECH_QUESTION_BANK.keys())

        if q_type in ("Technical", "Mixed"):
            for topic in tech_topics:
                if len(results) >= (count if q_type == "Technical" else max(1, count - 2)):
                    break
                bank = TECH_QUESTION_BANK[topic]
                results.append({
                    "question_type": "Technical",
                    "topic": topic,
                    "difficulty": difficulty,
                    "question_text": bank["question"],
                    "model_answer": bank["model_answer"],
                    "explanation": bank["explanation"],
                    "expected_keywords": bank["keywords"],
                })

        if q_type in ("HR", "Mixed"):
            for hr in HR_QUESTIONS:
                if len(results) >= count:
                    break
                results.append({
                    "question_type": "HR",
                    "topic": hr["topic"],
                    "difficulty": difficulty,
                    "question_text": hr["question"],
                    "model_answer": hr["model_answer"],
                    "explanation": hr["explanation"],
                    "expected_keywords": hr["keywords"],
                })

        # Fill remaining slots if needed
        idx = 0
        while len(results) < count:
            topic = tech_topics[idx % len(tech_topics)]
            bank = TECH_QUESTION_BANK[topic]
            results.append({
                "question_type": "Technical",
                "topic": f"{topic} ({role})",
                "difficulty": difficulty,
                "question_text": f"In the context of {role}, {bank['question'][0].lower() + bank['question'][1:]}",
                "model_answer": bank["model_answer"],
                "explanation": bank["explanation"],
                "expected_keywords": bank["keywords"],
            })
            idx += 1

        return results[:count]

    @staticmethod
    def _deterministic_evaluate(question: InterviewQuestion, user_answer: str) -> Dict[str, Any]:
        ans_lower = user_answer.lower()
        words = re.findall(r"\b\w+\b", ans_lower)
        keywords = [k.lower() for k in (question.expected_keywords or [])]

        matched_kw = [kw for kw in keywords if kw in ans_lower]
        missing_kw = [kw for kw in keywords if kw not in ans_lower]

        kw_ratio = (len(matched_kw) / len(keywords)) if keywords else 0.5
        length_score = min(1.0, len(words) / 45.0)
        structure_bonus = 10.0 if any(c in user_answer for c in [".", ";", "\n"]) and len(words) >= 20 else 0.0

        score = round(min(100.0, kw_ratio * 60.0 + length_score * 30.0 + structure_bonus), 1)
        weak_areas = [f"Missing concept: {kw}" for kw in missing_kw[:4]]
        if len(words) < 25:
            weak_areas.append("Answer is too brief; elaborate with concrete examples or tradeoffs.")

        tips = []
        if missing_kw:
            tips.append(f"Explicitly cover key concepts such as: {', '.join(missing_kw[:4])}.")
        if question.question_type == "HR":
            tips.append("Structure behavioral answers using STAR (Situation, Task, Action, Result).")
        else:
            tips.append("Include time/space complexity or practical architecture tradeoffs where relevant.")

        feedback = (
            f"Covered {len(matched_kw)} of {len(keywords)} expected core concepts ({len(words)} words). "
            + ("Strong, well-grounded explanation." if score >= 75 else "Good start; add deeper technical specifics and examples.")
        )
        return {
            "score": score,
            "feedback": feedback,
            "weak_areas": weak_areas,
            "improvement_tips": tips,
        }


interview_prep_agent = InterviewPrepAgent()
