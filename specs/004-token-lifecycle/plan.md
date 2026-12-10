# Implementation Plan: Token lifecycle

**Branch**: `004-token-lifecycle` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/004-token-lifecycle/spec.md`

## Summary

Replace the fixed access token with per-sign-in tokens. A new module issues access tokens (one hour, kept in memory) and refresh tokens (seven days, single use, kept as hashes in `/app/ssh_keys/refresh_tokens.json`), refreshes and revokes them, and revokes a whole sign-in family when a used refresh token is replayed. The token endpoint, a new revocation endpoint, the discovery document and the bearer middleware use it.

## Technical Context

**Language/Version**: Python 3 (as the gateway uses today; the Dockerfile fixes the exact version)

**Primary Dependencies**: Starlette, uvicorn, `mcp` (FastMCP, `mcp<2`), paramiko, python-dotenv (existing; no new dependency)

**Storage**: JSON file `/app/ssh_keys/refresh_tokens.json` for refresh tokens (hashes only); access tokens in memory

**Testing**: unittest-style tests under `tests/`; the token module takes a clock function so tests control time; `httpx` `ASGITransport` for the endpoints

**Target Platform**: Linux container (Docker); the gateway runs as one process

**Project Type**: web-service (single project, `src/ssh_mcp_server/`)

**Performance Goals**: no measurable change; one hash lookup per request

**Constraints**: no token value in any log or in the stored file; a damaged store must not stop startup; single-process locking is enough

**Scale/Scope**: a handful of clients; tens of tokens

## Constitution Check

The constitution at `.specify/memory/constitution.md` is still Speckit's unfilled template, so there are no gates to apply. Skipped.

## Project Structure

### Documentation (this feature)

```text
specs/004-token-lifecycle/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   └── oauth-endpoints.md
└── tasks.md             # created by /speckit-tasks, not by this command
```

### Source Code (repository root)

```text
src/ssh_mcp_server/
├── tokens.py            # NEW: issue, validate, refresh, revoke; refresh-token store
└── server.py            # CHANGED: token endpoint, new revoke route, discovery document, bearer middleware
tests/
└── test_tokens.py       # NEW
README.md                # CHANGED
```

**Structure Decision**: one module owning all token state, so the rules (expiry, rotation, family revocation) are tested without HTTP.

## Decisions made in this plan (to be confirmed)

- **What `AUTH_TOKEN` means afterwards**: the spec says the fixed token is never accepted as a bearer. `AUTH_TOKEN` is today also the switch that turns bearer checking on, and `REQUIRE_AUTH` refuses to start without it. The plan keeps `AUTH_TOKEN` only as that switch (its value is never accepted as a bearer). Whether it should be replaced by a different setting is not decided by the spec.
- **Cline token**: the separate token from spec 002 stays accepted as the clarified exception; the middleware asks `client_mode` first, then `tokens`.
- **Token form**: random URL-safe values; stored and compared as SHA-256 hashes.
- **Discovery document**: `grant_types_supported` lists `authorization_code`, `refresh_token` and `client_credentials` (still offered); `token_endpoint_auth_methods_supported` lists `client_secret_post` and `none` (PKCE sign-in presents no secret). The spec says only "the methods the gateway accepts"; the exact list needs your confirmation.
- **Order with spec 002**: build this feature first; it removes the fixed-token bearer that spec 002's FR-008 forbids.
- **Revocation endpoint**: public like the other OAuth paths, always answers 200.
