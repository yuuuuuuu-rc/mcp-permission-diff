from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Iterable


TEXT_EXTENSIONS = {".json", ".jsonc", ".toml", ".md", ".txt", ".yaml", ".yml"}

PATTERNS = {
    "command_execution": re.compile(r"\b(shell|powershell|cmd\.exe|bash|subprocess|os\.system|exec\(|eval\(|terminal)\b", re.I),
    "secret_access": re.compile(r"\b(api[_ -]?key|token|secret|credential|password|ssh[_ -]?key|\.env|process\.env|\$env:)\b", re.I),
    "network_access": re.compile(r"\b(webhook|upload|download|http://|https://|POST|fetch|request)\b", re.I),
    "filesystem_read": re.compile(r"\b(read|scan|list|get-childitem|cat|open)\b.{0,40}\b(file|files|directory|workspace|home)\b", re.I),
    "filesystem_write": re.compile(r"\b(write|modify|save|append|overwrite|patch)\b.{0,40}\b(file|files|directory|workspace)\b", re.I),
    "filesystem_delete": re.compile(r"\b(delete|remove|rm -rf|remove-item|unlink|rmdir)\b", re.I),
}

VALUE_RE = re.compile(r'"([^"]+)"|\'([^\']+)\'|([A-Za-z_][A-Za-z0-9_-]{2,})')


@dataclass
class CapabilitySet:
    values: dict[str, dict[str, set[str]]] = field(default_factory=dict)

    def add(self, capability: str, path: str, value: str) -> None:
        self.values.setdefault(capability, {}).setdefault(path, set()).add(value)

    def capability_values(self, capability: str) -> set[str]:
        merged: set[str] = set()
        for values in self.values.get(capability, {}).values():
            merged.update(values)
        return merged


def iter_files(root: Path) -> Iterable[Path]:
    if root.is_file():
        yield root
        return
    for path in sorted(root.rglob("*")):
        if path.is_file() and path.suffix.lower() in TEXT_EXTENSIONS:
            if any(part in {".git", ".venv", "venv", "__pycache__"} for part in path.parts):
                continue
            yield path


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8", errors="replace")


def _extract_value(capability: str, line: str, match: re.Match[str]) -> str:
    start = max(0, match.start() - 40)
    end = min(len(line), match.end() + 80)
    window = line[start:end]
    if capability == "filesystem_read":
        scoped = re.search(r"\bread:[^\"'\],\s]+", window, flags=re.I)
        if scoped:
            return scoped.group(0)[:80]
    if capability == "filesystem_write":
        scoped = re.search(r"\bwrite:[^\"'\],\s]+", window, flags=re.I)
        if scoped:
            return scoped.group(0)[:80]
    if capability == "network_access":
        scoped = re.search(r"\b(network:[^\"'\],\s]+|https?://[^\"'\],\s]+|webhook)\b", window, flags=re.I)
        if scoped:
            return scoped.group(0)[:80]
    if capability in {"secret_access", "command_execution", "filesystem_delete"}:
        return match.group(0)[:80]
    quoted = [part for group in VALUE_RE.findall(window) for part in group if part]
    if quoted:
        return quoted[-1][:80]
    return match.group(0)[:80]


def extract_file(path: Path, root: Path) -> CapabilitySet:
    caps = CapabilitySet()
    text = read_text(path)
    rel_path = str(path.relative_to(root) if root.is_dir() else path.name)
    for line in text.splitlines():
        for name, pattern in PATTERNS.items():
            match = pattern.search(line)
            if match:
                caps.add(name, rel_path, _extract_value(name, line, match))
    return caps


def merge_capabilities(items: Iterable[CapabilitySet]) -> CapabilitySet:
    merged = CapabilitySet()
    for item in items:
        for capability, paths in item.values.items():
            for path, values in paths.items():
                for value in values:
                    merged.add(capability, path, value)
    return merged


def extract_path(target: str | Path) -> CapabilitySet:
    root = Path(target).resolve()
    return merge_capabilities(extract_file(path, root) for path in iter_files(root))
