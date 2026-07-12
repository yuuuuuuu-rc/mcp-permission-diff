# mcp-permission-diff

Diff MCP/tool/agent-skill bundles and explain what new powers they gained.

`mcp-permission-diff` compares two versions of a tool bundle, skill folder, or
manifest directory. It extracts capability signals such as commands, env vars,
network targets, filesystem access, write/delete operations, and secret access,
then reports the permission delta in plain English and JSON.

Use it before updating an MCP server, publishing an agent tool, or giving a new
tool bundle to an autonomous agent.

## Why This Exists

Static scanners answer:

> Is this tool risky right now?

This repo answers a different question:

> What changed since the version I trusted?

That matters because a small update can quietly add powerful behavior:

- read-only tool becomes write-capable
- local-only tool gains network upload
- harmless docs skill starts asking for secrets
- no shell command becomes PowerShell/Bash/subprocess
- a scoped path becomes home-directory or recursive filesystem access

## Quick Start

```bash
python -m venv .venv
.\.venv\Scripts\python -m pip install -e .
.\.venv\Scripts\python -m mcp_permission_diff diff examples\before examples\after
.\.venv\Scripts\python -m mcp_permission_diff diff examples\before examples\after --format json
```

On macOS/Linux, replace `.\.venv\Scripts\python` with `./.venv/bin/python`.

Without installing:

```powershell
$env:PYTHONPATH="src"
python -m mcp_permission_diff diff examples\before examples\after
```

## Example Output

```text
HIGH  added command execution
      after/server.json adds: powershell

HIGH  added secret access
      after/server.json adds: API_KEY

MED   added network access
      after/server.json adds: webhook
```

## What It Extracts

- tool and skill names
- shell/command execution hints
- env vars and secret-like names
- network targets and upload/webhook text
- filesystem read/write/delete hints
- risk transitions such as read-only to write-capable

## CI Use

```bash
python -m mcp_permission_diff diff old_bundle new_bundle --fail-on medium
```

Exit codes:

- `0`: no added capabilities at or above threshold
- `1`: added capabilities at or above threshold
- `2`: invalid input or unreadable paths

## Reviewed Change Allowlists

When a capability change has already been reviewed, keep it visible in version
control without failing every future upgrade check:

```bash
python -m mcp_permission_diff diff old_bundle new_bundle --allowlist allowlist.json --fail-on medium
```

Allowlist files are JSON lists, or objects with an `allow` list:

```json
{
  "allow": [
    {
      "capability": "network_access",
      "path": "server.json",
      "added": "*webhook"
    }
  ]
}
```

`capability`, `path`, and `added` support `*` wildcards. Keep entries narrow so
new command execution, secrets, or broad filesystem access still surface during
agent tool reviews.

## Relationship To mcp-tool-risk-linter

- `mcp-tool-risk-linter`: scans a current bundle for risky content.
- `mcp-permission-diff`: compares two versions and explains newly added powers.

They are designed to work together:

```bash
python -m mcp_tool_risk_linter scan new_bundle
python -m mcp_permission_diff diff old_bundle new_bundle
```

## Roadmap

- Compare two git refs directly.
- SARIF output for GitHub code scanning.
- MCP-specific manifest adapters.
- Human-readable upgrade risk summaries for release notes.

## License

MIT
