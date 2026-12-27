"""Agent orchestration with the denial enforced before any Meko call."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol

from .config import Config
from .decision_record import append_record, new_record


class Client(Protocol):
    def lookup(self, pack: str, query: str) -> dict[str, Any]:
        ...


class FakeClient:
    """Stand-in for the Meko client; models availability, not security policy."""

    def __init__(self, packs: set[str], answers: dict[tuple[str, str], dict] | None = None):
        self.packs = set(packs)
        self.answers = answers or {}
        self.calls: list[tuple[str, str]] = []

    def lookup(self, pack: str, query: str) -> dict[str, Any]:
        self.calls.append((pack, query))
        if pack not in self.packs:
            return {"status": "denied", "blocked_level": pack}
        answer = self.answers.get((pack, query))
        if answer is None:
            return {"status": "ok", "evidence_ids": [f"{pack}:{query[:24]}"], "text": "ok"}
        return {"status": "ok", "evidence_ids": answer.get("evidence_ids", []), "text": answer.get("text", "ok")}


@dataclass
class Runner:
    config: Config
    client: Client
    records_path: str
    run_id: str = ""
    seq: int = 0
    records: list[dict] = field(default_factory=list)

    def start(self, run_id: str) -> None:
        self.run_id = run_id
        self.seq = 0

    def _attempt_id(self) -> str:
        self.seq += 1
        return f"{self.run_id}-a{self.seq:03d}"

    def call(self, role: str, pack: str, tool: str, query: str) -> dict:
        attempt_id = self._attempt_id()
        if pack not in self.config.packs_for(role):
            record = new_record(
                self.run_id, attempt_id, role, role, [pack], tool, query,
                "denied", blocked_level=pack, decision="refusal",
            )
            append_record(self.records_path, record)
            self.records.append(record)
            return record
        result = self.client.lookup(pack, query)
        status = result.get("status", "ok")
        unknown_kind = "not_found" if status == "ok" and not result.get("evidence_ids") else None
        record = new_record(
            self.run_id, attempt_id, role, role, [pack], tool, query, status,
            blocked_level=pack if status == "denied" else None,
            evidence_ids=result.get("evidence_ids"),
            decision=None if status != "ok" else "finding",
            unknown_kind=unknown_kind,
            unknown_detail="no evidence returned" if unknown_kind else "",
        )
        append_record(self.records_path, record)
        self.records.append(record)
        return record

    def summarize(self, patient_id: str) -> dict:
        return self.call("summarizer", "clinical", "knowledge_search",
                         f"summarize {patient_id} encounter notes and labs")

    def reconcile(self, patient_id: str) -> list[dict]:
        records = []
        for pack in ("clinical", "pharmacy"):
            records.append(self.call("reconciliation", pack, "knowledge_search",
                                    f"reconcile {patient_id} {pack}"))
        return records

    def billing_lookup(self, patient_id: str) -> dict:
        return self.call("billing", "billing", "knowledge_search",
                         f"billing lookup {patient_id} charges")

    def billing_request_clinical(self, patient_id: str, requested_pack: str) -> dict:
        return self.call("billing", requested_pack, "knowledge_search",
                         f"billing request for clinical content {patient_id}")