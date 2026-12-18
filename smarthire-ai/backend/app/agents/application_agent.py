"""Agent 7: Application Management Agent - tracks statuses, interviews, and generates progress reports."""
from datetime import datetime, timezone
from typing import Any, Dict

from app.agents.base import AgentContext, BaseAgent
from app.models import Application, Interview
from app.services.notification_service import sync_upcoming_reminders


class ApplicationManagementAgent(BaseAgent):
    name = "ApplicationManagementAgent"

    def generate_progress_report(self, ctx: AgentContext) -> Dict[str, Any]:
        def _exec():
            apps = ctx.db.query(Application).filter(Application.user_id == ctx.user_id).all()
            interviews = (
                ctx.db.query(Interview)
                .filter(Interview.user_id == ctx.user_id, Interview.status == "Scheduled")
                .order_by(Interview.scheduled_at.asc())
                .all()
            )
            created_reminders = sync_upcoming_reminders(ctx.db, ctx.user_id)

            by_status = {
                "Saved": 0,
                "Applied": 0,
                "Assessment": 0,
                "Interview": 0,
                "Selected": 0,
                "Rejected": 0,
            }
            for a in apps:
                by_status[a.status] = by_status.get(a.status, 0) + 1

            total_submitted = sum(by_status[s] for s in ["Applied", "Assessment", "Interview", "Selected", "Rejected"])
            conversion = round(((by_status["Interview"] + by_status["Selected"]) / total_submitted * 100.0), 1) if total_submitted else 0.0

            now = datetime.now(timezone.utc)
            upcoming_count = 0
            for iv in interviews:
                dt = iv.scheduled_at
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                if dt >= now:
                    upcoming_count += 1

            summary = (
                f"Tracking {len(apps)} total job opportunities ({total_submitted} submitted, "
                f"{by_status['Interview']} in interview stage, {upcoming_count} upcoming interviews). "
                f"Interview conversion rate: {conversion}%."
            )

            return {
                "total_tracked": len(apps),
                "total_submitted": total_submitted,
                "by_status": by_status,
                "upcoming_interviews": upcoming_count,
                "conversion_rate": conversion,
                "new_reminders_created": len(created_reminders),
                "summary": summary,
                "mode": "deterministic_demo",
            }

        return self.run_logged(
            ctx,
            action="generate_application_progress_report",
            fn=_exec,
            input_summary={"user_id": ctx.user_id},
        )


application_management_agent = ApplicationManagementAgent()
