# Feature Specification: Client mode

**Feature Branch**: `002-client-mode`

**Created**: 2026-12-10

**Status**: Draft

**Input**: User description: "Add CLIENT_MODE env var to support multiple MCP client types. Different MCP clients have different authentication and transport requirements: Claude Desktop requires full OAuth 2.0 + PKCE authorization code flow; Cline requires SSE transport with bearer token auth; other clients may need different configurations. Proposed: a `CLIENT_MODE` environment variable that configures the server behaviour: `CLIENT_MODE=claude` - Full OAuth PKCE flow (default); `CLIENT_MODE=cline` - SSE transport + bearer token only; `CLIENT_MODE=generic` - No auth, internal use only. Long-term goal: support all modes simultaneously and let the client negotiate, so a single deployment works with any MCP client without reconfiguration. (Source: GitHub issue #1, Danvic-DEV/mcp-ssh-gateway.)"

## Clarifications

### Session 2026-12-10

- Q: Which bearer token does a `cline` client present? → A: A separate long-lived token the operator sets for `cline` mode only; the gateway's fixed configured token is still never accepted as a bearer (token lifecycle spec 004).
- Q: When all modes run at once, how does the gateway decide which sign-in a request is held to? → A: By what the request carries: a valid OAuth-issued token or the Cline token is accepted, anything else is refused; `generic` (no sign-in) cannot be part of the combined mode.
- Q: In `cline` mode, is bearer checking on even when `AUTH_TOKEN` is unset? → A: Yes. Selecting `cline` (or the combined mode) turns bearer checking on, whether or not `AUTH_TOKEN` is set.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Keep working as today for Claude Desktop (Priority: P1)

An operator who already runs the gateway for Claude Desktop changes nothing and it keeps working: Claude Desktop signs in through the full OAuth authorization-code flow with PKCE and then uses the gateway.

**Why this priority**: This is the existing behaviour and the default. Adding other modes must not break it.

**Independent Test**: Start the gateway with `CLIENT_MODE` unset, and again with `CLIENT_MODE=claude`; the sign-in flow behaves identically in both and identically to today.

**Acceptance Scenarios**:

1. **Given** `CLIENT_MODE` is not set, **When** a client starts the OAuth authorization-code flow with PKCE, **Then** it signs in and can use the gateway exactly as it can today.
2. **Given** `CLIENT_MODE=claude`, **When** a request arrives with no valid sign-in, **Then** it is refused exactly as today.

---

### User Story 2 - Connect Cline with a bearer token (Priority: P2)

An operator who wants to use Cline sets `CLIENT_MODE=cline`. Cline connects over the streaming (SSE) transport and authenticates with a bearer token only, without any OAuth sign-in.

**Why this priority**: It is the second client named in the request and the reason the setting exists.

**Independent Test**: Start the gateway with `CLIENT_MODE=cline` and a Cline token configured; a client sending that token over the SSE transport can use the gateway, and a client sending no token or a wrong one cannot.

**Acceptance Scenarios**:

1. **Given** `CLIENT_MODE=cline` and a configured Cline token, **When** a client connects over SSE with that token as a bearer token, **Then** it can use the gateway.
2. **Given** `CLIENT_MODE=cline`, **When** a client connects with no token or a wrong token, **Then** it is refused.
3. **Given** `CLIENT_MODE=cline` and no Cline token configured, **When** the gateway starts, **Then** it does not start and says why.

---

### User Story 3 - Open access for internal use (Priority: P3)

An operator on a trusted internal network sets `CLIENT_MODE=generic` so a client with no sign-in support can use the gateway without credentials.

**Why this priority**: Useful for internal tooling, but it is the least secure mode and the least needed.

**Independent Test**: Start the gateway with `CLIENT_MODE=generic`; a client with no credentials can use it.

**Acceptance Scenarios**:

1. **Given** `CLIENT_MODE=generic`, **When** a client connects with no credentials, **Then** it can use the gateway.
2. **Given** `CLIENT_MODE=generic`, **When** the gateway starts, **Then** it warns the operator that no sign-in is required.

---

### User Story 4 - Mistakes are caught at startup (Priority: P2)

An operator who mistypes the setting finds out when the gateway starts, not when a client is unexpectedly let in or locked out.

**Why this priority**: A typo that silently selected a looser mode would be a security hole.

**Independent Test**: Start the gateway with an unrecognised `CLIENT_MODE` value; it refuses to start and names the setting and the value.

**Acceptance Scenarios**:

1. **Given** `CLIENT_MODE` holds an unrecognised value, **When** the gateway starts, **Then** it does not start and the error names the setting and the value.
2. **Given** `CLIENT_MODE` differs from a valid value only in letter case or surrounding spaces, **When** the gateway starts, **Then** it is accepted as that value.

---

### Edge Cases

- `CLIENT_MODE` set but blank: treated as unset (the default).
- The IP restriction from spec 001 is configured together with any mode: it still applies in every mode, including the open one.
- The gateway runs in a mode that does not fit the client that connects (for example Claude Desktop against `cline` mode): the client is refused, not let in.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The operator MUST be able to choose how clients sign in by setting `CLIENT_MODE` to `claude`, `cline` or `generic`.
- **FR-002**: When `CLIENT_MODE` is unset or blank, the gateway MUST behave as `claude`, which is how it behaves today.
- **FR-003**: In `claude` mode the gateway MUST offer the OAuth authorization-code flow with PKCE and require a valid sign-in to use it, exactly as today.
- **FR-004**: In `cline` mode the gateway MUST accept clients over the SSE transport that present the Cline token as a bearer token, and MUST refuse clients that present no token or a wrong one. Selecting `cline` (or the combined mode) MUST turn bearer checking on whether or not `AUTH_TOKEN` is set.
- **FR-005**: In `generic` mode the gateway MUST accept clients without credentials.
- **FR-006**: An unrecognised `CLIENT_MODE` value MUST stop the gateway starting, with an error naming the setting and the value. Letter case and surrounding spaces MUST NOT matter.
- **FR-007**: The gateway MUST say at startup which mode is in force, and MUST warn that no sign-in is required whenever it runs in `generic` mode.
- **FR-008**: The gateway MUST NOT start in `cline` mode without a Cline token configured. The Cline token is separate from the gateway's fixed configured token, and the fixed configured token MUST NOT be accepted as a bearer in any mode.
- **FR-009**: The IP restriction (spec 001) MUST apply in every mode.
- **FR-010**: The operator documentation MUST describe each mode, what it requires, and that `generic` is for internal use only.
- **FR-011**: The gateway MUST be able to serve the `claude` and `cline` modes at once, with the client's own way of signing in deciding which applies: a request is accepted only if it carries a valid gateway-issued token or the Cline token, and anything else is refused. `generic` mode MUST NOT be part of this combined mode, because it has no sign-in to check.
- **FR-012**: In `generic` mode the gateway MUST warn the operator at startup, and MAY run with no IP restriction configured (the operator's responsibility).
- **FR-013**: In `cline` mode a client MAY use the SSE transport path and the other MCP path the gateway serves.

### Key Entities

- **Client mode**: the operator's choice of how clients sign in and which transport they use; one of `claude`, `cline`, `generic`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: An existing deployment that does not set `CLIENT_MODE` works exactly as before, with no change needed.
- **SC-002**: An operator can switch a deployment between the three modes by changing one setting and restarting.
- **SC-003**: Every unrecognised setting value is caught at startup; none results in a client being let in.
- **SC-004**: Each behaviour above can be shown by an automatic test that needs no network.

## Assumptions

- An operator can choose a single mode, or `claude` and `cline` together (FR-011).
- The bearer token used in `cline` mode is a separate long-lived token the operator sets for that mode only.
- The existing OAuth flow, discovery paths and token handling are reused for `claude` mode without change.
