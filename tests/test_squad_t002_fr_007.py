import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import unittest
import ipaddress
from ssh_mcp_server.ip_allowlist import resolve_client_address


class TestFR007(unittest.TestCase):
    def test_resolve_client_address_trusted_proxies(self):
        """FR-007: Verify client address resolution with TRUSTED_PROXIES.
        
        1. Direct connection in TRUSTED_PROXIES: client is rightmost non-proxy entry.
        2. Direct connection NOT in TRUSTED_PROXIES: client is direct connection.
        """
        trusted_proxies = [ipaddress.IPv4Network("10.0.0.0/24")]
        xff_header = "203.0.113.5, 198.51.100.2"

        # Case 1: Direct connection is trusted (10.0.0.1).
        # Header is '203.0.113.5, 198.51.100.2'. 
        # Rightmost entry is '198.51.100.2', which is NOT in 10.0.0.0/24.
        # Therefore, '198.51.100.2' is the client.
        class RequestTrusted:
            class Client:
                host = "10.0.0.1"
            client = Client()
            headers = {"X-Forwarded-For": xff_header}

        result_trusted = resolve_client_address(RequestTrusted(), trusted_proxies=trusted_proxies)
        self.assertEqual(result_trusted, "198.51.100.2")

        # Case 2: Direct connection is untrusted (192.168.1.1).
        # Header should be ignored. Client is direct connection.
        class RequestUntrusted:
            class Client:
                host = "192.168.1.1"
            client = Client()
            headers = {"X-Forwarded-For": xff_header}

        result_untrusted = resolve_client_address(RequestUntrusted(), trusted_proxies=trusted_proxies)
        self.assertEqual(result_untrusted, "192.168.1.1")
