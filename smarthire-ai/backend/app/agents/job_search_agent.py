"""Agent 2: Intelligent Job Search Agent - fetches, deduplicates, categorizes, and saves jobs."""
from typing import Any, Dict, List

from app.agents.base import AgentContext, BaseAgent
from app.models import Job
from app.services.job_service import job_service


class JobSearchAgent(BaseAgent):
    name = "JobSearchAgent"

    def search_and_persist(
        self,
        ctx: AgentContext,
        query: str = "",
        location: str = "",
        company: str = "",
        job_type: str = "",
        experience_category: str = "",
        remote_only: bool = False,
        provider: str = "auto",
        limit: int = 20,
    ) -> Dict[str, Any]:
        def _exec():
            raw_jobs, used_provider = job_service.search_jobs(
                query=query,
                location=location,
                company=company,
                job_type=job_type,
                experience_category=experience_category,
                remote_only=remote_only,
                provider=provider,
                limit=limit,
            )

            persisted: List[Job] = []
            for item in raw_jobs:
                existing = None
                if item.get("external_id"):
                    existing = (
                        ctx.db.query(Job)
                        .filter(
                            Job.external_id == item["external_id"],
                            Job.source_provider == item["source_provider"],
                        )
                        .first()
                    )
                if not existing:
                    existing = (
                        ctx.db.query(Job)
                        .filter(Job.title == item["title"], Job.company == item["company"])
                        .first()
                    )
                if existing:
                    persisted.append(existing)
                else:
                    job_obj = Job(**item)
                    ctx.db.add(job_obj)
                    ctx.db.commit()
                    ctx.db.refresh(job_obj)
                    persisted.append(job_obj)

            ctx.shared_state["discovered_jobs"] = persisted
            return {
                "jobs": persisted,
                "provider_used": used_provider,
                "count": len(persisted),
                "mode": "external_api" if used_provider != "demo_catalog" else "deterministic_demo",
            }

        return self.run_logged(
            ctx,
            action="search_and_deduplicate_jobs",
            fn=_exec,
            input_summary={"query": query, "location": location, "job_type": job_type, "provider": provider},
        )


job_search_agent = JobSearchAgent()
