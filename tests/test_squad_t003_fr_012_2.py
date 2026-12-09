import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import unittest

class TestRequirementFR012(unittest.TestCase):
    def test_trusted_proxies_example_exists(self):
        """Requirement FR-012: env.example contains a commented example for TRUSTED_PROXIES with description."""
        with open('env.example', 'r') as f:
            content = f.read()
        
        expected_substring = "TRUSTED_PROXIES=198.51.100.0/24"
        expected_description = "trusted reverse-proxy networks for X-Forwarded-For"
        
        # Check if there is a line containing both the variable example and the description
        lines = content.splitlines()
        found = any(expected_substring in line and expected_description in line for line in lines)
        
        self.assertTrue(found, "env.example should contain a commented example for TRUSTED_PROXIES with its description.")
