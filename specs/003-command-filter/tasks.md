---

description: "Task list for command allowlist and blocklist"
---

# Tasks: Command allowlist and blocklist

**Input**: Design documents from `/specs/003-command-filter/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/command-filter-settings.md

**Tests**: Requested by the spec (SC-005): every behaviour is shown by an automatic test that needs no network or SSH server.

**Organization**: Tasks are grouped by user story. Paths are from the repository root.

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [ ] T001 Create `tests/test_command_filter.py` with the import-path preamble used by the existing tests and an empty `TestCase` per user story (US1 to US4)

## Phase 2: Foundational (blocks all user stories)

- [ ] T002 Create `src/ssh_mcp_server/command_filter.py` with list parsing for `COMMAND_BLOCKLIST` and `COMMAND_ALLOWLIST`: split on commas, trim spaces, ignore empty entries, unset or blank gives an empty list, an entry containing a shell control character (`;`, `&`, `|`, backtick, `$`, newline) raises `ValueError` naming the setting and the entry; entries may contain spaces (data-model.md "List setting")
- [ ] T003 In `src/ssh_mcp_server/command_filter.py` add a splitter that turns a command line into parts: split on `;`, `&&`, `||`, `|`, `&` and newlines while respecting quotes, and also extract the contents of `$(...)` and backticks (outside single quotes) as extra parts (data-model.md "Command part")
- [ ] T004 In `src/ssh_mcp_server/command_filter.py` add normalisation (remove a leading `sudo` and its flags, remove a directory from the program name), an entry match (the part starts with the entry at a word boundary) and a decision function `check_command(command_line, blocklist, allowlist)` returning allow or refuse: refuse if any part matches the blocklist; else if the allowlist is non-empty refuse unless every part matches it; else allow
- [ ] T005 In `src/ssh_mcp_server/server.py` store the resolved client address (from `resolve_client_address` in `ip_allowlist.py`) in a request-scoped `contextvars` variable set by `IPAllowlistMiddleware`, so tools can read it

**Checkpoint**: `check_command` can be tested with plain strings.

## Phase 3: User Story 1 - Block dangerous commands (Priority: P1)

**Goal**: commands matching the blocklist are refused and never run.

**Independent Test**: set a blocklist, send a listed and an unlisted command.

- [ ] T006 [US1] In `tests/test_command_filter.py` add tests: `rm` blocks `rm -rf /tmp/x`, `/bin/rm x` and `sudo rm x`; `ls /tmp` is allowed; `chmod 777` blocks `chmod 777 f` and not `chmod 644 f`; `rm` blocks `ls; rm x`, `ls && rm x`, `ls | rm x` and `echo $(rm x)` (spec US1/1 to US1/3, FR-003, FR-005, FR-013)
- [ ] T007 [US1] In `src/ssh_mcp_server/server.py` call `check_command` at the top of `execute_command` (before the destructive-pattern confirmation, with or without `use_sudo` and `confirm`) and return the refusal without connecting over SSH (FR-006, FR-010)

## Phase 4: User Story 2 - Allow only approved commands (Priority: P1)

**Goal**: with an allowlist set, only listed commands run.

**Independent Test**: set an allowlist, send a listed and an unlisted command.

- [ ] T008 [US2] In `tests/test_command_filter.py` add tests: allowlist `ls` allows `ls /tmp` and refuses `uname -a`; `ls; uname` is refused because one part is not allowed; `rm` in both lists refuses `rm x` (blocklist first) (spec US2/1 to US2/3, FR-004)

## Phase 5: User Story 3 - See what was refused without telling the caller why (Priority: P2)

**Goal**: each refusal is logged with the client address and command; the reply is generic.

**Independent Test**: refuse a command; read the log and the reply.

- [ ] T009 [US3] In `tests/test_command_filter.py` add tests: a refused command leaves one WARNING log line with the client address and the command (use `assertLogs`); the reply is the generic "403 Forbidden" text and mentions no list or entry; no log line holds a credential (spec US3/1 to US3/3, FR-007, FR-008)
- [ ] T010 [US3] In `src/ssh_mcp_server/server.py` return the generic "403 Forbidden" result from `execute_command` on refusal and log one WARNING line with the client address (from the context variable of T005) and the command, never the Authorization header or sudo password

## Phase 6: User Story 4 - Nothing changes when no list is set (Priority: P1)

**Goal**: existing deployments behave exactly as before.

**Independent Test**: run with neither list set.

- [ ] T011 [US4] In `tests/test_command_filter.py` add tests: with neither list set every command is allowed; with a list set the fixed tools (for example `get_service_status`) are unaffected; a bad entry (`rm,r;m`) raises naming the setting and entry; `rm,` (trailing comma) is accepted (spec US4/1, FR-002, FR-009, FR-012)
- [ ] T012 [US4] In `src/ssh_mcp_server/server.py` read both settings at import through `command_filter.py` so a bad entry stops startup, and run the whole existing test suite to confirm nothing else changed

## Phase 7: Polish & Cross-Cutting

- [ ] T013 [P] Document `COMMAND_BLOCKLIST` and `COMMAND_ALLOWLIST` in `env.example` (FR-011)
- [ ] T014 [P] Document both settings, the order of checks, how entries match, that a logged command may contain a secret typed inline, and that this reduces risk but does not make a command shell safe, in `README.md` (FR-011)
- [ ] T015 Run the quickstart scenarios in `specs/003-command-filter/quickstart.md` and the full test suite

## Dependencies & Execution Order

- Phase 2 blocks all user stories; T002, T003, T004 in order; T005 is independent of them.
- US1 (T006, T007) first, then US2 (T008), US3 (T009, T010), US4 (T011, T012).
- Tasks in `src/ssh_mcp_server/server.py` (T005, T007, T010, T012) run in order.
- T013 and T014 are parallel, after the user stories.
- Logging the client address uses the IP restriction work (spec 001), which is already in the repository.

## Implementation Strategy

MVP is Phase 1 to 3 (US1) plus T008: the filter exists and refuses blocked and unlisted commands. Then logging and the unchanged-behaviour checks.
