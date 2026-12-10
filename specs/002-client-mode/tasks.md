---

description: "Task list for client mode"
---

# Tasks: Client mode

**Input**: Design documents from `/specs/002-client-mode/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/client-mode-settings.md

**Tests**: Requested by the spec (SC-004): every behaviour is shown by an automatic test that needs no network.

**Organization**: Tasks are grouped by user story. Paths are from the repository root.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [ ] T001 Create `tests/test_client_mode.py` with the import-path preamble used by the existing tests (repo root and `src` on `sys.path`) and an empty `TestCase` per user story (US1 to US4)

## Phase 2: Foundational (blocks all user stories)

- [ ] T002 Create `src/ssh_mcp_server/client_mode.py` with a function that parses `CLIENT_MODE` into a set of modes: unset or blank gives `{claude}`; entries split on commas, spaces and letter case ignored, empty entries ignored; an unknown entry raises `ValueError` naming `CLIENT_MODE` and the entry; `generic` together with another entry raises `ValueError` naming `CLIENT_MODE` (data-model.md "Client mode setting")
- [ ] T003 In `src/ssh_mcp_server/client_mode.py` add parsing of `CLINE_TOKEN` (required and non-blank when `cline` is in the mode set, else ignored; error names `CLINE_TOKEN`) and a decision function `bearer_acceptable(modes, bearer, issued_check, cline_token)` that returns true for `generic`, else true if (`claude` in modes and the issued-token check passes) or (`cline` in modes and the bearer equals the Cline token by `secrets.compare_digest`) (data-model.md "Decision: is a bearer acceptable")

**Checkpoint**: the two functions exist and can be called from tests without starting the server.

## Phase 3: User Story 1 - Keep working as today for Claude Desktop (Priority: P1)

**Goal**: with `CLIENT_MODE` unset or `claude`, behaviour is exactly as today.

**Independent Test**: run the existing tests plus the new US1 tests with the setting unset and set to `claude`.

- [ ] T004 [US1] In `tests/test_client_mode.py` add tests: unset, blank and `claude` all give `{claude}`; with the app from `ssh_mcp_server.server` and an `ASGITransport` client, a request to `/mcp` with no valid bearer gets 401 with `WWW-Authenticate: Bearer`, and the discovery path `/.well-known/oauth-authorization-server` answers as before (spec scenarios US1/1 and US1/2)
- [ ] T005 [US1] In `src/ssh_mcp_server/server.py` read `CLIENT_MODE` and `CLINE_TOKEN` at import through `client_mode.py`, and change `BearerAuthMiddleware` to call `bearer_acceptable` with the existing `_is_valid_bearer_header` as the issued-token check, keeping the current "only enforce when `AUTH_TOKEN` is set" behaviour for `claude`

**Checkpoint**: US1 tests and the whole existing test suite pass.

## Phase 4: User Story 4 - Mistakes are caught at startup (Priority: P2)

**Goal**: a bad `CLIENT_MODE` or a missing Cline token stops startup with a clear error.

**Independent Test**: import the server module with a bad setting and expect the error.

- [ ] T006 [US4] In `tests/test_client_mode.py` add tests: `cilne` raises naming `CLIENT_MODE` and `cilne`; ` Cline ` is accepted as `cline`; `generic,claude` raises naming `CLIENT_MODE`; `cline` with no `CLINE_TOKEN` raises naming `CLINE_TOKEN`; a trailing comma is ignored (spec scenarios US4/1 and US4/2, FR-006, FR-008)
- [ ] T007 [US4] In `src/ssh_mcp_server/server.py` make the module-level mode parsing raise at import, so the gateway does not start on a bad setting, and log the mode in force at startup (FR-006, FR-007)

## Phase 5: User Story 2 - Connect Cline with a bearer token (Priority: P2)

**Goal**: `cline` mode accepts the Cline token on `/sse` and `/mcp`; `claude,cline` accepts either.

**Independent Test**: start with `CLIENT_MODE=cline` and `CLINE_TOKEN=abc`; `Bearer abc` is accepted, no token or `Bearer wrong` gets 401.

- [ ] T008 [US2] In `tests/test_client_mode.py` add tests: with `cline` and token `abc`, `Authorization: Bearer abc` is accepted on `/sse` and `/mcp`, no header and `Bearer wrong` get 401; with `claude,cline` both the Cline token and an issued token are accepted and anything else is refused; the fixed `AUTH_TOKEN` value is not accepted in `cline` mode (spec US2/1 and US2/2, FR-004, FR-011, FR-013)
- [ ] T009 [US2] In `src/ssh_mcp_server/server.py` make the middleware enforce bearer checking on `/mcp` and `/sse` whenever `cline` is in the mode set, even if `AUTH_TOKEN` is unset, and make sure the Cline token is never logged

## Phase 6: User Story 3 - Open access for internal use (Priority: P3)

**Goal**: `generic` mode needs no sign-in and warns at startup.

**Independent Test**: start with `CLIENT_MODE=generic`; `/mcp` with no header is accepted and the log holds a warning.

- [ ] T010 [US3] In `tests/test_client_mode.py` add tests: with `generic`, `/mcp` with no header is accepted; the startup log holds a WARNING that no sign-in is required (use `assertLogs`); with `ALLOWED_IPS` set, a request from outside the range still gets 403 (spec US3/1, US3/2, FR-009, FR-012)
- [ ] T011 [US3] In `src/ssh_mcp_server/server.py` log the WARNING at every startup in `generic` mode and skip the bearer check; confirm `IPAllowlistMiddleware` still runs first

## Phase 7: Polish & Cross-Cutting

- [ ] T012 [P] Document `CLIENT_MODE` and `CLINE_TOKEN` in `env.example`: the values, the default, the combined form, that `generic` is for internal use only (FR-010)
- [ ] T013 [P] Document the three modes, the combined mode, what each accepts and requires, and that `generic` is for internal use only in `README.md` (FR-010)
- [ ] T014 Run the quickstart scenarios in `specs/002-client-mode/quickstart.md` and the full test suite

## Dependencies & Execution Order

- Phase 2 blocks all user stories. T002 before T003.
- US1 (T004, T005) first: it must keep today's behaviour. US4 (T006, T007) next, then US2 (T008, T009), then US3 (T010, T011).
- Tasks in `src/ssh_mcp_server/server.py` (T005, T007, T009, T011) touch the same file and run in order.
- T012 and T013 are parallel, after the user stories.
- **Cross-spec**: FR-008 says the fixed `AUTH_TOKEN` is never accepted as a bearer in any mode; that holds only after spec 004 (token lifecycle) is built. Build spec 004 first, or treat that sentence as satisfied by it.

## Implementation Strategy

MVP is Phase 1 to 3 (US1): the setting exists and the default is unchanged. Then add US4, US2 and US3 one at a time, running the tests after each.
