# Research: Command allowlist and blocklist

No `NEEDS CLARIFICATION` items remain in the technical context. Two risks are recorded as R3 and R5.

## R1 Where the check goes
- **Decision**: at the top of `execute_command` in `server.py`, before the destructive-pattern confirmation.
- **Rationale**: spec FR-010 and the edge case say the lists apply first, whether or not `confirm` or `use_sudo` is set; FR-012 limits the lists to this tool, and the fixed tools are registered separately.
- **Alternatives considered**: inside `SSHClient.execute_command` (also used by the fixed tools, which the spec excludes).

## R2 Refusal reply
- **Decision**: a generic "403 Forbidden" tool result.
- **Rationale**: an MCP tool's reply is the body of a normal response; a real HTTP 403 would need middleware that reads each MCP message.
- **Alternatives considered**: parsing the MCP request body in middleware (fragile, breaks streaming).

## R3 Getting the client address to the tool
- **Decision**: reuse `resolve_client_address` from `ip_allowlist.py` and carry its result to the tool. First choice is a `contextvars` variable set by the IP middleware.
- **Risk (unverified)**: FastMCP may run tools in a task that does not inherit the middleware's context, leaving the variable empty. The first implementation task must prove the address arrives; if not, use the request object FastMCP can pass to a tool, or store the address in the ASGI scope. If no address can be found the log line says so rather than failing.
- **Rationale**: spec assumption says the address is the one decided by spec 001.

## R4 Splitting a command line and matching parts
- **Decision**: a small tokenizer that tracks quotes and splits on the separators in the spec, extracting `$(...)` and backtick contents (outside single quotes) as extra parts, applying itself again to the extracted text so nested substitution is also checked. Each part has a leading `sudo` removed when it has no options, and a directory removed from the program name, then is compared to each entry at a word boundary (the entry is followed by a space or the end of the part), so `ls` does not match `lsblk`. Matching is case-sensitive and on the text as written (spec Assumptions). A bare `sudo` with no program is a part with no program and is refused while a list is set.
- **`sudo` with options**: if a part starts with `sudo` followed by any word beginning with `-`, the command is refused while either list is set, without trying to find the real program (clarification 1).
- **Alternatives considered**: `shlex` alone (does not split operators); refusing all substitution (the spec chose part-by-part checking); parsing `sudo` options to find the program (rejected in clarification 1).
- **Known limit**: text matching cannot make a shell safe; the documentation says so (FR-011).

## R5 Logging
- **Decision**: `logging` WARNING, one line per refusal with the client address and the command. A search of `src/`, the entrypoint and the Dockerfile found no logging configuration, so the format may carry no time. The implementation checks the real output and, if there is no time, sets a format that includes one.
- **Rationale**: spec FR-008 requires the time. The sudo password is a separate argument and is never logged; the command is logged as sent, so text typed inside a command is not redacted (spec FR-008 and Assumptions).
- **Risk (unverified)**: whether the existing run configuration already adds a time was not run; a test reads the formatted line.

## R6 Testing without SSH
- **Decision**: tests replace the SSH client class with a stub and assert it is never constructed on refusal, including with `use_sudo=True` and `confirm=True`.
- **Rationale**: spec SC-001, SC-002, SC-005 and FR-010.
