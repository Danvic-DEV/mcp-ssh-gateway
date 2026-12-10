# Data Model: Token lifecycle

## Access token
- Value: random; only its SHA-256 hash is kept, in memory.
- Fields: hash, family id, expires at (issue time plus 3600 s).
- Valid while: not expired and not revoked.

## Refresh token
- Value: random; only its SHA-256 hash is stored.
- Fields: hash, family id, client id, expires at (issue time plus 7 days), used.
- States: unused, used, revoked, expired. Unused to used on exchange; any state to revoked on revocation or family revocation.
- Issued only at an authorization-code sign-in and at each refresh, always with the client id of the sign-in.
- Valid for an exchange only when the request names the same client id.

## Sign-in family
- A random id created at an authorization-code sign-in.
- Holds every access and refresh token descended from that sign-in; revoking the family revokes all of them.

## Store file `/app/ssh_keys/refresh_tokens.json`
- A list of refresh-token records (hash, family id, client id, expires at, used). Contains no token value. Mode 0600. Expired entries are dropped when it is written.
