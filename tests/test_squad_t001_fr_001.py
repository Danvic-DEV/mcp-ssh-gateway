import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import os
import sys
from unittest import TestCase, main as unittest_main
from httpx import ASGITransport, AsyncClient
from starlette.applications import Starlette

# Ensure the repository root is on the path so we can import ssh_mcp_server.
_repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _repo_root not in sys.path:
    sys.path.insert(0, _repo_root)


class TestFR001Allowlist(TestCase):
    """requirement FR-001"""

    def test_single_ipv4_address(self):
        # Set ALLOWED_IPS to '10.0.0.1' and send a request from 10.0.0.1: expect HTTP 200 (or normal processing).
        # Send a request from 192.168.1.1: expect HTTP 403.
        os.environ["ALLOWED_IPS"] = "10.0.0.1"

        import ssh_mcp_server.ip_allowlist as ip_allowlist_module

        class FakeRequest:
            def __init__(self, host):
                self.client = type("Client", (), {"host": host})()

        # 10.0.0.1 should be allowed
        req_allowed = FakeRequest("10.0.0.1")
        self.assertTrue(
            ip_allowlist_module.check_allowed_ips(req_allowed, ip_allowlist_module._ALLOWED_IPS_NETWORKS),
            "request from 10.0.0.1 should be allowed when ALLOWED_IPS=10.0.0.1",
        )

        # 192.168.1.1 should be refused
        req_denied = FakeRequest("192.168.1.1")
        self.assertFalse(
            ip_allowlist_module.check_allowed_ips(req_denied, ip_allowlist_module._ALLOWED_IPS_NETWORKS),
            "request from 192.168.1.1 should be refused when ALLOWED_IPS=10.0.0.1",
        )

    def test_cidr_and_ipv4_mapped_v6(self):
        # Set ALLOWED_IPS to '10.0.0.0/24, ::ffff:10.0.0.5' and send a request from 10.0.0.5: expect HTTP 200.
        # Send a request from 10.0.1.1: expect HTTP 403.
        os.environ["ALLOWED_IPS"] = "10.0.0.0/24, ::ffff:10.0.0.5"

        import ssh_mcp_server.ip_allowlist as ip_allowlist_module

        class FakeRequest:
            def __init__(self, host):
                self.client = type("Client", (), {"host": host})()

        # 10.0.0.5 should be allowed (both by CIDR and mapped IPv6)
        req_allowed = FakeRequest("10.0.0.5")
        self.assertTrue(
            ip_allowlist_module.check_allowed_ips(req_allowed, ip_allowlist_module._ALLOWED_IPS_NETWORKS),
            "request from 10.0.0.5 should be allowed when ALLOWED_IPS=10.0.0.0/24,::ffff:10.0.0.5",
        )

        # 10.0.1.1 should be refused
        req_denied = FakeRequest("10.0.1.1")
        self.assertFalse(
            ip_allowlist_module.check_allowed_ips(req_denied, ip_allowlist_module._ALLOWED_IPS_NETWORKS),
            "request from 10.0.1.1 should be refused when ALLOWED_IPS=10.0.0.0/24,::ffff:10.0.0.5",
        )


if __name__ == "__main__":
    unittest_main()
