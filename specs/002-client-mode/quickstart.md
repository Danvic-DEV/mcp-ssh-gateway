# Quickstart: Client mode

Validation scenarios. Tests need no network; run them with the project's test command.

## Prerequisites
- The gateway source and its test dependencies installed.

## Scenarios
1. **Default**: with `CLIENT_MODE` unset, the OAuth discovery path and sign-in work as before. Expect existing tests to pass unchanged.
2. **Cline**: with `CLIENT_MODE=cline` and `CLINE_TOKEN=abc`, `/sse` and `/mcp` with `Authorization: Bearer abc` are accepted; no token or `Bearer wrong` gets 401.
3. **Cline needs a token**: `CLIENT_MODE=cline` with no `CLINE_TOKEN` fails at startup naming `CLINE_TOKEN`.
4. **Generic**: `CLIENT_MODE=generic` accepts `/mcp` with no header and logs a WARNING; with `ALLOWED_IPS` set, an outside address still gets 403.
5. **Typo**: `CLIENT_MODE=cilne` fails at startup naming the setting and value; `CLIENT_MODE=" Cline "` is accepted as `cline`.
6. **Combined**: `CLIENT_MODE=claude,cline` accepts the Cline token and the issued token, and refuses anything else; `claude,generic` fails at startup.
7. **No fixed token**: see the dependency note in `plan.md` about `AUTH_TOKEN` and spec 004.
