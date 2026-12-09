import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import unittest
from unittest.mock import MagicMock
from ssh_mcp_server.server import IPAllowlistMiddleware
from ssh_mcp_server.ip_allowlist import check_allowed_ips
from starlette.requests import Request
from starlette.responses import JSONResponse
import ipaddress

class TestFR009(unittest.TestCase):
    async def test_malformed_client_address_refused(self):
        """Requirement FR-009: Request with missing or malformed client address is refused when restriction is in force."""
        # Setup: Restriction is in force
        allowed_networks = [ipaddress.ip_network('10.0.0.1/32')]
        
        # Case 1: Malformed hostname
        request_malformed = MagicMock(spec=Request)
        request_malformed.client.host = 'invalid-hostname'
        
        # Case 2: Missing client info
        request_missing = MagicMock(spec=Request)
        request_missing.client = None
        
        # Test check_allowed_ips directly
        self.assertFalse(check_allowed_ips(request_malformed, allowed_networks))
        self.assertFalse(check_allowed_ips(request_missing, allowed_networks))
        
        # Test via Middleware
        middleware = IPAllowlistMiddleware(MagicMock())
        
        # We mock call_next to ensure it's NOT called
        call_next = MagicMock()
        
        # Simulate request with malformed host
        # Note: We need to patch the module level _ALLOWED_IPS_NETWORKS for the middleware's internal call
        import ssh_mcp_server.server as server
        server._ALLOWED_IPS_NETWORKS = allowed_networks
        
        response_malformed = await middleware.dispatch(request_malformed, call_next)
        self.assertEqual(response_malformed.status_code, 403)
        call_next.assert_not_called()
        
        call_next.reset_mock()
        
        response_missing = await middleware.dispatch(request_missing, call_next)
        self.assertEqual(response_missing.status_code, 403)
        call_next.assert_not_called()

# To run this as a standard unittest:
if __name__ == "__main__":
    import asyncio
    unittest.main()
