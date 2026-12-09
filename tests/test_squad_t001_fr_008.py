import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import os
import unittest
from ssh_mcp_server import ip_allowlist

class TestFR008(unittest.TestCase):
    """Requirement FR-008: Invalid ALLOWED_IPS entry causes startup failure."""

    def test_invalid_allowed_ips_entry_raises_value_error(self) -> None:
        """
        FR-008: An entry in ALLOWED_IPS that is not an IP address or CIDR range 
        makes the gateway refuse to start (raises ValueError during parsing).
        """
        # The requirement specifies ALLOWED_IPS='10.0.0.1,not-an-ip'
        invalid_input = "10.0.0.1,not-an-ip"
        
        # We test the internal parsing function used at module import time
        # to verify it raises the expected error with identifying text.
        with self.assertRaises(ValueError) as cm:
            ip_allowlist._parse_allowed_ips(invalid_input)
        
        error_msg = str(cm.exception)
        self.assertIn("ALLOWED_IPS", error_msg)
        self.assertIn("not-an-ip", error_msg)

if __name__ == "__main__":
    unittest.main()
