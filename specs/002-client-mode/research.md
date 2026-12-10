# Research: Client mode

No `NEEDS CLARIFICATION` items remain in the technical context. Decisions below record what the existing code showed.

## R1 Where the setting is read
- **Decision**: a new module `client_mode.py`, parsed once at import like `ip_allowlist.py`, raising `ValueError` naming the setting and value on a bad entry.
- **Rationale**: `server.py` already imports `_ALLOWED_IPS_NETWORKS` that way, and startup failure is how spec 001 handles bad settings.
- **Alternatives considered**: reading the environment inside the middleware on each request (a bad value would fail at request time, not startup).

## R2 Routes and transports
- **Decision**: routes stay as they are. `BearerAuthMiddleware` already protects `/mcp` and `/sse` and leaves the OAuth and discovery paths public; only the check inside it changes.
- **Rationale**: the spec does not ask for different routes per mode; both transports are already mounted.
- **Alternatives considered**: building a different app per mode (more code, harder to run the combined mode).

## R3 Combined mode
- **Decision**: `CLIENT_MODE=claude,cline`; a request is accepted when its bearer matches either the gateway-issued token or `CLINE_TOKEN`.
- **Rationale**: matches the clarified rule (a valid gateway-issued token or the Cline token, nothing else).
- **Alternatives considered**: a keyword such as `all`, rejected because it would seem to include `generic`.

## R4 Turning bearer checking on
- **Decision**: the middleware enforces the bearer check when `AUTH_TOKEN` is set (as today) or when `cline` is in the mode set.
- **Rationale**: spec clarification: selecting `cline` turns checking on whether or not `AUTH_TOKEN` is set.

## R5 Cline token comparison
- **Decision**: `secrets.compare_digest`, as the existing bearer check does; the token is never logged.

## R6 `generic` warning
- **Decision**: a WARNING through the `logging` module at every startup.
- **Risk**: the gateway configures no logging format, so the warning line may carry no timestamp; the warning is still emitted (spec FR-007 does not ask for a time).

## R7 Testing
- **Decision**: unit tests of the parse and decision functions, plus `ASGITransport` tests of the middleware; no network.
- **Rationale**: spec SC-004; the existing tests use this approach.
