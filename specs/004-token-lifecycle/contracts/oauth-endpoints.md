# Contract: OAuth endpoints

## `POST /oauth/token`
- `grant_type=authorization_code`: as today; the response now has `access_token`, `token_type: "Bearer"`, `expires_in: 3600` and `refresh_token`.
- `grant_type=client_credentials`: as today; the response has `access_token`, `token_type`, `expires_in: 3600` and no refresh token.
- `grant_type=refresh_token` with `refresh_token` and the same `client_id` that signed in: success returns a new access token and a new refresh token as above. An unknown, expired, revoked or used token, or a different `client_id`, returns `400 {"error": "invalid_grant"}` with no further detail. A used token also revokes its family.
- A missing or malformed parameter returns `400 {"error": "invalid_request"}`.
- Responses carry `Cache-Control: no-store`.

## `POST /oauth/revoke` (RFC 7009)
- Form or JSON: `token`, optional `token_type_hint` (`access_token` or `refresh_token`).
- Always answers `200` with an empty body, including for unknown or already revoked tokens.
- Revoking a refresh token also revokes the access tokens of its family.
- Public path, like the other OAuth paths.

## Discovery document (`/.well-known/oauth-authorization-server`)
Adds `revocation_endpoint`; `grant_types_supported` lists `authorization_code`, `refresh_token`, `client_credentials`; `token_endpoint_auth_methods_supported` lists `client_secret_post`, `none`.

## Protected paths (`/mcp`, `/sse`)
Accept an unexpired, unrevoked gateway-issued access token (and the Cline token per the client mode feature). Anything else gets `401` with `WWW-Authenticate: Bearer`, the same answer as a missing token.
