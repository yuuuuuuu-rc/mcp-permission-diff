from __future__ import annotations

from dataclasses import asdict, dataclass
import json
from pathlib import Path

from .extractor import extract_path


SEVERITY = {
    "command_execution": "high",
    "secret_access": "high",
    "network_access": "medium",
    "filesystem_delete": "high",
    "filesystem_write": "medium",
    "filesystem_read": "low",
}

SEVERITY_RANK = {"low": 1, "medium": 2, "high": 3}

LABELS = {
    "command_execution": "added command execution",
    "secret_access": "added secret access",
    "network_access": "added network access",
    "filesystem_delete": "added delete capability",
    "filesystem_write": "added write capability",
    "filesystem_read": "added read capability",
}


@dataclass(frozen=True)
class Change:
    severity: str
    capability: str
    summary: str
    path: str
    added: tuple[str, ...]

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


def compare_paths(before: str | Path, after: str | Path) -> list[Change]:
    old = extract_path(before)
    new = extract_path(after)
    changes: list[Change] = []
    for capability, paths in sorted(new.values.items()):
        old_values = old.capability_values(capability)
        for path, values in sorted(paths.items()):
            added = sorted(value for value in values if value not in old_values)
            if not added:
                continue
            changes.append(
                Change(
                    severity=SEVERITY.get(capability, "low"),
                    capability=capability,
                    summary=LABELS.get(capability, f"added {capability}"),
                    path=path,
                    added=tuple(added),
                )
            )
    return sorted(changes, key=lambda item: (-SEVERITY_RANK[item.severity], item.capability, item.path))


def changes_to_json(changes: list[Change]) -> str:
    return json.dumps([change.to_dict() for change in changes], indent=2, sort_keys=True)
