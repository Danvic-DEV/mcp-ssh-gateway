# Quickstart: Token lifecycle

Tests need no network; time is controlled by the test.

1. **Expiry**: sign in; the response has `expires_in: 3600`; the access token works at 59 minutes and gets 401 at 61 minutes.
2. **Refresh**: exchange the refresh token; a new pair works; the old refresh token is refused with `invalid_grant`.
3. **Replay**: present the used refresh token again; it is refused, the new pair stops working, and one WARNING is logged.
4. **Seven days**: a refresh token older than seven days is refused.
5. **Revoke**: revoke a refresh token; it and its access tokens stop working; revoking an unknown token still answers 200.
6. **Restart**: build a new token store from the same file; a refresh token issued before still works.
7. **Store content**: the file contains no value that can be presented as a token.
8. **Damaged store**: a corrupt file starts the gateway with no refresh tokens and a WARNING.
9. **Discovery**: the document shows the new grant, `revocation_endpoint`, and the auth methods.
10. **Fixed token**: the value of `AUTH_TOKEN` is refused as a bearer; the Cline token (spec 002) is accepted in `cline` mode.
11. **Client credentials**: returns an access token and `expires_in`, no refresh token.
