import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import unittest
from unittest.mock import MagicMock
import logging
from io import StringIO
from ssh_mcp_server.ip_allowlist import check_allowed_ips, get_client_address, _parse_allowed_ips

class TestIPAllowlistLogging(unittest.TestCase):
    def test_fr_011_logs_direct_connection_address_not_proxy(self):
        """
        Requirement FR-011: The address written to the log (FR-005) is the client 
        address as decided by FR-006 and FR-007, not the proxy's.
        """
        # Setup: ALLOWED_IPS='192.168.0.0/16'
        allowed_networks = _parse_allowed_ips('192.168.0.0/16')
        
        # Mock request: Direct connection from 10.0.0.1, Proxy header X-Forwarded-For: 192.168.1.1
        mock_request = MagicMock()
        mock_request.client.host = '10.0.0.1'
        mock_request.headers = {'X-Forwarded-For': '192.168.1.1'}
        
        # Capture logs from the ip_allowlist logger
        logger = logging.getLogger('ssh_mcp_server.ip_allowlist')
        log_stream = StringIO()
        handler = logging.StreamHandler(log_stream)
        logger.addHandler(handler)
        logger.setLevel(logging.WARNING)
        
        try:
            # Execute check
            result = check_allowed_ips(mock_request, allowed_networks)
            
            # Verify request was refused (10.0.0.1 is not in 192.168.0.0/16)
            self.assertFalse(result)
            
            # Verify the logged address matches get_client_address() (FR-006)
            # and does NOT contain the proxy address from X-Forwarded-For
            expected_addr = get_client_address(mock_request)
            self.assertEqual(expected_addr, '10.0.0.1')
            
            log_output = log_stream.getvalue()
            self.assertIn(expected_addr, log_output)
            self.assertNotIn('192.168.1.1', log_output)
            
        finally:
            logger.removeHandler(handler)
