# Quickstart: Command allowlist and blocklist

Tests need no network or SSH server (the SSH client is stubbed).

1. **Blocklist**: `COMMAND_BLOCKLIST=rm,dd`: `rm -rf /tmp/x` refused, `ls /tmp` allowed.
2. **Prefix entry**: `COMMAND_BLOCKLIST=chmod 777`: `chmod 777 f` refused, `chmod 644 f` allowed.
3. **Allowlist**: `COMMAND_ALLOWLIST=ls`: `ls /tmp` allowed, `uname -a` refused.
3a. **Word boundary**: with `COMMAND_ALLOWLIST=ls`, `lsblk` is refused; with `COMMAND_BLOCKLIST=rm`, `rmdir x` is allowed.
4. **Blocklist first**: `rm` in both lists: `rm x` refused.
5. **Disguises**: with `COMMAND_BLOCKLIST=rm`, `/bin/rm x`, `sudo rm x`, `ls; rm x`, `ls && rm x`, `ls | rm x` and `echo $(rm x)` and `echo $(echo $(rm x))` are refused; `RM x` is not matched by `rm`.
6. **Sudo with options**: with either list set, `sudo -u bob ls` is refused; with neither list set it runs as before; a bare `sudo` is refused while a list is set.
7. **Confirm and sudo**: a blocked command stays refused with `confirm=True` and with `use_sudo=True`.
8. **Log**: a refusal leaves one WARNING with a time, the client address and the command, no credentials; the reply is the generic "403 Forbidden".
9. **Startup**: `COMMAND_BLOCKLIST=rm,r;m` and `COMMAND_BLOCKLIST=rm,,ls` stop startup naming the setting and entry; `rm,` (trailing comma) is accepted.
10. **Unchanged**: with neither list set, every command behaves as before; fixed tools are unaffected even when a list is set.
