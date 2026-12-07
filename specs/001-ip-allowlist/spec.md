# Feature Specification: IP allowlist for the gateway

**Source**: GitHub issue #4, "Add IP allowlist to bearer auth middleware".

## Problem
The gateway accepts requests from any IP address that presents a valid bearer token. That is not enough for a publicly exposed SSH proxy: a leaked token would work from anywhere. An operator needs to say which addresses may use the gateway at all, and the gateway must refuse everyone else before it looks at any credential.

## Users
- **Operator**: deploys the gateway and sets its environment.
- **Caller**: a legitimate client (an MCP client, an OAuth flow) that reaches the gateway directly or through the operator's reverse proxy.
- **Intruder**: someone holding a stolen token, or crafting requests, from an address the operator did not allow.

## Requirements

- **FR-001**: The operator can restrict access with an environment variable `ALLOWED_IPS`: a comma separated list of IP addresses and CIDR ranges, IPv4 or IPv6. A single address means just that address. Spaces around entries, and a trailing comma, make no difference.
- **FR-002**: If `ALLOWED_IPS` is unset, empty or blank, there is no restriction and every client is allowed, exactly as the gateway behaves today.
- **FR-003**: When `ALLOWED_IPS` is set, a request from a client address outside the list is answered with HTTP 403 immediately, on every path including the public OAuth and discovery paths. The bearer token is not looked at. A request from inside the list carries on to the normal checks unchanged.
- **FR-004**: The 403 response does not reveal the allowlist or why the request was refused.
- **FR-005**: Every refused request is logged at WARNING level with the client address. The log never contains the Authorization header or the token.
- **FR-006**: By default the client address is the address of the direct network connection. `X-Forwarded-For`, `X-Real-IP` and similar headers have no effect, because a caller can set them to anything.
- **FR-007**: Behind a reverse proxy the direct connection is the proxy. The operator can list the proxies with an environment variable `TRUSTED_PROXIES` (same format as `ALLOWED_IPS`; unset or blank means none). Only a request whose direct connection is one of those proxies has its `X-Forwarded-For` header believed. Each trusted proxy appends the address it saw, so the client is the rightmost entry that is not itself a trusted proxy; entries to its left are written by the caller and are ignored. If every entry is a trusted proxy, the leftmost is the client. If the trusted proxy sent no header, the client is the proxy itself.
- **FR-008**: An entry in `ALLOWED_IPS` or `TRUSTED_PROXIES` that is not an IP address or CIDR range makes the gateway refuse to start, with an error that names the setting and the bad entry. A mistyped list must never silently mean "allow everyone".
- **FR-009**: When a restriction is in force, a request whose client address is missing or cannot be read as an IP address (including a malformed entry in a trusted forwarded header) is refused.
- **FR-010**: An IPv4 client that a dual-stack listener reports as an IPv4-mapped IPv6 address (for example `::ffff:10.0.0.5`) is treated as that IPv4 address when matching. The same holds for an entry in `ALLOWED_IPS` or `TRUSTED_PROXIES` written in the IPv4-mapped form: it is treated as its IPv4 address, so the mapped and the plain form of an address allow the same clients.
- **FR-011**: The address written to the log (FR-005) is the client address as decided by FR-006 and FR-007, not the proxy's.
- **FR-012**: `env.example` and `README.md` describe `ALLOWED_IPS` and `TRUSTED_PROXIES`, what they do when unset, and when `TRUSTED_PROXIES` is needed.
- **SC-001**: Everything that worked before still works when neither setting is used.
- **SC-002**: Each behaviour above is proved by automatic tests that need no network.

## Acceptance scenarios
1. With `ALLOWED_IPS=10.0.0.0/24`, a request from 10.0.0.5 reaches the normal authentication and a request from 192.168.1.9 gets 403 without the token being read.
2. With `ALLOWED_IPS` unset, a request from any address behaves as it did before this feature.
3. With `ALLOWED_IPS=10.0.0.1, 2001:db8::/32,` (spaces, IPv6, trailing comma) the list is accepted and allows exactly two things: the address 10.0.0.1 and the 2001:db8::/32 range.
4. With `ALLOWED_IPS=10.0.0.1,not-an-ip` the gateway does not start and the error names `ALLOWED_IPS` and `not-an-ip`.
5. With `ALLOWED_IPS=10.0.0.1` and no `TRUSTED_PROXIES`, a request from 192.168.1.9 carrying `X-Forwarded-For: 10.0.0.1` is refused.
6. With `ALLOWED_IPS=203.0.113.7` and `TRUSTED_PROXIES=10.0.0.0/8`, a request arriving from 10.0.0.2 with `X-Forwarded-For: 198.51.100.1, 203.0.113.7` is allowed; with `X-Forwarded-For: 203.0.113.7, 198.51.100.1` it is refused, because the rightmost untrusted entry is the client.
7. A refused request leaves one WARNING line with the client address and nothing from the Authorization header.

## Assumptions to confirm
- **A1**: The deployment sits behind a reverse proxy that appends to `X-Forwarded-For`. The operator supplies the proxy's address(es) for `TRUSTED_PROXIES`; without them the gateway sees only the proxy's address. `X-Real-IP` and the standard `Forwarded` header are not supported.
- **A2**: An invalid list stops the gateway starting (FR-008) rather than falling back to allow-all or deny-all.
- **A3**: The check applies to every path, including `/oauth/token` and `/.well-known/...`, not only `/mcp` and `/sse`.
