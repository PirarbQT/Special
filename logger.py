from __future__ import annotations
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


@dataclass
class TraceEvent:
    ts: str
    step: str
    agent: str
    tool: Optional[str]
    status: str
    detail: str
    meta: Dict[str, Any]


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


class TraceLogger:
    def __init__(self) -> None:
        self.events: List[TraceEvent] = []

    def log(
        self,
        *,
        step: str,
        agent: str,
        status: str,
        detail: str,
        tool: Optional[str] = None,
        meta: Optional[Dict[str, Any]] = None,
    ) -> None:
        self.events.append(
            TraceEvent(
                ts=_now_iso(),
                step=step,
                agent=agent,
                tool=tool,
                status=status,
                detail=detail,
                meta=meta or {},
            )
        )

    def to_dict_list(self) -> List[Dict[str, Any]]:
        return [asdict(e) for e in self.events]