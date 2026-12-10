# Data Model: Client mode

## Client mode setting
- **Source**: `CLIENT_MODE` environment variable.
- **Value**: a set of one or more of `claude`, `cline`, `generic`.
- **Rules**: unset or blank means `{claude}`; entries separated by commas, spaces and letter case ignored, empty entries ignored; an unknown entry is an error naming `CLIENT_MODE` and the entry; `generic` is valid only as the sole entry; `claude` and `cline` together is the combined mode.

## Cline token
- **Source**: `CLINE_TOKEN` environment variable.
- **Rules**: required (non-blank) when `cline` is in the mode set, otherwise ignored; compared in constant time; never logged; separate from `AUTH_TOKEN`.

## Decision: is a bearer acceptable
- **Inputs**: the mode set, the request's bearer value, the issued-token check, the Cline token.
- **Output**: accept or refuse.
- **Rules**: `generic` accepts everything; otherwise accept if (`claude` in the set and the issued-token check passes) or (`cline` in the set and the bearer equals the Cline token); otherwise refuse with the existing 401.

## Bearer checking switch
- **Rules**: checking is on when `AUTH_TOKEN` is set or `cline` is in the mode set; off in `generic`.
