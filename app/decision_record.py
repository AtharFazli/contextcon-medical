"""Append-only decision record, one JSON object per tool attempt."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

SCHEMA_VERSION = 1


def new_record(
    run_id: str,
    attempt_id: str,
    agent: str,
    role: str,
    packs: list[str],
    tool: str,
    query: str,
    status: str,
    *,
    blocked_level: str | None = None,
    platform_outcome: dict[str, Any] | None = None,
    evidence_ids: list[str] | None = None,
    decision: str | None = None,
    unknown_kind: str | None = None,
    unknown_detail: str = "",
    metrics: dict[str, Any] | None = None,
) -> dict[str, Any]:
    if status not in ("ok", "denied", "error"):
        raise ValueError(f"invalid status: {status}")
    if status == "denied" and not blocked_level:
        raise ValueError("a denied attempt must carry blocked_level")
    return {
        "schema_version": SCHEMA_VERSION,
        "run_id": run_id,
        "attempt_id": attempt_id,
        "correlation_id": attempt_id,
        "platform_conversation_id": None,
        "agent": agent,
        "role": role,
        "packs": list(packs),
        "tool": tool,
        "query": query,
        "status": status,
        "blocked_level": blocked_level,
        "platform_outcome": platform_outcome,
        "evidence_ids": list(evidence_ids or []),
        "decision": decision,
        "unknown": {"kind": unknown_kind, "detail": unknown_detail},
        "metrics": metrics or {},
    }


def append_record(path: str | Path, record: dict[str, Any]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def read_records(path: str | Path) -> list[dict[str, Any]]:
    target = Path(path)
    if not target.exists():
        return []
    return [json.loads(line) for line in target.read_text(encoding="utf-8").splitlines() if line.strip()]