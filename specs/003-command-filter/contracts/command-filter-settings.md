# Contract: command filter settings

| Setting | Value | Default | Effect |
|---------|-------|---------|--------|
| `COMMAND_BLOCKLIST` | comma separated entries, for example `rm,mkfs,dd,chmod 777` | empty | commands matching an entry are refused |
| `COMMAND_ALLOWLIST` | comma separated entries, for example `ls,cat,tail,systemctl` | empty | when set, only matching commands are allowed |

## Order of checks
1. Blocklist: any part matches, refuse.
2. Allowlist (if set): every part must match, else refuse.
3. Otherwise allow.

## Startup
An entry containing a shell control character stops startup with an error naming the setting and the entry. Spaces around entries and a trailing comma are ignored.

## Refusal
`execute_command` returns a generic "403 Forbidden" result and does not connect over SSH. The log gets one WARNING line with the client address and the command.

## Not affected
The gateway's fixed built-in tools.
