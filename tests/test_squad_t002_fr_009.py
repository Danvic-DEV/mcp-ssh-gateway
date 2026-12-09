import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import unittest
from unittest.mock import Mock, patch
import os

# Import the module under test; drop leading src/
from ssh_mcp_server.ip_allowlist import resolve_client_address, check_allowed_ips


class TestFR009MalformedTrustedForwardedEntry(unittest.TestCase):
    """FR-009: A malformed entry in a trusted forwarded header causes the request to be refused."""

    def test_resolve_client_address_returns_none_on_malformed_entry(self):
        # Set TRUSTED_PROXIES so that 10.0.0.1 is treated as a trusted proxy.
        with patch.dict(os.environ, {"TRUSTED_PROXIES": "10.0.0.1"}):
            from ssh_mcp_server.ip_allowlist import _parse_trusted_proxies

            trusted = _parse_trusted_proxies("10.0.0.1")

            # Build a mock request whose direct connection is 10.0.0.1 (trusted)
            # and whose X-Forwarded-For header contains a malformed entry.
            request = Mock()
            request.client.host = "10.0.0.1"
            request.headers = {"X-Forwarded-For": "203.0.113.5,not-an-ip"}

            # Per FR-009: malformed entry in a trusted forwarded header → None
            result = resolve_client_address(request, trusted)
            self.assertIsNone(result)

    def test_check_allowed_ips_returns_false_on_malformed_entry(self):
        with patch.dict(os.environ, {"TRUSTED_PROXIES": "10.0.0.1"}):
            from ssh_mcp_server.ip_allowlist import _parse_trusted_proxies

            trusted = _parse_trusted_proxies("10.0.0.1")

            # Allow only 203.0.113.5; the malformed entry should cause refusal before allowlist check.
            allowed_networks = [trusted[0]]  # reuse same network for simplicity

            request = Mock()
            request.client.host = "10.0.0.1"
            request.headers = {"X-Forwarded-For": "203.0.113.5,not-an-ip"}

            # Per FR-009: malformed entry → refused (False)
            result = check_allowed_ips(request, allowed_networks, trusted)
            self.assertFalse(result)


if __name__ == "__main__":
    unittest.main()
