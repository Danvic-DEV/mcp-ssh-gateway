import os
import sys
import unittest
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from starlette.testclient import TestClient

from ssh_mcp_server import server
from ssh_mcp_server.ip_allowlist import parse_allowed_ips

TOKEN = "t0ken-for-tests"


def call(ip, path="/mcp", headers=None, method="GET"):
    c = TestClient(server.app, client=(ip, 50000))               # no `with`: the app's lifespan (the MCP session manager) may only run once per process
    return c.request(method, path, headers=headers or {})


class Middleware(unittest.TestCase):
    def setUp(self):
        self._p = [mock.patch.object(server, "AUTH_TOKEN", TOKEN)]
        for p in self._p:
            p.start()

    def tearDown(self):
        for p in self._p:
            p.stop()

    def test_unset_allows_every_ip_through_to_the_normal_auth_check(self):
        with mock.patch.object(server, "ALLOWED_NETWORKS", ()):
            self.assertEqual(call("203.0.113.9").status_code, 401)                       # reached bearer auth

    def test_an_allowed_ip_reaches_the_normal_auth_check(self):
        with mock.patch.object(server, "ALLOWED_NETWORKS", parse_allowed_ips("10.0.0.0/24")):
            self.assertEqual(call("10.0.0.5").status_code, 401)                          # not 403: it got as far as the token check
            self.assertNotEqual(call("10.0.0.5", headers={"Authorization": f"Bearer {TOKEN}"}).status_code, 403)

    def test_an_unknown_ip_gets_403_even_with_a_valid_token(self):
        with mock.patch.object(server, "ALLOWED_NETWORKS", parse_allowed_ips("10.0.0.0/24")):
            r = call("203.0.113.9", headers={"Authorization": f"Bearer {TOKEN}"})
            self.assertEqual(r.status_code, 403)
            self.assertNotIn(TOKEN, r.text)
            self.assertNotIn("10.0.0", r.text)                                           # the body does not reveal the allowlist

    def test_no_token_validation_is_attempted_for_an_unknown_ip(self):
        with mock.patch.object(server, "ALLOWED_NETWORKS", parse_allowed_ips("10.0.0.0/24")), \
             mock.patch.object(server, "_is_valid_bearer_header", side_effect=AssertionError("token was checked")):
            self.assertEqual(call("203.0.113.9", headers={"Authorization": f"Bearer {TOKEN}"}).status_code, 403)

    def test_the_public_oauth_and_discovery_paths_are_covered_too(self):
        with mock.patch.object(server, "ALLOWED_NETWORKS", parse_allowed_ips("10.0.0.0/24")):
            for path in ("/.well-known/oauth-authorization-server", "/oauth/token", "/authorize", "/register"):
                self.assertEqual(call("203.0.113.9", path=path).status_code, 403, path)

    def test_a_forwarded_for_header_cannot_get_an_unknown_ip_in(self):
        with mock.patch.object(server, "ALLOWED_NETWORKS", parse_allowed_ips("10.0.0.0/24")):
            r = call("203.0.113.9", headers={"X-Forwarded-For": "10.0.0.5", "X-Real-IP": "10.0.0.5", "Authorization": f"Bearer {TOKEN}"})
            self.assertEqual(r.status_code, 403)

    def test_a_blocked_request_is_logged_with_the_ip(self):
        with mock.patch.object(server, "ALLOWED_NETWORKS", parse_allowed_ips("10.0.0.0/24")):
            with self.assertLogs(level="WARNING") as cm:
                call("203.0.113.9")
            text = "\n".join(cm.output)
            self.assertIn("203.0.113.9", text)

    def test_the_log_does_not_contain_the_token(self):
        with mock.patch.object(server, "ALLOWED_NETWORKS", parse_allowed_ips("10.0.0.0/24")):
            with self.assertLogs(level="WARNING") as cm:
                call("203.0.113.9", headers={"Authorization": f"Bearer {TOKEN}"})
            self.assertNotIn(TOKEN, "\n".join(cm.output))

    def _behind_proxy(self):
        return [mock.patch.object(server, "ALLOWED_NETWORKS", parse_allowed_ips("10.0.0.0/24")),
                mock.patch.object(server, "TRUSTED_PROXY_NETWORKS", parse_allowed_ips("172.16.0.0/12", "TRUSTED_PROXIES"))]

    def test_behind_a_trusted_proxy_the_forwarded_client_is_checked(self):
        a, b = self._behind_proxy()
        with a, b:
            self.assertEqual(call("172.16.0.5", headers={"X-Forwarded-For": "10.0.0.5"}).status_code, 401)             # allowed client: reaches the token check
            self.assertEqual(call("172.16.0.5", headers={"X-Forwarded-For": "203.0.113.9", "Authorization": f"Bearer {TOKEN}"}).status_code, 403)

    def test_a_forged_left_part_of_the_header_does_not_help_behind_a_proxy(self):
        a, b = self._behind_proxy()
        with a, b:
            r = call("172.16.0.5", headers={"X-Forwarded-For": "10.0.0.5, 203.0.113.9", "Authorization": f"Bearer {TOKEN}"})
            self.assertEqual(r.status_code, 403)

    def test_an_untrusted_peer_cannot_use_the_header_even_when_proxies_are_configured(self):
        a, b = self._behind_proxy()
        with a, b:
            self.assertEqual(call("203.0.113.9", headers={"X-Forwarded-For": "10.0.0.5", "Authorization": f"Bearer {TOKEN}"}).status_code, 403)

    def test_the_log_shows_the_real_client_not_the_proxy(self):
        a, b = self._behind_proxy()
        with a, b, self.assertLogs(level="WARNING") as cm:
            call("172.16.0.5", headers={"X-Forwarded-For": "203.0.113.9"})
        self.assertIn("203.0.113.9", " | ".join(cm.output))

    def test_a_garbled_forwarded_header_from_a_proxy_is_refused(self):
        a, b = self._behind_proxy()
        with a, b:
            self.assertEqual(call("172.16.0.5", headers={"X-Forwarded-For": "garbage", "Authorization": f"Bearer {TOKEN}"}).status_code, 403)

    def test_a_bad_trusted_proxies_value_stops_the_server_starting(self):
        import subprocess
        env = dict(os.environ, TRUSTED_PROXIES="172.16.0.999", PYTHONPATH=os.path.join(ROOT, "src"))
        r = subprocess.run([sys.executable, "-c", "from ssh_mcp_server import server"], env=env, capture_output=True, text=True, cwd=ROOT)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("TRUSTED_PROXIES", r.stderr)

    def test_a_bad_allowed_ips_value_stops_the_server_starting(self):
        import subprocess
        env = dict(os.environ, ALLOWED_IPS="10.0.0.256", PYTHONPATH=os.path.join(ROOT, "src"))
        r = subprocess.run([sys.executable, "-c", "from ssh_mcp_server import server"], env=env, capture_output=True, text=True, cwd=ROOT)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("ALLOWED_IPS", r.stderr)


if __name__ == "__main__":
    unittest.main()
