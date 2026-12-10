# Data Model: Command allowlist and blocklist

## List setting
- **Source**: `COMMAND_BLOCKLIST`, `COMMAND_ALLOWLIST` environment variables.
- **Value**: ordered list of entries (text). Entries may contain spaces (for example `chmod 777`).
- **Rules**: split on commas; surrounding spaces trimmed; empty entries from a trailing comma ignored; an entry with a shell control character is an error naming the setting and entry; unset or blank means an empty list.

## Command part
- **Derived from**: a command line, split at `;`, `&&`, `||`, `|`, `&`, newline, plus the contents of `$(...)` and backticks.
- **Normalised for matching**: leading `sudo` and its flags removed, directory removed from the program name.

## Decision
- **Inputs**: the parts, the blocklist, the allowlist.
- **Output**: allow, or refuse.
- **Rules**: refuse if any part matches the blocklist; else if the allowlist is non-empty, refuse unless every part matches it; else allow.

## Refusal record (log line)
- Time (from the log format), client address, attempted command. No credentials.
