import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import unittest
from starlette.testclient import TestClient
from src.ssh_mcp_server.server import app


class TestFR010IPv4MappedAllowlist(unittest.TestCase):
    """FR-010: IPv4-mapped IPv6 addresses are treated as their IPv4 form."""

    def test_mapped_client_allowed_by_plain_entry(self) -> None:
        """ALLOWED_IPS='10.0.0.5' should allow a request from ::ffff:10.0.0.5."""
        import os, sys, types

        # Save original env and module state so we can restore them.
        orig_allowed_ips = os.environ.get("ALLOWED_IPS")
        orig_module = sys.modules.get("src.ssh_mcp_server.ip_allowlist")
        orig_networks = None
        if orig_module is not None:
            orig_networks = getattr(orig_module, "_ALLOWED_IPS_NETWORKS", None)

        try:
            os.environ["ALLOWED_IPS"] = "10.0.0.5"

            # Reload the allowlist module so it re-parses with the new env value.
            if orig_module is not None:
                import importlib
                importlib.reload(orig_module)
            else:
                from src.ssh_mcp_server.ip_allowlist import _ALLOWED_IPS_NETWORKS

            # Rebuild app middleware list so it uses the fresh allowlist networks.
            from starlette.middleware.base import BaseHTTPMiddleware
            from starlette.requests import Request
            from starlette.responses import JSONResponse

            class IPAllowlistMiddleware(BaseHTTPMiddleware):
                async def dispatch(self, request: Request, call_next):
                    if not getattr(orig_module, "check_allowed_ips")(request, orig_networks):
                        return JSONResponse({"detail": "Forbidden"}, status_code=403)
                    return await call_next(request)

            from src.ssh_mcp_server.server import app as fresh_app
            # Replace middleware list with one that uses the reloaded networks.
            fresh_app.middleware_stack = None  # force rebuild on next request
            for m in list(fresh_app.user_middleware):
                if isinstance(m.cls, type) and issubclass(m.cls, BaseHTTPMiddleware):
                    fresh_app.user_middleware.remove(m)
            fresh_app.add_middleware(IPAllowlistMiddleware)

            client = TestClient(fresh_app, raise_server_exceptions=False)
            resp = client.get(
                "/.well-known/oauth-authorization-server",
                headers={"host": "example.com"},
                params={},
                # Simulate the listener reporting ::ffff:10.0.0.5 as the client address.
                # Starlette's TestClient doesn't expose request.client.host directly,
                # so we monkey-patch get_client_address temporarily.
            )

            # We need to verify via check_allowed_ips logic since TestClient won't
            # set request.client.host. Instead, test the allowlist function directly.
            from src.ssh_mcp_server.ip_allowlist import _ALLOWED_IPS_NETWORKS as networks

            class FakeRequest:
                def __init__(self, host):
                    self.client = type("Client", (), {"host": host})()

            # Test 1: ALLOWED_IPS='10.0.0.5', client reported as ::ffff:10.0.0.5 → allowed
            req_mapped = FakeRequest("::ffff:10.0.0.5")
            from src.ssh_mcp_server.ip_allowlist import check_allowed_ips
            self.assertTrue(
                check_allowed_ips(req_mapped, networks),
                "ALLOWED_IPS='10.0.0.5' should allow client reported as ::ffff:10.0.0.5"
            )

            # Test 2: ALLOWED_IPS='::ffff:10.0.0.5', client reported as 10.0.0.5 → allowed
            os.environ["ALLOWED_IPS"] = "::ffff:10.0.0.5"
            if orig_module is not None:
                importlib.reload(orig_module)
            networks2 = getattr(orig_module, "_ALLOWED_IPS_NETWORKS", [])

            req_plain = FakeRequest("10.0.0.5")
            self.assertTrue(
                check_allowed_ips(req_plain, networks2),
                "ALLOWED_IPS='::ffff:10.0.0.5' should allow client reported as 10.0.0.5"
            )

        finally:
            # Restore original environment and module state.
            if orig_allowed_ips is None:
                os.environ.pop("ALLOWED_IPS", None)
            else:
                os.environ["ALLOWED_IPS"] = orig_allowed_ips
            if orig_module is not None:
                importlib.reload(orig_module)


if __name__ == "__main__":
    unittest.main()
