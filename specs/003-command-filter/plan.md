# Implementation Plan: Command allowlist and blocklist

**Branch**: `003-command-filter` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/003-command-filter/spec.md`

## Summary

Add `COMMAND_BLOCKLIST` and `COMMAND_ALLOWLIST`. A new module parses and validates both at startup and exposes one pure function that decides whether a command line may run. `execute_command` calls it before anything is sent over SSH. Refusals are logged with the client address. Only free-form execution is filtered; the fixed tools are not.

## Technical Context

**Language/Version**: Python 3 (as the gateway uses today; the Dockerfile fixes the exact version)

**Primary Dependencies**: Starlette, uvicorn, `mcp` (FastMCP, `mcp<2`), paramiko, python-dotenv (existing; no new dependency)

**Storage**: none (environment settings only)

**Testing**: unittest-style tests under `tests/`; the filter is a pure function, so most tests need no server; a few use `httpx` `ASGITransport`

**Target Platform**: Linux container (Docker)

**Project Type**: web-service (single project, `src/ssh_mcp_server/`)

**Performance Goals**: no measurable change; string work per command

**Constraints**: a refused command must never reach SSH; a bad list entry must stop startup

**Scale/Scope**: lists of tens of entries; one tool (`execute_command`)

## Constitution Check

The constitution at `.specify/memory/constitution.md` is still Speckit's unfilled template, so there are no gates to apply. Skipped.

## Project Structure

### Documentation (this feature)

```text
specs/003-command-filter/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── command-filter-settings.md
└── tasks.md             # created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
src/ssh_mcp_server/
├── command_filter.py    # NEW: parse the two lists, split a command line into parts, decide allow or refuse
└── server.py            # CHANGED: record the client address for the request; call the filter in execute_command
tests/
└── test_command_filter.py  # NEW
env.example              # CHANGED
README.md                # CHANGED
```

**Structure Decision**: a separate module with a pure decision function, as with `ip_allowlist.py`, so the rules are tested without SSH.

## Decisions made in this plan (confirmed by the operator 2026-12-10)

- **What "403" means for a tool call**: `execute_command` is an MCP tool, so the reply to a refused command travels inside a normal tool result; the HTTP status of that response cannot be 403 without parsing every MCP message in middleware. The plan returns a generic tool result reading "403 Forbidden" and does not run the command. The spec's wording was changed from "HTTP 403" to a "403 Forbidden" reply to match.
- **How the tool learns the client address**: the existing IP middleware already resolves it; the plan stores it in a request-scoped context variable so the tool can log it.
- **Matching**: an entry matches a command part when the part, after removing a leading `sudo` (and its flags) and any directory in front of the program, starts with the entry at a word boundary.
- **Command lines with several commands**: split on `;`, `&&`, `||`, `|`, `&` and newlines; the contents of `$(...)` and backticks are also checked as parts. The line is allowed only if every part is allowed and none is blocked.
- **Unusable entry**: empty after trimming (other than the ignored trailing comma), or containing a shell control character (`;`, `&`, `|`, backtick, `$`, newline).
