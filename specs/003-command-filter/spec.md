# Feature Specification: Command allowlist and blocklist

**Feature Branch**: `003-command-filter`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Add command allowlist and blocklist for SSH execution. The server currently allows arbitrary command execution via SSH. Before public internet exposure this must be restricted. Proposed: two environment variable lists. COMMAND_ALLOWLIST - comma separated list of permitted commands/prefixes, e.g. docker,systemctl,ls,cat,tail,journalctl; if set, ONLY these commands are permitted; if empty/unset, fall back to blocklist mode. COMMAND_BLOCKLIST - comma separated list of blocked commands, e.g. rm,mkfs,dd,passwd,chmod 777,curl,wget; always applied even in allowlist mode as a safety net. Behaviour: request comes in with command; check blocklist first - reject immediately if matched; if allowlist is set - reject if command prefix not in allowlist; log all rejections with timestamp, client IP, attempted command; return 403 with generic error (don't reveal why it was blocked). Priority: must-have before any public internet exposure. (Source: GitHub issue #2, Danvic-DEV/mcp-ssh-gateway.)"

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Block dangerous commands (Priority: P1)

An operator lists commands that must never run through the gateway (for example `rm`, `mkfs`, `dd`, `curl`). A caller who sends one of them is refused, and everything else keeps working.

**Why this priority**: It is the safety net the request calls must-have before public exposure, and it works on its own.

**Independent Test**: Set a blocklist, send a listed command and an unlisted command; the first is refused and not run, the second runs.

**Acceptance Scenarios**:

1. **Given** a blocklist containing `rm`, **When** a caller sends `rm -rf /tmp/x`, **Then** the command is refused and is not run on the server.
2. **Given** a blocklist containing `rm`, **When** a caller sends `ls /tmp`, **Then** it runs as normal.
3. **Given** a blocklist containing `chmod 777`, **When** a caller sends `chmod 777 file`, **Then** it is refused, and `chmod 644 file` is not refused by that entry.

---

### User Story 2 - Allow only approved commands (Priority: P1)

An operator lists the only commands the gateway may run (for example `docker`, `systemctl`, `ls`, `cat`, `tail`, `journalctl`). Anything not on the list is refused.

**Why this priority**: It is the strong form of protection: a stolen token can only do what the operator approved.

**Independent Test**: Set an allowlist, send a listed command and an unlisted command; only the listed one runs.

**Acceptance Scenarios**:

1. **Given** an allowlist containing `ls`, **When** a caller sends `ls /tmp`, **Then** it runs.
2. **Given** an allowlist containing `ls`, **When** a caller sends `uname -a`, **Then** it is refused.
3. **Given** both lists contain `rm`, **When** a caller sends `rm x`, **Then** it is refused, because the blocklist is checked first.

---

### User Story 3 - See what was refused without telling the caller why (Priority: P2)

The operator can find every refused command in the log with the time, the client's address and the command. The caller gets only a generic refusal that does not reveal the lists or which rule matched.

**Why this priority**: The operator needs the evidence; the caller must not learn how to get around the rules.

**Independent Test**: Send a refused command; the log holds one entry with time, client address and command, and the reply shows no rule or list.

**Acceptance Scenarios**:

1. **Given** a refused command, **When** it is refused, **Then** the log records the time, the client address and the command.
2. **Given** a refused command, **When** the caller reads the reply, **Then** it is a generic "403 Forbidden" refusal that does not say which list or entry matched.
3. **Given** a refused command, **When** the log is read, **Then** it contains no credentials.

---

### User Story 4 - Nothing changes when no list is set (Priority: P1)

An operator who sets neither list sees the gateway behave exactly as before.

**Why this priority**: Existing deployments must not break.

**Independent Test**: Start the gateway with neither list set; every command behaves as before.

**Acceptance Scenarios**:

1. **Given** neither list is set, **When** any command is sent, **Then** the behaviour is unchanged.

---

### Edge Cases

- An entry list with spaces around entries or a trailing comma: ignored, not an error.
- A list entry that is empty or otherwise unusable: the gateway does not start and says which setting and entry.
- A command written with a directory (`/bin/rm`) or with `sudo` in front: treated as the same command.
- A command line that runs several commands (joined with `;`, `&&`, `||`, `|`, `&`, or on separate lines).
- A command that hides another command inside it (for example by substitution).
- The caller confirms a command the gateway already flags as destructive: the lists are still applied first.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The operator MUST be able to set a blocklist of commands (`COMMAND_BLOCKLIST`) and an allowlist of commands (`COMMAND_ALLOWLIST`), each as a comma separated list.
- **FR-002**: When neither list is set or both are blank, the gateway MUST behave as it does today.
- **FR-003**: A command that matches the blocklist MUST be refused, whether or not the allowlist also lists it.
- **FR-004**: When the allowlist is set, a command that does not match it MUST be refused. When it is not set, any command not matched by the blocklist MUST be allowed.
- **FR-005**: A list entry MUST match a command when the command begins with that entry (so `chmod 777` matches `chmod 777 file` and does not match `chmod 644 file`). A leading `sudo` and a directory in front of the program name MUST NOT change the result.
- **FR-006**: A refused command MUST NOT be run on the server.
- **FR-007**: The reply to a refused command MUST be a generic "403 Forbidden" refusal that does not reveal the lists or which entry matched.
- **FR-008**: Every refused command MUST be logged with the time, the client's address, and the attempted command. The log MUST NOT contain credentials.
- **FR-009**: An unusable list entry MUST stop the gateway starting, with an error that names the setting and the entry. Spaces around entries and a trailing comma MUST NOT matter.
- **FR-010**: The lists MUST be applied to every request that runs a command, whether or not the caller confirms a destructive command and whether or not it runs with elevated rights.
- **FR-011**: The operator documentation MUST describe both settings, the order of checks, how entries match, and that this reduces risk but does not make a command shell safe.
- **FR-012**: The lists MUST apply to free-form command execution only. The gateway's fixed built-in tools (such as service status and log reading) MUST NOT be affected by them.
- **FR-013**: A command line that contains several commands MUST be checked part by part: it is allowed only if every part is allowed and none is blocked.

### Key Entities

- **Blocklist**: commands that must never run; always applied.
- **Allowlist**: the only commands that may run when it is set.
- **Refusal record**: time, client address and attempted command, kept in the log.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With the blocklist set, none of the listed commands runs on the server in any test.
- **SC-002**: With the allowlist set, no command outside it runs in any test.
- **SC-003**: Every refusal produces exactly one log entry with time, client address and command, and no refusal reply reveals a list or entry.
- **SC-004**: A deployment that sets neither list behaves exactly as before.
- **SC-005**: Each behaviour above can be shown by an automatic test that needs no network or SSH server.

## Assumptions

- The client address in the log is the one decided by the IP restriction feature (spec 001).
- Entries are matched on the text of the command, not on what a program does after it starts; an allowed program that can run other programs can still be used to run them.
- A command written in a different case or with extra spaces between words is matched as written; operators list what they mean.
- A command with a secret typed inline will show that secret in the refusal log.
