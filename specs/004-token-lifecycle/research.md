# Research: Token lifecycle

No `NEEDS CLARIFICATION` items remain in the technical context.

## R1 Token values and storage
- **Decision**: `secrets.token_urlsafe(32)`; keep only SHA-256 hashes (access tokens in a dict in memory, refresh tokens in the JSON store).
- **Rationale**: spec SC-004 and FR-010 require the store to hold nothing presentable as a token; high-entropy random tokens do not need a slow hash.
- **Alternatives considered**: signed self-contained tokens (cannot be revoked without a list anyway).

## R2 Single use and replay
- **Decision**: each refresh record has a family id and a used flag; exchanging marks it used and issues the next pair in the family; presenting a used record revokes the family and logs a WARNING.
- **Rationale**: spec FR-005 and FR-007.

## R3 Concurrency
- **Decision**: one `threading.Lock` around the refresh path; writes go through a temporary file created with mode 0600 and `os.replace`; a test checks the mode (FR-010).
- **Rationale**: spec edge case (two simultaneous refreshes, only one wins); the gateway is a single process.

## R4 Time
- **Decision**: the module takes a `now()` callable; tests inject it.
- **Rationale**: spec SC-005.

## R5 Existing code touched
- `oauth_token` returns `AUTH_TOKEN` for both grants today; `_is_valid_bearer_header` compares against `AUTH_TOKEN`; `oauth_authorization_server_metadata` builds the discovery document; `_is_public_oauth_path` lists public paths. All four change. The helper `_issued_access_token()` (returns `AUTH_TOKEN` today) is replaced by the token manager's validation. `oauth_token` returns 503 `server_misconfigured` when `AUTH_TOKEN` is unset; that gate is removed for all sign-in grants (authorization-code, refresh and client-credentials) so sign-in does not depend on `AUTH_TOKEN` (spec clarification 4). `hardening.py` uses `AUTH_TOKEN` only as a presence check, so it is unaffected.

## R6 Store failure
- **Decision**: a missing, unreadable or malformed file is treated as empty and logged at WARNING; expired entries are dropped on load and on each write.
- **Rationale**: spec FR-011.

## R8 Client binding
- **Decision**: the refresh record keeps the `client_id` of the sign-in; the exchange compares it with the `client_id` in the request and treats a mismatch like any unusable token (`invalid_grant`, no detail). A mismatch does not mark the token used.
- **Rationale**: spec FR-004 and clarification 2.
- **Alternatives considered**: marking the token used on mismatch (lets a wrong client burn a valid token).

## R9 Malformed requests
- **Decision**: a refresh request with a missing or malformed parameter returns `400` with `invalid_request`; the store is not touched.
- **Rationale**: spec edge case.

## R7 Revocation lookup
- **Decision**: the revoke call searches access and refresh tokens regardless of `token_type_hint`, always answering 200.
- **Rationale**: RFC 7009 treats the hint as optional; spec FR-009 requires an identical answer for unknown tokens.
