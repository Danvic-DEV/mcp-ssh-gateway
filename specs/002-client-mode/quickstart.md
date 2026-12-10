# Quickstart: Client mode

Tests need no network.

1. **Default**: with `CLIENT_MODE` unset, the OAuth discovery path and sign-in work as before; existing tests pass unchanged.
2. **Cline**: with `CLIENT_MODE=cline` and `CLINE_TOKEN=abc`, `/sse` and `/mcp` with `Authorization: Bearer abc` are accepted; no token or `Bearer wrong` gets 401, even when `AUTH_TOKEN` is unset.
3. **Cline needs a token**: `CLIENT_MODE=cline` with no `CLINE_TOKEN` fails at startup naming `CLINE_TOKEN`.
4. **Generic**: `CLIENT_MODE=generic` accepts `/mcp` with no header and logs a WARNING; with `ALLOWED_IPS` set, an outside address still gets 403; with no `ALLOWED_IPS` it still starts.
5. **Typo**: `CLIENT_MODE=cilne` fails at startup naming the setting and value; `CLIENT_MODE=" Cline "` is accepted as `cline`.
6. **Combined**: `CLIENT_MODE=claude,cline` accepts the Cline token and an issued token and refuses anything else; `claude,generic` fails at startup.
7. **Fixed token**: the value of `AUTH_TOKEN` is refused as a bearer in every mode (needs the token lifecycle feature, spec 004).
