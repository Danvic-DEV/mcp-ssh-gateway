# Tasks: IP allowlist

## Phase 1: parsing and matching
- [ ] T001 Create `src/ssh_mcp_server/ip_allowlist.py` with `parse_allowed_ips`, `ip_allowed` and `client_ip_from` as in the plan (FR-001, FR-002, FR-006, FR-007, FR-008, FR-009, FR-010, FR-011).

## Phase 2: enforce it
- [ ] T002 In `src/ssh_mcp_server/server.py`, add `ALLOWED_NETWORKS`, `TRUSTED_PROXY_NETWORKS` and the IP check at the top of `BearerAuthMiddleware.dispatch`, and document `ALLOWED_IPS` and `TRUSTED_PROXIES` in `env.example` and `README.md` (FR-003, FR-004, FR-005, FR-006, FR-007, FR-010, FR-011, FR-012).

## Dependencies
- T002 depends on T001
