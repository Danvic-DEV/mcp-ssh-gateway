import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import logging
import os
import sys
from io import StringIO
from unittest.mock import patch, MagicMock

# Ensure src/ is on path so we can import the module under test.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


class TestFR005LogContainsNoAuthHeader:
    """FR-005: Every refused request is logged at WARNING level with the client address.
    The log never contains the Authorization header or the token."""

    def test_refused_request_logs_client_address_but_not_auth_header(self):
        # Capture log output from ssh_mcp_server.ip_allowlist logger.
        log_capture = StringIO()
        handler = logging.StreamHandler(log_capture)
        handler.setLevel(logging.WARNING)
        formatter = logging.Formatter("%(levelname)s %(message)s")
        handler.setFormatter(formatter)

        logger = logging.getLogger("ssh_mcp_server.ip_allowlist")
        original_level = logger.level
        logger.addHandler(handler)
        logger.setLevel(logging.WARNING)

        try:
            # Set ALLOWED_IPS so that only 10.0.0.1 is allowed.
            with patch.dict(os.environ, {"ALLOWED_IPS": "10.0.0.1"}):
                from ssh_mcp_server.ip_allowlist import check_allowed_ips

                # Build a fake request object mimicking Starlette's Request.client.host.
                mock_client = MagicMock()
                mock_client.host = "192.168.1.1"
                mock_request = MagicMock()
                mock_request.client = mock_client

                # Send an Authorization header that must NOT appear in the log.
                auth_header_value = "Bearer secret-token-xyz"
                mock_request.headers.get.return_value = auth_header_value

                # The request should be refused because 192.168.1.1 is not allowed.
                result = check_allowed_ips(mock_request, [])
                self.assertFalse(result)

            log_text = log_capture.getvalue()

            # Verify the WARNING-level entry contains the client address.
            self.assertIn("192.168.1.1", log_text)

            # Verify the log does NOT contain Authorization header content.
            self.assertNotIn(auth_header_value, log_text)
            self.assertNotIn("Bearer", log_text)
            self.assertNotIn("secret-token-xyz", log_text)

        finally:
            logger.removeHandler(handler)
            logger.setLevel(original_level)
