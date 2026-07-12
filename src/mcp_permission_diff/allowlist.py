from __future__ import annotations

from dataclasses import dataclass
import fnmatch
import json
from pathlib import Path
from typing import Any

from .diff import Change


@dataclass(frozen=True)
class AllowRule:
    capability: str = "*"
    path: str = "*"
    added: tuple[str, ...] = ("*",)

    @classmethod
    def from_mapping(cls, data: dict[str, Any]) -> "AllowRule":
        added = data.get("added", "*")
        if isinstance(added, str):
            values = (added,)
        elif isinstance(added, list) and all(isinstance(item, str) for item in added):
            values = tuple(added)
        else:
            raise ValueError("allowlist entry 'added' must be a string or list of strings")
        capability = data.get("capability", "*")
        path = data.get("path", "*")
        if not isinstance(capability, str) or not isinstance(path, str):
            raise ValueError("allowlist entry 'capability' and 'path' must be strings")
        return cls(capability=capability, path=path, added=values)

    def allows(self, change: Change) -> bool:
        if not fnmatch.fnmatchcase(change.capability, self.capability):
            return False
        if not fnmatch.fnmatchcase(change.path, self.path):
            return False
        return all(
            any(fnmatch.fnmatchcase(value, pattern) for pattern in self.added)
            for value in change.added
        )


def load_allowlist(path: str | Path) -> list[AllowRule]:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    entries = raw.get("allow", raw) if isinstance(raw, dict) else raw
    if not isinstance(entries, list):
        raise ValueError("allowlist must be a list or an object with an 'allow' list")
    rules: list[AllowRule] = []
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            raise ValueError(f"allowlist entry {index} must be an object")
        rules.append(AllowRule.from_mapping(entry))
    return rules


def apply_allowlist(changes: list[Change], rules: list[AllowRule]) -> list[Change]:
    return [change for change in changes if not any(rule.allows(change) for rule in rules)]
