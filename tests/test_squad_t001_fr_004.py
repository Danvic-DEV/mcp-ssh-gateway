import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import unittest
from unittest.mock import MagicMock, patch
from starlette.requests import Request
from ssh_mcp_server.server import IPAllowlistMiddleware


class TestFR004(unittest.TestCase):
    """Requirement FR-004: The 403 response does not reveal the allowlist or why access was denied."""

    async def test_forbidden_response_is_generic(self):
        middleware = IPAllowlistMiddleware(MagicMock())
        mock_request = MagicMock(spec=Request)
        mock_request.client.host = "192.168.1.1"

        with patch("ssh_mcp_server.server.check_allowed_ips", return_value=False):
            response = await middleware.dispatch(mock_request, MagicMock())

        self.assertEqual(response.status_code, 403)

        body_str = response.body.decode("utf-8")
        self.assertIn("Forbidden", body_str)

        self.assertNotIn("ALLOWED_IPS", body_str)
        self.assertNotIn("192.168.1.1", body_str)
        self.assertNotIn("CIDR", body_str)
        self.assertNotIn("allowlist", body_str.lower())


if __name__ == "__main__":
    unittest.main()
