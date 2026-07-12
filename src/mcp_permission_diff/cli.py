from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .allowlist import apply_allowlist, load_allowlist
from .diff import SEVERITY_RANK, changes_to_json, compare_paths


def print_text(changes) -> None:
    if not changes:
        print("No added capabilities.")
        return
    for change in changes:
        print(f"{change.severity.upper():5} {change.summary}")
        print(f"      {change.path} adds: {', '.join(change.added)}")


def cmd_diff(args: argparse.Namespace) -> int:
    before = Path(args.before)
    after = Path(args.after)
    if not before.exists():
        print(f"before path does not exist: {before}", file=sys.stderr)
        return 2
    if not after.exists():
        print(f"after path does not exist: {after}", file=sys.stderr)
        return 2
    changes = compare_paths(before, after)
    if args.allowlist:
        try:
            changes = apply_allowlist(changes, load_allowlist(args.allowlist))
        except (OSError, ValueError) as exc:
            print(f"invalid allowlist: {exc}", file=sys.stderr)
            return 2
    if args.format == "json":
        print(changes_to_json(changes))
    else:
        print_text(changes)
    threshold = SEVERITY_RANK[args.fail_on]
    return 1 if any(SEVERITY_RANK[change.severity] >= threshold for change in changes) else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Diff MCP/tool/skill bundle permissions.")
    subparsers = parser.add_subparsers(dest="command", required=True)
    diff = subparsers.add_parser("diff", help="compare old and new bundle folders")
    diff.add_argument("before", type=Path)
    diff.add_argument("after", type=Path)
    diff.add_argument("--format", choices=("text", "json"), default="text")
    diff.add_argument("--fail-on", choices=("low", "medium", "high"), default="high")
    diff.add_argument("--allowlist", type=Path, help="JSON file of reviewed capability changes to ignore")
    diff.set_defaults(func=cmd_diff)
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
