# Implementation Plan: Client mode

**Branch**: `002-client-mode` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/002-client-mode/spec.md`

## Summary

Add a `CLIENT_MODE` setting that chooses how clients sign in: `claude` (today's OAuth flow, the default), `cline` (a separate bearer token over SSE and the MCP path), `generic` (no sign-in, internal use), or `claude,cline` together. The setting is read and validated at startup by a new module, in the same style as `ip_allowlist.py`, and the existing bearer middleware asks it which tokens are acceptable. Nothing changes when the setting is unset.

## Technical Context

**Language/Version**: Python 3 (as the gateway uses today; the Dockerfile fixes the exact version)

**Primary Dependencies**: Starlette, uvicorn, `mcp` (FastMCP, `mcp<2`), paramiko, python-dotenv (existing; no new dependency)

**Storage**: none (environment settings only)

**Testing**: unittest-style tests under `tests/` using `httpx` `ASGITransport` against the Starlette app, as the existing tests do

**Target Platform**: Linux container (Docker)

**Project Type**: web-service (single project, `src/ssh_mcp_server/`)

**Performance Goals**: no measurable change; one extra comparison per request

**Constraints**: the IP allowlist (spec 001) runs first in every mode; a bad setting must stop startup, never loosen access

**Scale/Scope**: one gateway process; three modes plus one combination

## Constitution Check

The constitution at `.specify/memory/constitution.md` is still Speckit's unfilled template, so there are no gates to apply. Skipped.

## Project Structure

### Documentation (this feature)

```text
specs/002-client-mode/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── client-mode-settings.md
└── tasks.md             # created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
src/ssh_mcp_server/
├── client_mode.py       # NEW: parse and validate CLIENT_MODE and the Cline token; decide whether a bearer is acceptable
└── server.py            # CHANGED: startup check and the bearer middleware use client_mode
tests/
└── test_client_mode.py  # NEW
env.example              # CHANGED: document the settings
README.md                # CHANGED: document the modes
```

**Structure Decision**: one new module beside `ip_allowlist.py`, so the rules can be tested without starting the server, and a small change to the existing middleware.

## Decisions made in this plan (confirmed by the operator 2026-12-10)

- **How the combined mode is switched on**: `CLIENT_MODE` takes a comma separated list. `claude,cline` is the combined mode. `generic` is only valid alone (spec FR-011 says it cannot be part of the combined mode). The spec does not say how the operator turns the combined mode on, so this is a plan decision.
- **Name of the Cline token setting**: `CLINE_TOKEN`. The spec says only "a separate long-lived token".
- **When a bearer is accepted**: in `claude` mode the existing check against the gateway-issued token; in `cline` mode a constant-time comparison with `CLINE_TOKEN`; in the combined mode either; in `generic` mode no check.

## Dependency to resolve before tasks

- **Spec FR-008 versus today's behaviour**: the spec says the fixed configured token (`AUTH_TOKEN`) must not be accepted as a bearer in any mode. Today the issued access token *is* `AUTH_TOKEN`, so `claude` mode accepts it. That requirement cannot be met until the token lifecycle feature (spec 004) issues real per-sign-in tokens. Until then `claude` mode keeps today's check (spec User Story 1 requires "exactly as today"). The task list should sequence spec 004 first, or mark that sentence of FR-008 as satisfied by spec 004.
