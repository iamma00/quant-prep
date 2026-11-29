"""A durable negative-result and model-failure log.

The log is JSON Lines. Every entry has a content hash, so a later edit is
visible. The schema is deliberately strict: a missing data snapshot or code
revision is not a formatting problem, it is a reproducibility failure.

Required fields
---------------
id, date, owner, title, claim, data_snapshot, code_revision, method, result,
decision, reason

Optional fields
---------------
tags, links, metrics, hash
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path
from typing import Any

REQUIRED = (
    "id",
    "date",
    "owner",
    "title",
    "claim",
    "data_snapshot",
    "code_revision",
    "method",
    "result",
    "decision",
    "reason",
)
OPTIONAL = ("tags", "links", "metrics", "hash")
DECISIONS = {"reject", "park", "revise", "accept-with-caveat"}


def _canonical(entry: dict[str, Any]) -> str:
    return json.dumps(entry, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def entry_hash(entry: dict[str, Any]) -> str:
    payload = {key: value for key, value in entry.items() if key != "hash"}
    return hashlib.sha256(_canonical(payload).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class EvidenceEntry:
    id: str
    date: str
    owner: str
    title: str
    claim: str
    data_snapshot: str
    code_revision: str
    method: str
    result: str
    decision: str
    reason: str
    tags: tuple[str, ...] = field(default_factory=tuple)
    links: tuple[str, ...] = field(default_factory=tuple)
    metrics: dict[str, float] = field(default_factory=dict)
    hash: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "id": self.id,
            "date": self.date,
            "owner": self.owner,
            "title": self.title,
            "claim": self.claim,
            "data_snapshot": self.data_snapshot,
            "code_revision": self.code_revision,
            "method": self.method,
            "result": self.result,
            "decision": self.decision,
            "reason": self.reason,
        }
        if self.tags:
            payload["tags"] = list(self.tags)
        if self.links:
            payload["links"] = list(self.links)
        if self.metrics:
            payload["metrics"] = dict(self.metrics)
        if self.hash:
            payload["hash"] = self.hash
        return payload

    @classmethod
    def from_dict(cls, raw: dict[str, Any]) -> "EvidenceEntry":
        missing = [key for key in REQUIRED if key not in raw or str(raw[key]).strip() == ""]
        if missing:
            raise ValueError(f"missing required field(s): {', '.join(missing)}")
        unknown = sorted(set(raw) - set(REQUIRED) - set(OPTIONAL))
        if unknown:
            raise ValueError(f"unknown field(s): {', '.join(unknown)}")
        try:
            date.fromisoformat(str(raw["date"]))
        except ValueError as exc:
            raise ValueError(f"date is not ISO YYYY-MM-DD: {raw['date']!r}") from exc
        decision = str(raw["decision"])
        if decision not in DECISIONS:
            raise ValueError(f"decision must be one of {sorted(DECISIONS)}")
        tags = tuple(str(value) for value in raw.get("tags", []))
        links = tuple(str(value) for value in raw.get("links", []))
        metrics = {str(key): float(value) for key, value in dict(raw.get("metrics", {})).items()}
        entry = cls(
            id=str(raw["id"]),
            date=str(raw["date"]),
            owner=str(raw["owner"]),
            title=str(raw["title"]),
            claim=str(raw["claim"]),
            data_snapshot=str(raw["data_snapshot"]),
            code_revision=str(raw["code_revision"]),
            method=str(raw["method"]),
            result=str(raw["result"]),
            decision=decision,
            reason=str(raw["reason"]),
            tags=tags,
            links=links,
            metrics=metrics,
            hash=str(raw.get("hash", "")),
        )
        expected = entry_hash(entry.to_dict())
        if entry.hash and entry.hash != expected:
            raise ValueError(f"hash mismatch for entry {entry.id}")
        return entry


class NegativeResultLog:
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)

    def load(self) -> list[EvidenceEntry]:
        if not self.path.exists():
            return []
        entries: list[EvidenceEntry] = []
        for number, line in enumerate(self.path.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            try:
                raw = json.loads(line)
                entries.append(EvidenceEntry.from_dict(raw))
            except (json.JSONDecodeError, ValueError) as exc:
                raise ValueError(f"{self.path}:{number}: {exc}") from exc
        return entries

    def append(self, entry: EvidenceEntry) -> EvidenceEntry:
        existing = {item.id for item in self.load()}
        if entry.id in existing:
            raise ValueError(f"duplicate evidence id: {entry.id}")
        payload = entry.to_dict()
        payload["hash"] = entry_hash(payload)
        validated = EvidenceEntry.from_dict(payload)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8", newline="\n") as handle:
            handle.write(_canonical(payload) + "\n")
        return validated

    def validate(self) -> list[str]:
        errors: list[str] = []
        seen: set[str] = set()
        try:
            entries = self.load()
        except ValueError as exc:
            return [str(exc)]
        for entry in entries:
            if entry.id in seen:
                errors.append(f"duplicate id: {entry.id}")
            seen.add(entry.id)
            if entry_hash(entry.to_dict()) != entry.hash:
                errors.append(f"hash mismatch: {entry.id}")
        return errors

    def summary(self) -> dict[str, Any]:
        entries = self.load()
        by_decision: dict[str, int] = {}
        for entry in entries:
            by_decision[entry.decision] = by_decision.get(entry.decision, 0) + 1
        return {
            "path": str(self.path),
            "entries": len(entries),
            "by_decision": dict(sorted(by_decision.items())),
            "owners": len({entry.owner for entry in entries}),
        }
