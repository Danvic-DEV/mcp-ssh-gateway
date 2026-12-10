---

description: "Task list for client mode"
---

# Tasks: Client mode

**Input**: Design documents from `/specs/002-client-mode/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/client-mode-settings.md, quickstart.md. Spec 004 (token lifecycle) is built first.

**Tests**: Requested by the spec (SC-004): every behaviour is shown by an automatic test that needs no network.

**Organization**: Tasks are grouped by user story. Paths are from the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependencies)
- **[Story]**: the user story the task belongs to

## Phase 1: Setup

- [ ] T001 Create `tests/test_client_mode.py` with the import-path preamble used by the existing tests (repo root and `src` on `sys.path`) and an empty `TestCase` per user story (US1 to US4)

## Phase 2: Foundational (blocks all user stories)

- [ ] T002 Create `src/ssh_mcp_server/client_mode.py` with a function that parses `CLIENT_MODE` into a set of modes: unset or blank gives `{claude}`; entries split on commas, spaces and letter case ignored, empty entries ignored; an unknown entry raises `ValueError` naming `CLIENT_MODE` and the entry; `generic` together with another entry raises `ValueError` naming `CLIENT_MODE` (data-model.md "Client mode setting", FR-001, FR-002, FR-006, FR-011)
- [ ] T003 In `src/ssh_mcp_server/client_mode.py` add parsing of `CLINE_TOKEN` (required and non-blank when `cline` is in the mode set, else ignored; the error names `CLINE_TOKEN`) and a decision function `bearer_acceptable(modes, bearer, issued_check, cline_token)`: true for `generic`; otherwise true if (`claude` in modes and `issued_check(bearer)` passes) or (`cline` in modes and the bearer equals the Cline token by `secrets.compare_digest`); never true for the value of `AUTH_TOKEN` (data-model.md "Decision", FR-004, FR-008, FR-011)
- [ ] T004 In `src/ssh_mcp_server/client_mode.py` add `bearer_checking_enabled(modes, auth_token)`: true when `cline` is in the modes or `auth_token` is set; false for `generic` (data-model.md "Bearer checking switch", FR-004)

**Checkpoint**: the functions exist and can be called from tests without starting the server.

## Phase 3: User Story 1 - Keep working as today for Claude Desktop (Priority: P1)

**Goal**: with `CLIENT_MODE` unset or `claude`, behaviour is as it is after the token lifecycle feature, and otherwise unchanged.

**Independent Test**: run the existing tests plus the new US1 tests with the setting unset and set to `claude`.

- [ ] T005 [US1] In `tests/test_client_mode.py` add tests: unset, blank and `claude` all give `{claude}`; with `AUTH_TOKEN` set in the fixture, the app from `ssh_mcp_server.server` and an `ASGITransport` client, a request to `/mcp` with no valid bearer gets 401 with `WWW-Authenticate: Bearer`, and `/.well-known/oauth-authorization-server` answers as before (spec US1/1 and US1/2, FR-002, FR-003)
- [ ] T006 [US1] In `src/ssh_mcp_server/server.py` read `CLIENT_MODE` and `CLINE_TOKEN` at import through `client_mode.py`, and change `BearerAuthMiddleware` to use `bearer_checking_enabled` and `bearer_acceptable`, passing the token manager's access-token validation introduced by the token lifecycle feature (spec 004, `src/ssh_mcp_server/tokens.py`); `claude` mode must behave as it does after that feature

## Phase 4: User Story 4 - Mistakes are caught at startup (Priority: P2)

**Goal**: a bad `CLIENT_MODE` or a missing Cline token stops startup with a clear error.

**Independent Test**: import the server module with a bad setting and expect the error.

- [ ] T007 [US4] In `tests/test_client_mode.py` add tests: `cilne` raises naming `CLIENT_MODE` and `cilne`; ` Cline ` is accepted as `cline`; `generic,claude` raises naming `CLIENT_MODE`; `cline` with no `CLINE_TOKEN` or a blank one raises naming `CLINE_TOKEN`; a trailing comma is ignored (spec US4/1 and US4/2, FR-006, FR-008)
- [ ] T008 [US4] In `src/ssh_mcp_server/server.py` make the module-level mode parsing raise at import so the gateway does not start on a bad setting, and log the mode in force at startup (FR-006, FR-007)

## Phase 5: User Story 2 - Connect Cline with a bearer token (Priority: P2)

**Goal**: `cline` mode accepts the Cline token on `/sse` and `/mcp`; `claude,cline` accepts either.

**Independent Test**: start with `CLIENT_MODE=cline` and `CLINE_TOKEN=abc`; `Bearer abc` is accepted, no token or `Bearer wrong` gets 401.

- [ ] T009 [US2] In `tests/test_client_mode.py` add tests: with `cline` and token `abc`, `Authorization: Bearer abc` is accepted on `/sse` and `/mcp`, no header and `Bearer wrong` get 401, and this holds with `AUTH_TOKEN` unset; the value of `AUTH_TOKEN` is not accepted in `cline` mode; with `cline` only, an OAuth-issued token is refused; with `claude,cline` both the Cline token and an issued token are accepted and anything else is refused (spec US2/1 and US2/2, FR-004, FR-008, FR-011, FR-013)
- [ ] T010 [US2] In `src/ssh_mcp_server/server.py` make sure the middleware enforces the bearer check on `/mcp` and `/sse` whenever `cline` is in the mode set, even when `AUTH_TOKEN` is unset, and that the Cline token is never logged

## Phase 6: User Story 3 - Open access for internal use (Priority: P3)

**Goal**: `generic` mode needs no sign-in and warns at startup.

**Independent Test**: start with `CLIENT_MODE=generic`; `/mcp` with no header is accepted and the log holds a warning.

- [ ] T011 [US3] In `tests/test_client_mode.py` add tests: with `generic`, `/mcp` with no header is accepted; the startup log holds a WARNING that no sign-in is required (`assertLogs`) and, in every mode, a line naming the mode in force; with `ALLOWED_IPS` set, a request from outside the range still gets 403; with no `ALLOWED_IPS` the gateway still starts (spec US3/1 and US3/2, FR-005, FR-007, FR-009, FR-012)
- [ ] T012 [US3] In `src/ssh_mcp_server/server.py` log the WARNING at every startup in `generic` mode and skip the bearer check; confirm `IPAllowlistMiddleware` still runs first

## Phase 7: Polish & Cross-Cutting

- [ ] T013 [P] Document `CLIENT_MODE` and `CLINE_TOKEN` in `env.example`: the values, the default, the combined form, and that `generic` is for internal use only (FR-010)
- [ ] T014 [P] Document the three modes, the combined mode, what each accepts and requires, and that `generic` is for internal use only in `README.md` (FR-010)
- [ ] T015 Run the quickstart scenarios in `specs/002-client-mode/quickstart.md` and the full test suite

## Dependencies & Execution Order

- Spec 004 (token lifecycle) must be built first: the `claude` mode check in T006 calls its issued-token check, and FR-008 (the fixed token is never a bearer) depends on it.
- Phase 2 blocks all user stories: T002, T003, T004 in order.
- User stories: US1 (T005, T006) first, then US4 (T007, T008), US2 (T009, T010), US3 (T011, T012).
- Tasks in `src/ssh_mcp_server/server.py` (T006, T008, T010, T012) touch the same file and run in order.
- T013 and T014 run in parallel, after the user stories.

## Parallel Example

After the user stories: T013 and T014 (documentation) can run together.

## Implementation Strategy

MVP is Phase 1 to 3 (US1): the setting exists and the default is unchanged. Then add US4, US2 and US3 one at a time, running the tests after each.
