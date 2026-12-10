# Implementation Plan: Client mode

**Branch**: `002-client-mode` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/002-client-mode/spec.md`

## Summary

Add a `CLIENT_MODE` setting that chooses how clients sign in: `claude` (today's OAuth flow, the default), `cline` (a separate Cline token as bearer over SSE and the MCP path), `generic` (no sign-in, internal use), or `claude,cline` together. A new module reads and validates the setting at startup, in the same style as `ip_allowlist.py`, and the existing bearer middleware asks it which bearers are acceptable. Nothing changes when the setting is unset.

## Technical Context

**Language/Version**: Python 3 (as the gateway uses today; the Dockerfile fixes the exact version)

**Primary Dependencies**: Starlette, uvicorn, `mcp` (FastMCP, `mcp<2`), paramiko, python-dotenv (existing; no new dependency)

**Storage**: N/A (environment settings only)

**Testing**: unittest-style tests under `tests/` using `httpx` `ASGITransport` against the Starlette app, as the existing tests do

**Target Platform**: Linux container (Docker)

**Project Type**: web-service (single project, `src/ssh_mcp_server/`)

**Performance Goals**: no measurable change; one extra comparison per request

**Constraints**: the IP allowlist (spec 001) runs first in every mode; a bad setting must stop startup, never loosen access

**Scale/Scope**: one gateway process; three modes plus one combination

## Constitution Check

The constitution at `.specify/memory/constitution.md` is still Speckit's unfilled template, so there are no gates to apply. Skipped, before and after design.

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
├── client_mode.py       # NEW: parse and validate CLIENT_MODE and CLINE_TOKEN; decide whether a bearer is acceptable
└── server.py            # CHANGED: startup check; the bearer middleware uses client_mode
tests/
└── test_client_mode.py  # NEW
env.example              # CHANGED
README.md                # CHANGED
```

**Structure Decision**: one new module beside `ip_allowlist.py`, so the rules are tested without starting the server, and a small change to the existing middleware.

## Decisions (operator confirmed 2026-12-10)

- The combined mode is switched on with `CLIENT_MODE=claude,cline`; `generic` is valid only alone. The Cline token setting is `CLINE_TOKEN`.
- A bearer is acceptable when: `claude` is on and it is a valid gateway-issued token; or `cline` is on and it equals `CLINE_TOKEN`; or the mode is `generic`.
- Selecting `cline` (or the combined mode) turns bearer checking on whether or not `AUTH_TOKEN` is set. `AUTH_TOKEN` only turns checking on for `claude` mode, and its value is never accepted as a bearer.

## Dependency on spec 004

The fixed `AUTH_TOKEN` value must not be accepted as a bearer in any mode (spec FR-008), but today the issued token is that value. Build the token lifecycle feature (spec 004) first. The `claude` mode check in this feature then calls spec 004's issued-token check.
