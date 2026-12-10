# Implementation Plan: Command allowlist and blocklist

**Branch**: `003-command-filter` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/003-command-filter/spec.md`

## Summary

Add `COMMAND_BLOCKLIST` and `COMMAND_ALLOWLIST`. A new module parses and validates both at startup and exposes one pure function that decides whether a command line may run: it splits the line into parts (including hidden commands inside substitutions), refuses any `sudo` that has options, then checks the blocklist and the allowlist part by part. `execute_command` calls it before anything is sent over SSH and returns a generic "403 Forbidden" result on refusal, logging the time, client address and command. The gateway's fixed tools are not filtered.

## Technical Context

**Language/Version**: Python 3 (as the gateway uses today; the Dockerfile fixes the exact version)

**Primary Dependencies**: Starlette, uvicorn, `mcp` (FastMCP, `mcp<2`), paramiko, python-dotenv (existing; no new dependency)

**Storage**: N/A (environment settings only)

**Testing**: unittest-style tests under `tests/`; the filter is a pure function, so most tests need no server; the log, refusal-reply, `use_sudo`/`confirm` and no-SSH tests use `httpx` `ASGITransport` and a stubbed SSH client

**Target Platform**: Linux container (Docker)

**Project Type**: web-service (single project, `src/ssh_mcp_server/`)

**Performance Goals**: no measurable change; string handling per command

**Constraints**: a refused command must never reach SSH; a bad entry must stop startup; the client address must reach the tool for logging (research R3); refusal log lines must carry a time (research R5)

**Scale/Scope**: lists of tens of entries; one tool (`execute_command`)

## Constitution Check

The constitution at `.specify/memory/constitution.md` is still Speckit's unfilled template, so there are no gates to apply. Skipped, before and after design.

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
├── ip_allowlist.py      # CHANGED: expose the decided client address to the tool (research R3)
└── server.py            # CHANGED: carry the client address to the tool; call the filter in execute_command; log format with time
tests/
└── test_command_filter.py  # NEW
env.example              # CHANGED
README.md                # CHANGED
```

**Structure Decision**: a separate module with a pure decision function, as with `ip_allowlist.py`, so the rules are tested without SSH.

## Design decisions from the spec

- A refusal is a generic tool result whose text is "403 Forbidden", not an HTTP status (spec FR-007; a tool call's reply travels inside a normal MCP response).
- Matching: an entry matches a part when the part, after removing a plain leading `sudo` and a directory in front of the program, starts with the entry at a word boundary (the next character is a space or the command ends), so `ls` does not match `lsblk` (spec FR-005). A `sudo` with any option makes the whole command refused while either list is set (clarification 1).
- Multi-command lines are split on `;`, `&&`, `||`, `|`, `&` and newlines; the contents of `$(...)` and backticks are checked as extra parts under the same rules (clarification 2).
- An unusable entry is empty after trimming (trailing comma ignored) or contains `;`, `&`, `|`, a backtick, `$` or a newline (clarification 3).
