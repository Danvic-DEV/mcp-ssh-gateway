# Research: Client mode

No `NEEDS CLARIFICATION` items remain in the plan's technical context. Decisions below record what the existing code showed.

## Where the setting is read
- **Decision**: a new module `client_mode.py`, parsed once at import like `ip_allowlist.py`, raising `ValueError` naming the setting and value on a bad entry.
- **Rationale**: `server.py` already imports `_ALLOWED_IPS_NETWORKS` that way, and startup failure is how spec 001 handles bad settings.
- **Alternatives considered**: reading the environment inside the middleware on each request (slower, and a bad value would fail at request time, not startup).

## Which routes and transports a mode affects
- **Decision**: the routes stay as they are. `BearerAuthMiddleware` already protects `/mcp` and `/sse` only and leaves the OAuth and discovery paths public; only the check inside it changes.
- **Rationale**: the spec does not ask for different routes per mode, and both transports are already mounted.
- **Alternatives considered**: building a different app per mode (more code, harder to run the combined mode).

## Combined mode
- **Decision**: `CLIENT_MODE=claude,cline`; a request is accepted when its bearer matches either the gateway-issued token or `CLINE_TOKEN`.
- **Rationale**: matches the clarified rule (valid gateway-issued token or the Cline token, nothing else).
- **Alternatives considered**: a keyword such as `all`, rejected because it would also seem to include `generic`.

## Cline token comparison
- **Decision**: `secrets.compare_digest`, as the existing bearer check does.
- **Rationale**: avoids timing differences; same pattern as `_is_valid_bearer_header`.

## `generic` mode warning
- **Decision**: log a WARNING at every startup, using the `logging` module like `ip_allowlist.py`.
- **Rationale**: spec FR-012.

## Testing
- **Decision**: unit tests of the parse and decision functions, plus `ASGITransport` tests of the middleware, no network.
- **Rationale**: spec SC-004; the existing `tests/test_squad_t001_*` files use this approach.
