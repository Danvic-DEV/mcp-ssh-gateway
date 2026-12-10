# Data Model: Client mode

## Client mode setting
- **Source**: `CLIENT_MODE` environment variable.
- **Value**: a set of one or more of `claude`, `cline`, `generic`.
- **Rules**:
  - unset or blank means `{claude}`
  - entries are separated by commas; spaces and letter case are ignored
  - an unknown entry is an error naming `CLIENT_MODE` and the entry
  - `generic` is valid only as the sole entry
  - `claude` and `cline` together is the combined mode
  - an empty entry from a trailing comma is ignored

## Cline token
- **Source**: `CLINE_TOKEN` environment variable.
- **Rules**: required (non-blank) when `cline` is in the mode set, otherwise ignored; compared in constant time; never logged; separate from `AUTH_TOKEN`.

## Decision: is a bearer acceptable
- **Inputs**: the mode set, the request's bearer value, the gateway-issued token check, the Cline token.
- **Output**: accept or refuse.
- **Rules**: `generic` accepts everything; otherwise accept if (`claude` in set and the issued-token check passes) or (`cline` in set and the bearer equals the Cline token); otherwise refuse with the existing 401.
