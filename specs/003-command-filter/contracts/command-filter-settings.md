# Contract: command filter settings

| Setting | Value | Default | Effect |
|---------|-------|---------|--------|
| `COMMAND_BLOCKLIST` | comma separated entries, for example `rm,mkfs,dd,chmod 777` | empty | commands matching an entry are refused |
| `COMMAND_ALLOWLIST` | comma separated entries, for example `ls,cat,tail,systemctl` | empty | when set, only matching commands are allowed |

## Order of checks
1. A `sudo` with any option: refuse (only while a list is set).
2. Blocklist: any part matches, refuse.
3. Allowlist (if set): every part must match, else refuse.
4. Otherwise allow.

## Startup
An entry that is empty after trimming (a trailing comma is ignored) or contains `;`, `&`, `|`, a backtick, `$` or a newline stops startup with an error naming the setting and the entry. Spaces around entries do not matter.

## Matching
An entry matches a command (after removing a plain leading `sudo` and any directory) when the command begins with it and the next character is a space or the command ends.

## Refusal
`execute_command` returns a generic result with the text "403 Forbidden" (not an HTTP status) and does not connect over SSH. The log gets one WARNING line with the time, the client address and the command.

## Not affected
The gateway's fixed built-in tools.
