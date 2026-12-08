import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import unittest
from unittest.mock import MagicMock
from ssh_mcp_server.ip_allowlist import check_allowed_ips

class TestIPAllowlistFR002(unittest.TestCase):
    def test_allowed_ips_unset_allows_all(self):
        """
        Requirement FR-002: If ALLOWED_IPS is unset, empty or blank, 
        there is no restriction and every client is allowed.
        """
        # Mock request with an arbitrary IP address
        mock_request = MagicMock()
        mock_request.client.host = "1.2.3.4"

        # Case 1: allowed_networks is empty (simulating unset, empty, or blank ALLOWED_IPS)
        allowed_networks_empty = []
        self.assertTrue(
            check_allowed_ips(mock_request, allowed_networks_empty),
            "Request should be allowed when ALLOWED_IPS is empty/unset"
        )

        # Case 2: Verify that a restrictive list would actually refuse the same request
        import ipaddress
        # Only allow 192.168.1.0/24
        allowed_networks_restrictive = [ipaddress.ip_network("192.168.1.0/24")]
        self.assertFalse(
            check_allowed_ips(mock_request, allowed_networks_restrictive),
            "Request should be refused when ALLOWED_IPS is set to a restrictive list"
        )
