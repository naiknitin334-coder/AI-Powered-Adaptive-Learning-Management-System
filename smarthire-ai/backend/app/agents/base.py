"""Base Agent abstraction with shared context and database execution logging."""
from dataclasses import dataclass, field
import time
from typing import Any, Dict, Optional
import uuid
from sqlalchemy.orm import Session

from app.models import AIAgentExecutionLog


@dataclass
class AgentContext:
    db: Session
    user_id: int
    workflow_id: str = field(default_factory=lambda: uuid.uuid4().hex[:16])
    shared_state: Dict[str, Any] = field(default_factory=dict)


class BaseAgent:
    name: str = "BaseAgent"

    def run_logged(
        self,
        ctx: AgentContext,
        action: str,
        fn,
        input_summary: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        t0 = time.perf_counter()
        status = "completed"
        mode = "deterministic_demo"
        error_msg = ""
        result: Dict[str, Any] = {}
        try:
            result = fn()
            mode = result.get("mode", "deterministic_demo")
            return result
        except Exception as exc:
            status = "failed"
            error_msg = str(exc)
            raise
        finally:
            duration_ms = int((time.perf_counter() - t0) * 1000)
            log_entry = AIAgentExecutionLog(
                user_id=ctx.user_id,
                workflow_id=ctx.workflow_id,
                agent_name=self.name,
                action=action,
                status=status,
                mode=mode,
                input_summary=input_summary or {},
                output_summary={
                    k: v
                    for k, v in (result or {}).items()
                    if k in {"count", "score", "compatibility_score", "ats_score", "mode", "summary", "target_role"}
                },
                error_message=error_msg,
                duration_ms=duration_ms,
            )
            ctx.db.add(log_entry)
            ctx.db.commit()
