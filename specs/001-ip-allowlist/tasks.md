# Tasks: IP allowlist

## Phase 1: restrict by address
- [ ] T001 Let the operator restrict the gateway to an allowlist of client addresses with `ALLOWED_IPS`: requests from outside the list get a generic 403 before any authentication on every path, refused requests are logged without credentials, an unset or blank list changes nothing, an invalid entry stops the gateway starting, and an IPv4-mapped IPv6 client matches its IPv4 entry (FR-001, FR-002, FR-003, FR-004, FR-005, FR-006, FR-008, FR-009, FR-010, FR-011).

## Phase 2: behind a proxy
- [ ] T002 Let the operator name the reverse proxies whose `X-Forwarded-For` header is believed with `TRUSTED_PROXIES`, so the allowlist and the log use the real client address, and a bad entry in `TRUSTED_PROXIES` stops the gateway starting (FR-007, FR-008, FR-009, FR-011).

## Phase 3: tell the operator
- [ ] T003 Document `ALLOWED_IPS` and `TRUSTED_PROXIES` in `env.example` and `README.md` (FR-012).

## Dependencies
- T002 depends on T001
- T003 depends on T002
