import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import unittest
import os
from importlib import reload

class TestFR008(unittest.TestCase):
    def test_invalid_allowed_ips_raises_value_error(self):
        """FR-008: An invalid entry in ALLOWED_IPS causes the gateway to refuse to start with an error naming the setting and the bad entry."""
        # Set the environment variable to an invalid value
        os.environ["ALLOWED_IPS"] = "10.0.0.1,not-an-ip"
        
        # Since the module parses environment variables at the top level during import,
        # we use reload to trigger the parsing logic again with the new environment variable.
        try:
            from ssh_mcp_server import ip_allowlist
            reload(ip_allowlist)
        except ValueError as e:
            error_msg = str(e)
            self.assertIn("ALLOWED_IPS", error_msg)
            self.assertIn("not-an-ip", error_msg)
        except Exception as e:
            self.fail(f"Expected ValueError, but got {type(e).__name__}: {e}")
        else:
            self.fail("ValueError was not raised for invalid ALLOWED_IPS entry")
