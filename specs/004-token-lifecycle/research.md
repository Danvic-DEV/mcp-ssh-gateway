# Research: Token lifecycle

No `NEEDS CLARIFICATION` items remain in the technical context.

## Token values and storage
- **Decision**: `secrets.token_urlsafe(32)`; keep only SHA-256 hashes (access tokens in a dict in memory, refresh tokens in the JSON store).
- **Rationale**: the spec requires the store hold nothing presentable as a token; high-entropy random tokens do not need a slow hash.
- **Alternatives considered**: signed self-contained tokens (cannot be revoked without a list anyway).

## Single use and replay
- **Decision**: each refresh record has a family id and a used flag; using a record marks it used and issues the next in the same family; presenting a used record revokes the family and logs a WARNING.
- **Rationale**: spec FR-005 and FR-007.

## Concurrency
- **Decision**: one `threading.Lock` around the refresh path; writes use a temp file and `os.replace`, file mode 0600.
- **Rationale**: spec edge case (two simultaneous refreshes, only one wins); the gateway is a single process.

## Expiry
- **Decision**: the module takes a `now()` callable; tests inject it.
- **Rationale**: spec SC-005 (time controlled by the test).

## Existing code touched
- `oauth_token` currently returns `AUTH_TOKEN` for both grants; `_is_valid_bearer_header` compares with `AUTH_TOKEN`; `oauth_authorization_server_metadata` builds the discovery document. All three are replaced or extended.

## Failure of the store
- **Decision**: a missing, unreadable or malformed file is treated as empty and logged at WARNING; entries past expiry are dropped on load and on each write.
