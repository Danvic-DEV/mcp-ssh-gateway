# Implementation Plan: Token lifecycle

**Branch**: `004-token-lifecycle` | **Date**: 2026-12-10 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `/specs/004-token-lifecycle/spec.md`

## Summary

Replace the fixed access token with per-sign-in tokens. A new module issues access tokens (one hour, kept in memory) and refresh tokens (seven days, single use, bound to the `client_id` of the sign-in, kept as hashes in `/app/ssh_keys/refresh_tokens.json`), refreshes and revokes them, and revokes a whole sign-in family when a used refresh token is replayed. The token endpoint, a new revocation endpoint, the discovery document and the bearer middleware use it.

## Technical Context

**Language/Version**: Python 3 (as the gateway uses today; the Dockerfile fixes the exact version)

**Primary Dependencies**: Starlette, uvicorn, `mcp` (FastMCP, `mcp<2`), paramiko, python-dotenv (existing; no new dependency)

**Storage**: JSON file `/app/ssh_keys/refresh_tokens.json` for refresh-token hashes; access tokens in memory

**Testing**: unittest-style tests under `tests/`; the token module takes a clock function so tests control time; `httpx` `ASGITransport` for the endpoints

**Target Platform**: Linux container (Docker); one gateway process

**Project Type**: web-service (single project, `src/ssh_mcp_server/`)

**Performance Goals**: no measurable change; one hash lookup per request

**Constraints**: no token value in any log or in the stored file; the stored file readable only by the gateway; a damaged store must not stop startup; single-process locking is enough

**Scale/Scope**: a handful of clients; tens of tokens

## Constitution Check

The constitution at `.specify/memory/constitution.md` is still Speckit's unfilled template, so there are no gates to apply. Skipped, before and after design.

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
env.example              # CHANGED (AUTH_TOKEN comment)
```

**Structure Decision**: one module owning all token state, so expiry, rotation and family revocation are tested without HTTP.

## Design decisions from the spec

- `AUTH_TOKEN` stays only as the switch that turns bearer checking on (and what `REQUIRE_AUTH` checks); its value is never accepted as a bearer. A new replacement setting was rejected because it would break deployments that set only `AUTH_TOKEN`.
- The separate Cline token from the client mode feature (spec 002) stays accepted as the clarified exception; the middleware asks that module first, then `tokens`.
- Sign-in, refresh and revocation work whether or not `AUTH_TOKEN` is set; the `oauth_token` gate that returns 503 when `AUTH_TOKEN` is unset is removed for issuing tokens (clarification 4).
- A refresh token is bound to the `client_id` of the sign-in that issued it; a different `client_id` is refused as `invalid_grant` (clarification 2).
- Discovery document: `grant_types_supported` lists `authorization_code`, `refresh_token` and `client_credentials`; `token_endpoint_auth_methods_supported` lists `client_secret_post` and `none`.
- Build this feature before spec 002: it removes the fixed-token bearer that spec 002 forbids.

## Notes for tasks

- The Cline-token exception is built and tested in spec 002; this feature leaves a single place in the middleware where it plugs in.
- Only authorization-code sign-ins receive a refresh token (FR-003, FR-016).
