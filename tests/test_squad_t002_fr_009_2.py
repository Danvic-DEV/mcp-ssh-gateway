import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import unittest
from unittest.mock import MagicMock
import ipaddress
from ssh_mcp_server.ip_allowlist import check_allowed_ips

class TestFR009(unittest.TestCase):
    """Requirement FR-009: When a restriction is in force and the client address cannot be read as an IP, the request is refused."""

    def test_refuse_unparseable_ip(self) -> None:
        """
        Verify that check_allowed_ips returns False when ALLOWED_IPS is configured
        but the client address is unparseable.
        """
        # Set up a restriction (non-empty allowlist)
        allowed_networks = [ipaddress.ip_network("10.0.0.0/8")]
        
        # Mock request where client.host is an invalid IP string
        request = MagicMock()
        request.client = MagicMock()
        request.client.host = "invalid"
        
        # The function should return False (refused) as per FR-009
        result = check_allowed_ips(request, allowed_networks)
        self.assertFalse(result)
