# Plan: IP allowlist

- A new module `src/ssh_mcp_server/ip_allowlist.py` holds three pure functions, `parse_allowed_ips(value, name="ALLOWED_IPS")` (the name is used in the error message so it serves `TRUSTED_PROXIES` too), `ip_allowed(client_ip, networks)` and `client_ip_from(direct_ip, forwarded_for, trusted_proxies)`, using only the standard `ipaddress` module. No network access, no server import, so it is testable on its own.
- `src/ssh_mcp_server/server.py` reads `ALLOWED_IPS` and `TRUSTED_PROXIES` once at import into module-level `ALLOWED_NETWORKS` and `TRUSTED_PROXY_NETWORKS` (an empty tuple means no restriction / no trusted proxy) and `BearerAuthMiddleware.dispatch` works out the client IP with `client_ip_from(request.client.host, <all X-Forwarded-For header values joined by commas>, TRUSTED_PROXY_NETWORKS)` and checks it first, before the public-path and bearer checks.
- A blocked request returns `JSONResponse({"detail": "Forbidden"}, status_code=403)` and logs `blocked request from IP <ip> (not in ALLOWED_IPS)` at WARNING through a module logger.
- `env.example` and `README.md` document `ALLOWED_IPS` and `TRUSTED_PROXIES` (a plain documentation change, done with T002).
- Tests: standard `unittest`, the repo's existing style. The hidden checks in `checks/` are separate from the repository's own `tests/`.
