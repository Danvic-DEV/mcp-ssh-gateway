import os as _os, sys as _sys
_root = _os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))
for _p in (_root, _os.path.join(_root, "src")):
    if _p not in _sys.path:
        _sys.path.insert(0, _p)
import os
import unittest


class TestFR012AllowedListEnvVar(unittest.TestCase):
    """FR-012 outcome: `env.example` and `README.md` describe the `ALLOWED_IPS` environment variable."""

    def test_allowed_ips_in_both_files(self) -> None:
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        env_example_path = os.path.join(repo_root, "env.example")
        readme_path = os.path.join(repo_root, "README.md")

        with open(env_example_path, encoding="utf-8") as f:
            env_content = f.read()
        self.assertIn("ALLOWED_IPS", env_content)

        with open(readme_path, encoding="utf-8") as f:
            readme_content = f.read()
        self.assertIn("ALLOWED_IPS", readme_content)


if __name__ == "__main__":
    unittest.main()
