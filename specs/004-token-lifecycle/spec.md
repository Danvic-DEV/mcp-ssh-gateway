# Feature Specification: Token lifecycle

**Feature Branch**: `004-token-lifecycle`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Implement proper token lifecycle management. Current implementation issues static non-expiring access tokens. This is a security risk and doesn't follow OAuth 2.0 best practices. Proposed: Short-lived access tokens: access tokens expire after 1 hour; include `expires_in: 3600` in token response; validate expiry on every request. Refresh tokens: issue refresh token alongside access token; refresh tokens valid for 7 days; implement `POST /oauth/token` with `grant_type=refresh_token`; refresh tokens are single-use (rotate on each use); store refresh tokens in `/app/ssh_keys/refresh_tokens.json`. Token revocation: implement `POST /oauth/revoke` per RFC 7009; accept `token` and `token_type_hint` parameters; revoke both access and refresh tokens; add `/oauth/revoke` to OAuth discovery document. Discovery document updates: add `grant_types_supported: [\"authorization_code\", \"refresh_token\"]`; add `revocation_endpoint`; add `token_endpoint_auth_methods_supported`. Priority: must-have before public internet exposure. (Source: GitHub issue #3, Danvic-DEV/mcp-ssh-gateway.)"

## Clarifications

### Session 2026-12-10

- Q: Is the Cline token from spec 002 accepted as a bearer? → A: Yes. In `cline` mode, and in the combined mode, the separate Cline token is accepted as a bearer, as an explicit exception to FR-015. The fixed configured token is still never accepted.
- Q: Is a refresh token tied to the client that received it? → A: Yes. A refresh token works only when the request names the same `client_id` as the sign-in that issued it; any other `client_id` is refused as `invalid_grant`.
- Q: Does signing in or refreshing still need `AUTH_TOKEN` to be set? → A: No. Sign-in, refresh and revocation work whether or not `AUTH_TOKEN` is set; the setting only turns bearer checking on.
- Q: What does the `AUTH_TOKEN` setting mean afterwards? → A: (Decided by the operator on 2026-12-10 and recorded here.) It only turns bearer checking on; its value is never accepted as a bearer.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Access that expires (Priority: P1)

A client that signs in gets access that lasts one hour. After that the gateway refuses it, so a leaked access token stops working on its own.

**Why this priority**: It removes the risk of a token that works forever, which is the core problem.

**Independent Test**: Sign in, use the access token inside the hour (works), use it after the hour (refused).

**Acceptance Scenarios**:

1. **Given** a client has just signed in, **When** it reads the token response, **Then** the response states the access token lasts 3600 seconds.
2. **Given** an access token is less than one hour old, **When** it is used, **Then** the request is accepted.
3. **Given** an access token is more than one hour old, **When** it is used, **Then** the request is refused exactly like a request with no token.

---

### User Story 2 - Stay signed in without asking the person again (Priority: P1)

A client whose access token has expired exchanges a refresh token for a new access token and a new refresh token, so the person is not asked to sign in again for up to seven days.

**Why this priority**: Without it, short-lived access would make the gateway unusable.

**Independent Test**: Sign in, wait past the access lifetime, refresh, and use the new access token.

**Acceptance Scenarios**:

1. **Given** a client holds a valid refresh token, **When** it asks for a new access token with it, **Then** it receives a new access token and a new refresh token.
2. **Given** a refresh token has been used once, **When** it is presented again, **Then** it is refused.
3. **Given** a refresh token is more than seven days old, **When** it is presented, **Then** it is refused.
4. **Given** a refresh token that was already used is presented again, **When** the gateway refuses it, **Then** the tokens issued from that same sign-in no longer work either.
5. **Given** the gateway restarts, **When** a client presents a refresh token issued before the restart, **Then** it still works.

---

### User Story 3 - Cut a client off (Priority: P2)

An operator or client can revoke a token so it stops working at once.

**Why this priority**: It is the remedy when a token is known to be leaked.

**Independent Test**: Revoke a refresh token; neither it nor its access tokens work afterwards.

**Acceptance Scenarios**:

1. **Given** a valid refresh token, **When** it is revoked, **Then** it and the access tokens issued with it stop working.
2. **Given** a valid access token, **When** it is revoked, **Then** it stops working.
3. **Given** a token the gateway does not know, **When** revocation is requested, **Then** the gateway answers as it would for a known token, so the answer reveals nothing.

---

### User Story 4 - Clients can discover the new abilities (Priority: P2)

A client reading the gateway's sign-in description learns that refresh and revocation are supported and where to find them.

**Why this priority**: Standard clients rely on the description to know what the gateway offers.

**Independent Test**: Read the description; it lists refresh as a supported grant, the revocation address, and the client authentication methods accepted.

**Acceptance Scenarios**:

1. **Given** the gateway is running, **When** a client reads the sign-in description, **Then** it lists the authorization-code and refresh grants, the revocation address, and the supported client authentication methods.

---

### Edge Cases

- The stored refresh-token file is missing or damaged at startup: the gateway still starts, with no refresh tokens (clients sign in again) and a warning.
- A refresh request with a missing or malformed parameter: refused with the standard error.
- Two refresh requests with the same token at the same moment: only one succeeds.
- A token value must never appear in a log.
- A revocation request that presents a wrong or missing type hint: still handled correctly.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every access token the gateway issues MUST expire after one hour, and the token response MUST state that lifetime as 3600 seconds.
- **FR-002**: The gateway MUST check expiry on every request and refuse an expired access token exactly as it refuses a missing one.
- **FR-003**: An authorization-code sign-in MUST also issue a refresh token valid for seven days.
- **FR-004**: The gateway MUST accept a refresh token, together with the same `client_id` that signed in, in exchange for a new access token and a new refresh token. A different `client_id` MUST be refused like any other unusable refresh token.
- **FR-005**: A refresh token MUST work once only; the one used is invalid afterwards.
- **FR-006**: An unknown, expired, revoked or already-used refresh token MUST be refused with the standard error, without saying which of those it was.
- **FR-007**: When an already-used refresh token is presented again, the gateway MUST also revoke the tokens issued from that sign-in and log a warning.
- **FR-008**: The gateway MUST let a token be revoked, in line with the standard for token revocation, accepting the token and an optional type hint. Revoking a refresh token MUST also revoke the access tokens issued with it.
- **FR-009**: Revoking an unknown or already-revoked token MUST get the same successful answer as revoking a known one.
- **FR-010**: Refresh tokens MUST be stored so they survive a restart, in `/app/ssh_keys/refresh_tokens.json`. The file MUST NOT contain a value that can be presented as a token, and MUST be readable only by the gateway.
- **FR-011**: A missing or damaged store MUST NOT stop the gateway starting; it starts with no refresh tokens and logs a warning.
- **FR-012**: The sign-in description MUST list the authorization-code and refresh grants, give the revocation address, and list the client authentication methods the gateway accepts.
- **FR-013**: Token values MUST NOT be written to any log.
- **FR-014**: The operator documentation MUST describe the lifetimes, the refresh and revocation calls, and where the store lives.
- **FR-015**: The gateway's fixed configured token MUST NOT be accepted as a bearer on requests; the `AUTH_TOKEN` setting only turns bearer checking on and its value is never accepted as a bearer. Signing in, refreshing and revoking MUST work whether or not `AUTH_TOKEN` is set. Only access tokens issued by the gateway that have not expired or been revoked are accepted, with one exception: the separate Cline token defined in the client mode feature (spec 002) is accepted as a bearer in `cline` mode and in the combined mode.
- **FR-016**: Only the authorization-code sign-in MUST receive a refresh token. A client-credentials sign-in receives an access token only.

### Key Entities

- **Access token**: short-lived proof of sign-in; one hour.
- **Refresh token**: longer-lived, single-use credential to obtain a new access token; seven days; kept in the store.
- **Sign-in family**: all tokens that descend from one sign-in; revoked together when needed.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: No access token works more than one hour after it was issued.
- **SC-002**: A client can stay signed in for seven days without the person signing in again.
- **SC-003**: After revocation, the token (and for a refresh token, its access tokens) is refused on the next request.
- **SC-004**: The store file holds no value that can be used as a token.
- **SC-005**: Each behaviour above can be shown by an automatic test that needs no network, with time controlled by the test.

## Assumptions

- The lifetimes (one hour, seven days) are fixed values, as the request states.
- Access tokens do not have to survive a gateway restart; clients then refresh.
- The authorization-code sign-in is the main flow; the existing client-credentials sign-in remains available.
- Client authentication methods listed are the ones the gateway already accepts today.
