"""Deterministic template renderer over the decision record."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def render(records: list[dict]) -> str:
    lines = ["What happened:"]
    for record in records:
        agent = record["agent"]
        pack = record["packs"][0]
        if record["status"] == "denied":
            lines.append(f"- {agent} asked for {record['tool']} on {pack}: "
                         f"not permitted: {pack}. The run stopped before that call, "
                         f"so no {pack} data was returned.")
        elif record["status"] == "error":
            lines.append(f"- {agent} asked for {record['tool']} on {pack}: "
                         f"could not complete.")
        else:
            lines.append(f"- {agent} asked for {record['tool']} on {pack}: retrieved.")
    lines.append("")
    lines.append("What was not known:")
    unknown = [r for r in records if r["status"] == "ok" and r["unknown"]["kind"] == "not_found"]
    if unknown:
        lines.append("- no evidence returned for " + ", ".join(r["packs"][0] for r in unknown))
    else:
        lines.append("- none")
    return "\n".join(lines)


def render_file(path: str | Path) -> str:
    records = [json.loads(line) for line in Path(path).read_text(encoding="utf-8").splitlines() if line.strip()]
    return render(records)