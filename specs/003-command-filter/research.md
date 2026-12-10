# Research: Command allowlist and blocklist

No `NEEDS CLARIFICATION` items remain in the technical context.

## Where the check goes
- **Decision**: at the top of `execute_command` in `server.py`, before the existing destructive-command confirmation.
- **Rationale**: the spec says lists apply first (edge case) and only to free-form execution; the fixed tools are registered separately and are not touched.
- **Alternatives considered**: inside `SSHClient.execute_command` (also used by the fixed tools, which the spec excludes).

## Refusal reply
- **Decision**: a generic tool result "403 Forbidden"; see the open point in `plan.md` about HTTP status.
- **Alternatives considered**: middleware that reads the MCP request body to return a real HTTP 403 (fragile; breaks streaming transports).

## Client address in the log
- **Decision**: reuse `resolve_client_address` from `ip_allowlist.py` and carry the result in a `contextvars` variable set by the existing middleware.
- **Rationale**: spec assumption says the address is the one decided by the IP restriction feature.

## Splitting a command line
- **Decision**: a small tokenizer in `command_filter.py` that tracks quotes and splits on the separators above; contents of `$(...)`/backticks outside single quotes are extracted and checked as extra parts.
- **Alternatives considered**: `shlex` alone (does not split operators); refusing any substitution outright (the spec chose part-by-part checking).
- **Known limit**: text matching cannot make a shell safe; documented as the spec requires.

## Logging
- **Decision**: `logging` WARNING, one line per refusal with client address and command; the format already carries the time. No credentials are in scope because the sudo password is a separate argument and is not logged.
