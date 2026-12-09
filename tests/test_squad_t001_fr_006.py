import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import unittest
from unittest.mock import MagicMock
from starlette.requests import Request
from ssh_mcp_server.server import app
from ssh_mcp_server.ip_allowlist import _ALLOWED_IPS_NETWORKS
import ipaddress

class TestFR006(unittest.TestCase):
    def test_client_address_ignores_forwarded_headers(self):
        """
        Requirement FR-006: The client address is the address of the direct network connection.
        X-Forwarded-For, X-Real-IP and similar headers have no effect.
        """
        # Setup: Mock the allowed networks to 192.168.0.0/16
        # We override the module-level variable used by the middleware
        import ssh_mcp_server.ip_allowlist as ip_allowlist
        ip_allowlist._ALLOWED_IPS_NETWORKS = [ipaddress.ip_network('192.168.0.0/16')]

        # Case 1: Request from 10.0.0.1 with spoofed headers
        # The middleware should see 10.0.0.1 and return 403
        mock_request_spoofed = MagicMock(spec=Request)
        mock_request_spoofed.client = MagicMock()
        mock_request_spoofed.client.host = '10.0.0.1'
        mock_request_spoofed.headers = {
            'x-forwarded-for': '192.168.1.1',
            'x-real-ip': '192.168.1.1'
        }
        mock_request_spoofed.url.path = '/.well-known/oauth-authorization-server'

        # We test the middleware logic via the check_allowed_ips function 
        # which is what IPAllowlistMiddleware calls.
        from ssh_mcp_server.ip_allowlist import check_allowed_ips
        
        allowed = check_allowed_ips(mock_request_spoofed, ip_allowlist._ALLOWED_IPS_NETWORKS)
        self.assertFalse(allowed, "Request from 10.0.0.1 should be refused regardless of X-Forwarded-For headers")

        # Case 2: Request from 192.168.1.1 without spoofed headers
        # The middleware should see 192.168.1.1 and return True
        mock_request_valid = MagicMock(spec=Request)
        mock_request_valid.client = MagicMock()
        mock_request_valid.client.host = '192.168.1.1'
        mock_request_valid.headers = {}
        mock_request_valid.url.path = '/.well-known/oauth-authorization-server'

        allowed_valid = check_allowed_ips(mock_request_valid, ip_allowlist._ALLOWED_IPS_NETWORKS)
        self.assertTrue(allowed_valid, "Request from 192.168.1.1 should be allowed")
