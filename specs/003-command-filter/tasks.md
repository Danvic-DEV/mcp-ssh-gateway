---

description: "Task list for command allowlist and blocklist"
---

# Tasks: Command allowlist and blocklist

**Input**: Design documents from `/specs/003-command-filter/`

**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/command-filter-settings.md, quickstart.md

**Tests**: Requested by the spec (SC-005): every behaviour is shown by an automatic test that needs no network or SSH server.

**Organization**: Tasks are grouped by user story. Paths are from the repository root.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, no dependencies)
- **[Story]**: the user story the task belongs to

## Phase 1: Setup

- [ ] T001 Create `tests/test_command_filter.py` with the import-path preamble used by the existing tests (repo root and `src` on `sys.path`), a stub SSH client class that records whether it was constructed, and an empty `TestCase` per user story (US1 to US4)

## Phase 2: Foundational (blocks all user stories)

- [ ] T002 Spike (research R3): in `src/ssh_mcp_server/ip_allowlist.py` and `src/ssh_mcp_server/server.py`, make the client address decided by `resolve_client_address` available to `execute_command` (first choice a `contextvars` variable set by the IP middleware); prove with a test in `tests/test_command_filter.py` that the address reaches the tool through FastMCP; if it does not, use the request object FastMCP passes to a tool or the ASGI scope; if no address is found the log says so instead of failing
- [ ] T003 Create `src/ssh_mcp_server/command_filter.py` with list parsing for `COMMAND_BLOCKLIST` and `COMMAND_ALLOWLIST`: split on commas, trim spaces, ignore a trailing comma, unset or blank gives an empty list; an entry that is empty after trimming elsewhere or contains `;`, `&`, `|`, a backtick, `$` or a newline raises `ValueError` naming the setting and the entry (data-model.md "List setting", FR-001, FR-009)
- [ ] T004 In `src/ssh_mcp_server/command_filter.py` add the command-line splitter: quote-aware split on `;`, `&&`, `||`, `|`, `&` and newline, with the contents of `$(...)` and backticks (outside single quotes) added as extra parts, applied again to the extracted text so nested substitution is checked (research R4, FR-013)
- [ ] T005 In `src/ssh_mcp_server/command_filter.py` add part normalisation (remove a plain leading `sudo`, remove a directory from the program name) and case-sensitive entry matching at a word boundary, meaning the entry is followed by a space or the end of the part (`chmod 777` matches `chmod 777 file`, not `chmod 644 file`; `ls` matches `ls -la`, not `lsblk`) (data-model.md "Command part", FR-005)
- [ ] T006 In `src/ssh_mcp_server/command_filter.py` add `decide(command, blocklist, allowlist)` returning allow or refuse: allow when neither list is set; refuse any command with a `sudo` that has an option, or a bare `sudo` with no program, while either list is set; refuse if any part matches the blocklist; then, if the allowlist is set, refuse unless every part matches it (data-model.md "Decision", contracts/command-filter-settings.md, FR-003, FR-004, FR-005, FR-013)

**Checkpoint**: the filter can be called from tests without starting the server.

## Phase 3: User Story 1 - Block dangerous commands (Priority: P1)

**Goal**: commands on the blocklist are refused and everything else runs.

**Independent Test**: set a blocklist, send a listed and an unlisted command; the first is refused and never reaches SSH.

- [ ] T007 [US1] In `tests/test_command_filter.py` add tests: `rm` blocks `rm -rf /tmp/x` and not `ls /tmp`; `chmod 777` blocks `chmod 777 file` and not `chmod 644 file`; disguises `/bin/rm x`, `sudo rm x`, `ls; rm x`, `ls && rm x`, `ls || rm x`, `ls | rm x`, `ls & rm x`, a newline-joined line, `echo $(rm x)`, ``echo `rm x` `` and nested `echo $(echo $(rm x))` are all refused; `rmdir x` is not blocked by entry `rm`; `RM x` is not matched by `rm`; `echo "; rm"` is handled as text in quotes (spec US1/1 to US1/3, FR-003, FR-005, FR-013)
- [ ] T008 [US1] In `src/ssh_mcp_server/server.py` read both settings at import through `command_filter.py` so a bad entry stops startup, and call `decide` at the top of `execute_command` before the destructive-pattern confirmation; on refusal return the generic "403 Forbidden" result and do not create the SSH client (research R1, R2, FR-006, FR-007, FR-010)

## Phase 4: User Story 2 - Allow only approved commands (Priority: P1)

**Goal**: with the allowlist set, only approved commands run.

**Independent Test**: set an allowlist, send a listed and an unlisted command; only the listed one reaches SSH.

- [ ] T009 [US2] In `tests/test_command_filter.py` add tests: allowlist `ls` allows `ls /tmp` and refuses `uname -a` and `lsblk`; a bare `sudo` is refused while a list is set; a command line with one unlisted part (`ls; uname`) is refused; `rm` in both lists refuses `rm x`; `sudo -u bob ls` is refused while either list is set and allowed when neither is set (spec US2/1 to US2/3, FR-004, FR-005, FR-013)
- [ ] T010 [US2] In `tests/test_command_filter.py` add server-level tests using the stub SSH client and `ASGITransport`: a refused command never constructs the client, including with `use_sudo=True` and with `confirm=True` on a destructive command; an allowed command reaches the stub (FR-006, FR-010, SC-001, SC-002)

## Phase 5: User Story 3 - See what was refused without telling the caller why (Priority: P2)

**Goal**: the operator gets a log line with time, address and command; the caller gets a generic refusal.

**Independent Test**: send a refused command; one log line holds time, address and command; the reply names no list or entry.

- [ ] T011 [US3] In `src/ssh_mcp_server/server.py` log one WARNING per refusal with the client address (from T002) and the command, never the sudo password, and check the real formatted output carries a time; if it does not, set a log format that includes one (research R5, FR-008)
- [ ] T012 [US3] In `tests/test_command_filter.py` add tests: a refusal leaves exactly one log record whose formatted line has a time, the client address and the command; the reply is the generic "403 Forbidden" and contains neither list nor entry; the sudo password never appears in the log, while the command text is logged as sent (spec US3/1 to US3/3, FR-008, SC-003)

## Phase 6: User Story 4 - Nothing changes when no list is set (Priority: P1)

**Goal**: with neither list set, behaviour is as before, and fixed tools are never filtered.

**Independent Test**: start with neither list set; commands behave as before; set a list and call a fixed tool.

- [ ] T013 [US4] In `tests/test_command_filter.py` add tests: with neither list set every command reaches the stub as before; unset and blank values give empty lists; spaces around entries and a trailing comma are accepted; `rm,,ls` and `r;m` raise `ValueError` naming the setting and entry; with a list set, a fixed built-in tool still runs (spec US4/1, FR-002, FR-009, FR-012, SC-004)

## Phase 7: Polish & Cross-Cutting

- [ ] T014 [P] Document `COMMAND_BLOCKLIST` and `COMMAND_ALLOWLIST` in `env.example`: format, examples, default empty (FR-011)
- [ ] T015 [P] Document both settings in `README.md`: the order of checks, how entries match, the `sudo` option rule, the extra-part rule, the generic refusal and log line, and that this reduces risk but does not make a command shell safe (FR-011)
- [ ] T016 Run the quickstart scenarios in `specs/003-command-filter/quickstart.md` and the full test suite

## Dependencies & Execution Order

- Phase 1 then Phase 2; T003 to T006 run in order in `command_filter.py`; T002 is independent of them but blocks T011 and T012.
- US1 (T007, T008) first, then US2 (T009, T010), US3 (T011, T012), US4 (T013); US2 to US4 need T008.
- Tasks in `src/ssh_mcp_server/server.py` (T002, T008, T011) run in order.
- T014 and T015 run in parallel, after the user stories.
- No dependency on specs 002 or 004.

## Parallel Example

After the user stories: T014 and T015 (documentation) can run together.

## Implementation Strategy

MVP is Phases 1 to 3 (US1): the blocklist works end to end. Then add US2, US3 and US4 one at a time, running the tests after each.
