# Quickstart: Command allowlist and blocklist

Tests need no network or SSH server.

1. **Blocklist**: `COMMAND_BLOCKLIST=rm,dd`: `rm -rf /tmp/x` refused, `ls /tmp` allowed.
2. **Prefix entry**: `COMMAND_BLOCKLIST=chmod 777`: `chmod 777 f` refused, `chmod 644 f` allowed.
3. **Allowlist**: `COMMAND_ALLOWLIST=ls`: `ls /tmp` allowed, `uname -a` refused.
4. **Blocklist first**: `rm` in both lists: `rm x` refused.
5. **Disguises**: with `COMMAND_BLOCKLIST=rm`, `/bin/rm x`, `sudo rm x`, `ls; rm x`, `ls && rm x`, `ls | rm x` and `echo $(rm x)` are refused.
6. **Log**: a refusal leaves one WARNING with client address and command, no credentials.
7. **Startup**: `COMMAND_BLOCKLIST=rm,r;m` stops startup naming the setting and entry; `rm,` (trailing comma) is accepted.
8. **Unchanged**: with neither list set, every command behaves as before; fixed tools are unaffected even when a list is set.
