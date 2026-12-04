# Feature Specification: IP allowlist for the gateway

**Source**: GitHub issue #4, "Add IP allowlist to bearer auth middleware". Provided by Richard and Claude Sonnet; the squad does not change this file.

## Problem
The gateway accepts requests from any IP address that presents a valid bearer token. That is not enough for a publicly exposed SSH proxy: a leaked token would work from anywhere.

## Requirements

- **FR-001**: An environment variable `ALLOWED_IPS` holds a comma separated list of IP addresses and CIDR ranges, IPv4 or IPv6. A single address means just that address. Spaces around entries, and a trailing comma, are ignored.
- **FR-002**: If `ALLOWED_IPS` is unset, empty or blank, every client IP is allowed (today's behaviour, for internal use).
- **FR-003**: If `ALLOWED_IPS` is set, the client IP is checked before any authentication processing, on every request path including the public OAuth and discovery paths. A client IP not in the list gets HTTP 403 immediately; the bearer token is not looked at.
- **FR-004**: The 403 response body is generic: it does not reveal the allowlist or the reason.
- **FR-005**: Each blocked request is logged at WARNING level with its client IP (the log line carries a timestamp through the standard logging format). The log never contains the Authorization header or the token.
- **FR-006**: By default the client IP is the address of the direct network connection, and `X-Forwarded-For`, `X-Real-IP` and similar headers are ignored, because a caller can set them to anything.
- **FR-010**: Behind a reverse proxy the direct connection is the proxy. An environment variable `TRUSTED_PROXIES` (same format as `ALLOWED_IPS`; unset or blank means none) lists the proxies whose `X-Forwarded-For` header may be believed. Only when the direct peer is inside `TRUSTED_PROXIES` is the header read, and it is read from the right: each trusted proxy appends the address it saw, so the rightmost entry that is not itself a trusted proxy is the client. Entries to its left are caller-supplied and ignored. If every entry is a trusted proxy, the leftmost is used. No header from a trusted proxy means the client is the proxy itself.
- **FR-011**: A forwarded entry that is not an IP address makes the client IP unknown, so the request is refused (FR-008). An invalid `TRUSTED_PROXIES` entry stops the server starting with an error naming `TRUSTED_PROXIES` and the bad entry (as FR-007).
- **FR-012**: The IP written to the log (FR-005) is the client IP as determined by FR-006 and FR-010, not the proxy's.
- **FR-007**: An invalid entry in `ALLOWED_IPS` (not an IP address or CIDR range) makes the server refuse to start with an error that names `ALLOWED_IPS` and the bad entry. An invalid list must never silently mean "allow everyone".
- **FR-008**: With a restriction in force, a request whose client IP is missing or cannot be parsed is refused (fail closed).
- **FR-009**: An IPv4 client that a dual-stack listener reports as an IPv4-mapped IPv6 address (for example `::ffff:10.0.0.5`) is matched against the IPv4 entries.
- **SC-001**: All existing tests still pass.
- **SC-002**: The behaviours above are covered by automatic tests that need no network.

## Assumptions to confirm (Richard)
- **A1**: The deployment sits behind a reverse proxy that appends to `X-Forwarded-For`. Richard supplies the proxy's address(es) for `TRUSTED_PROXIES`; without them the gateway sees only the proxy's IP. `X-Real-IP` and the standard `Forwarded` header are not supported.
- **A2**: An invalid list stops the server (FR-007) rather than falling back to allow-all or deny-all.
- **A3**: The check applies to every path, including `/oauth/token` and `/.well-known/...`, not only `/mcp` and `/sse`.
