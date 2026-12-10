---

description: "Task list for token lifecycle"
---

# Tasks: Token lifecycle

**Input**: Design documents from `/specs/004-token-lifecycle/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/oauth-endpoints.md, quickstart.md

**Tests**: Requested by the spec (SC-005): every behaviour is shown by an automatic test that needs no network, with time controlled by the test.

**Organization**: Tasks are grouped by user story. Paths are from the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependencies)
- **[Story]**: the user story the task belongs to

## Phase 1: Setup

- [ ] T001 Create `tests/test_tokens.py` with the import-path preamble used by the existing tests (repo root and `src` on `sys.path`), a fake clock helper, a temporary directory for the store file, and an empty `TestCase` per user story (US1 to US4)

## Phase 2: Foundational (blocks all user stories)

- [ ] T002 Create `src/ssh_mcp_server/tokens.py` with a token manager that takes a `now()` callable: issue an access token (random, one hour; only its SHA-256 hash kept in memory with family id and expiry), validate an access token (not expired, not revoked), and revoke a whole family (data-model.md "Access token", "Sign-in family", research R1, R4)
- [ ] T003 In `src/ssh_mcp_server/tokens.py` add the refresh-token store at `/app/ssh_keys/refresh_tokens.json` (path overridable for tests): load and save hashed records (hash, family id, client id, expires at, used), write through a temporary file created with mode 0600 and `os.replace`, drop expired entries when writing, treat a missing or damaged file as empty with a WARNING, guard changes with a `threading.Lock` (data-model.md "Store file", research R3, R6, FR-010, FR-011)

**Checkpoint**: the token manager works without HTTP.

## Phase 3: User Story 1 - Access that expires (Priority: P1)

**Goal**: sign-in returns a one-hour access token; expired tokens are refused; the fixed `AUTH_TOKEN` value is no longer a bearer.

**Independent Test**: sign in, use the token at 59 and 61 minutes.

- [ ] T004 [US1] In `tests/test_tokens.py` add tests: an authorization-code sign-in response has `expires_in: 3600`; the access token works at 59 minutes and gets 401 at 61 minutes with the same response as a missing token; the value of `AUTH_TOKEN` is refused as a bearer; a client-credentials sign-in returns an access token and `expires_in` and no refresh token (spec US1/1 to US1/3, FR-001, FR-002, FR-015, FR-016)
- [ ] T005 [US1] In `src/ssh_mcp_server/server.py` change `oauth_token` so the authorization-code and client-credentials grants return an issued access token with `expires_in: 3600` and keep `Cache-Control: no-store` (refresh token added in US2); remove the `AUTH_TOKEN`-unset 503 gate for issuing tokens so sign-in works whether or not `AUTH_TOKEN` is set (research R5, FR-015)
- [ ] T006 [US1] In `src/ssh_mcp_server/server.py` replace `_issued_access_token()` with the token manager's validation and change `BearerAuthMiddleware` and `_is_valid_bearer_header` to accept only an unexpired, unrevoked issued access token, leaving one clearly marked place where the Cline token from the client mode feature (spec 002) is accepted; keep `AUTH_TOKEN` only as the switch that turns bearer checking on and never accept its value (FR-015)

## Phase 4: User Story 2 - Stay signed in without asking the person again (Priority: P1)

**Goal**: a refresh token gives a new pair; single use; seven days; replay revokes the family.

**Independent Test**: sign in, refresh, replay the old refresh token.

- [ ] T007 [US2] In `tests/test_tokens.py` add tests: a refresh gives a new access and refresh token; the used refresh token is refused with `invalid_grant`; presenting it again also revokes the family's tokens and logs one WARNING; a refresh token older than seven days is refused; unknown, expired and revoked tokens all give the same `invalid_grant`; a token issued before a restart (a new manager on the same file) still works; a missing or corrupt store file leaves the manager working with no refresh tokens and a WARNING; two simultaneous refreshes with one token succeed once; the store file contains no value that can be presented as a token and is created readable only by the gateway (mode 0600); with `AUTH_TOKEN` unset a sign-in, a refresh and a revoke all work; several refreshes in a row, each within seven days, keep the client signed in; a refresh with a different `client_id` is refused with `invalid_grant` and the right client can still refresh afterwards; a refresh request with a missing or malformed parameter returns the standard error and leaves the store unchanged; no log line holds a token (spec US2/1 to US2/5, FR-003 to FR-007, FR-010, FR-011, FR-013)
- [ ] T008 [US2] In `src/ssh_mcp_server/tokens.py` add refresh-token issue (seven days, with a family id and the `client_id` of the sign-in), exchange (refused unless the request names the same `client_id`, without marking the token used; otherwise mark used and issue the next pair in the family) and replay handling (revoke the family, log a WARNING without token values)
- [ ] T009 [US2] In `src/ssh_mcp_server/server.py` return a refresh token from the authorization-code grant only, and store the request's `client_id` with it, and handle `grant_type=refresh_token` in `oauth_token`, requiring the same `client_id`, answering `400 {"error": "invalid_grant"}` with no further detail on any refusal and `400 {"error": "invalid_request"}` for a missing or malformed parameter (FR-003, FR-004, FR-006, FR-016)

## Phase 5: User Story 3 - Cut a client off (Priority: P2)

**Goal**: revoke a token so it stops working at once.

**Independent Test**: revoke a refresh token; it and its access tokens stop working.

- [ ] T010 [US3] In `tests/test_tokens.py` add tests: no log line holds a token on the revoke path; revoking a refresh token revokes it and the family's access tokens; revoking an access token stops it working; revoking an unknown or already revoked token answers 200 as for a known one; a wrong or missing `token_type_hint` still works (spec US3/1 to US3/3, FR-008, FR-009)
- [ ] T011 [US3] In `src/ssh_mcp_server/tokens.py` add `revoke(token, hint)` that finds the token among access and refresh tokens regardless of the hint and revokes it, and its family for a refresh token (research R7)
- [ ] T012 [US3] In `src/ssh_mcp_server/server.py` add the `POST /oauth/revoke` route (form or JSON, always answering 200 with an empty body) and add `/oauth/revoke` to `_is_public_oauth_path`

## Phase 6: User Story 4 - Clients can discover the new abilities (Priority: P2)

**Goal**: the discovery document describes refresh and revocation.

**Independent Test**: read the document.

- [ ] T013 [US4] In `tests/test_tokens.py` add a test that `/.well-known/oauth-authorization-server` lists `authorization_code`, `refresh_token` and `client_credentials`, gives `revocation_endpoint`, and lists `client_secret_post` and `none` (spec US4/1, FR-012)
- [ ] T014 [US4] In `src/ssh_mcp_server/server.py` update `oauth_authorization_server_metadata` accordingly

## Phase 7: Polish & Cross-Cutting

- [ ] T015 [P] In `README.md` describe the lifetimes, the refresh and revocation calls, where the store lives, and that the value of `AUTH_TOKEN` is no longer a bearer (FR-014)
- [ ] T016 [P] In `env.example` update the `AUTH_TOKEN` comment to say it only turns bearer checking on (FR-014)
- [ ] T017 Run the quickstart scenarios in `specs/004-token-lifecycle/quickstart.md` and the full test suite

## Dependencies & Execution Order

- Phase 2 blocks all user stories: T002 before T003.
- User stories: US1 (T004 to T006), then US2 (T007 to T009), US3 (T010 to T012), US4 (T013, T014).
- Tasks in `src/ssh_mcp_server/server.py` (T005, T006, T009, T012, T014) touch the same file and run in order.
- T015 and T016 run in parallel, after the user stories.
- Build this feature before the client mode feature (spec 002): that feature's rule that the fixed token is never a bearer depends on T006. The Cline-token exception in FR-015 is built and tested there.

## Parallel Example

After the user stories: T015 and T016 (documentation) can run together.

## Implementation Strategy

MVP is Phase 1 to 3 (US1): short-lived tokens, and the fixed token no longer accepted. Refresh (US2) must follow before any client relies on it, because one-hour tokens are unusable without it.
