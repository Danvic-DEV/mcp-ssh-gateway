# Data Model: Command allowlist and blocklist

## List setting
- **Source**: `COMMAND_BLOCKLIST`, `COMMAND_ALLOWLIST` environment variables.
- **Value**: ordered list of entries (text); entries may contain spaces (for example `chmod 777`).
- **Rules**: split on commas; surrounding spaces trimmed; a trailing comma is ignored; an entry that is empty after trimming in any other position, or contains `;`, `&`, `|`, a backtick, `$` or a newline, is an error naming the setting and entry; unset or blank gives an empty list.

## Command part
- **Derived from**: a command line, split at `;`, `&&`, `||`, `|`, `&` and newline, plus the contents of `$(...)` and backticks, each treated as an extra part.
- **Normalised for matching**: a plain leading `sudo` removed; a directory removed from the program name. An entry matches when the normalised part begins with it and the next character is a space or the part ends.
- **Special case**: a part whose `sudo` has any option is not matched at all; it makes the command refused while either list is set.

## Decision
- **Inputs**: the parts, the blocklist, the allowlist.
- **Output**: allow or refuse.
- **Rules**: if neither list is set, allow (unchanged). Otherwise refuse on any `sudo` with options; refuse if any part matches the blocklist; then, if the allowlist is non-empty, refuse unless every part matches it; otherwise allow.

## Refusal record (log line)
- Time, client address, attempted command. No gateway-handled credentials (the sudo password argument is never read by the filter); the command is logged as sent.
