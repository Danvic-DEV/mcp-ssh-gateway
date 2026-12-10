# Contract: client mode settings

The gateway's interface for this feature is its environment settings and the startup and request behaviour they cause.

## Settings

| Setting | Values | Default | Effect |
|---------|--------|---------|--------|
| `CLIENT_MODE` | `claude`, `cline`, `generic`, or `claude,cline` | `claude` | chooses how clients sign in |
| `CLINE_TOKEN` | any non-blank string | none | the bearer token a Cline client presents; required when `cline` is on |

## Startup behaviour

| Condition | Result |
|-----------|--------|
| `CLIENT_MODE` unset or blank | runs as `claude` |
| unknown entry, for example `cilne` | does not start; error names `CLIENT_MODE` and `cilne` |
| `generic` together with another mode | does not start; error names `CLIENT_MODE` |
| `cline` on and `CLINE_TOKEN` blank | does not start; error names `CLINE_TOKEN` |
| `generic` | starts; WARNING that no sign-in is required |

## Request behaviour on `/mcp` and `/sse`

| Mode | Bearer accepted |
|------|-----------------|
| `claude` | the gateway-issued access token (as today) |
| `cline` | `CLINE_TOKEN` |
| `claude,cline` | either of the above |
| `generic` | no bearer needed |

Any other request gets the existing HTTP 401 with `WWW-Authenticate: Bearer`. The IP allowlist (spec 001) runs before this check in every mode. OAuth and discovery paths stay public as today.
