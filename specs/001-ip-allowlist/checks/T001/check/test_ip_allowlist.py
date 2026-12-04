import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from ssh_mcp_server.ip_allowlist import client_ip_from, ip_allowed, parse_allowed_ips


class Parsing(unittest.TestCase):
    def test_unset_empty_and_blank_mean_no_restriction(self):
        for v in (None, "", "   ", " , ,"):
            self.assertEqual(tuple(parse_allowed_ips(v)), (), v)

    def test_single_addresses_and_ranges(self):
        nets = parse_allowed_ips("10.0.0.5, 192.168.1.0/24 ,fd00::/8, ::1")
        self.assertEqual(len(nets), 4)

    def test_trailing_comma_and_spaces_are_fine(self):
        self.assertEqual(len(parse_allowed_ips("10.0.0.5,")), 1)
        self.assertEqual(len(parse_allowed_ips(" 10.0.0.5 , 10.0.0.6 ")), 2)

    def test_an_invalid_entry_raises_and_never_means_allow_all(self):
        for bad in ("10.0.0.256", "not-an-ip", "10.0.0.0/33", "10.0.0.5,oops", "10.0.0.0/24/8"):
            with self.assertRaises(ValueError, msg=bad):
                parse_allowed_ips(bad)


class Matching(unittest.TestCase):
    def test_no_networks_allows_everyone(self):
        self.assertTrue(ip_allowed("203.0.113.9", ()))
        self.assertTrue(ip_allowed(None, ()))

    def test_exact_address(self):
        nets = parse_allowed_ips("10.0.0.5")
        self.assertTrue(ip_allowed("10.0.0.5", nets))
        self.assertFalse(ip_allowed("10.0.0.6", nets))

    def test_cidr_range_edges(self):
        nets = parse_allowed_ips("192.168.1.0/24")
        self.assertTrue(ip_allowed("192.168.1.0", nets))
        self.assertTrue(ip_allowed("192.168.1.255", nets))
        self.assertFalse(ip_allowed("192.168.2.0", nets))
        self.assertFalse(ip_allowed("192.168.0.255", nets))

    def test_any_of_several(self):
        nets = parse_allowed_ips("10.0.0.5, 172.16.0.0/12")
        self.assertTrue(ip_allowed("172.31.255.255", nets))
        self.assertFalse(ip_allowed("172.32.0.1", nets))

    def test_ipv6(self):
        nets = parse_allowed_ips("fd00::/8, ::1")
        self.assertTrue(ip_allowed("fd12:3456::1", nets))
        self.assertTrue(ip_allowed("::1", nets))
        self.assertFalse(ip_allowed("2001:db8::1", nets))

    def test_an_ipv4_client_seen_as_a_mapped_ipv6_address_matches_the_ipv4_range(self):
        nets = parse_allowed_ips("10.0.0.0/24")
        self.assertTrue(ip_allowed("::ffff:10.0.0.5", nets))
        self.assertFalse(ip_allowed("::ffff:10.0.1.5", nets))

    def test_a_missing_or_unparseable_client_ip_is_refused_when_restricted(self):
        nets = parse_allowed_ips("10.0.0.0/24")
        for v in (None, "", "testclient", "10.0.0.5 evil", "10.0.0"):
            self.assertFalse(ip_allowed(v, nets), repr(v))

    def test_a_range_of_the_other_family_never_matches(self):
        self.assertFalse(ip_allowed("10.0.0.5", parse_allowed_ips("fd00::/8")))
        self.assertFalse(ip_allowed("fd00::5", parse_allowed_ips("10.0.0.0/8")))


class Naming(unittest.TestCase):
    def test_the_error_names_the_setting_it_was_given(self):
        with self.assertRaises(ValueError) as cm:
            parse_allowed_ips("nope", "TRUSTED_PROXIES")
        self.assertIn("TRUSTED_PROXIES", str(cm.exception))
        self.assertIn("nope", str(cm.exception))
        with self.assertRaises(ValueError) as cm:
            parse_allowed_ips("nope")
        self.assertIn("ALLOWED_IPS", str(cm.exception))


class BehindAProxy(unittest.TestCase):
    PROXIES = parse_allowed_ips("172.16.0.0/12, 10.9.0.1", "TRUSTED_PROXIES")

    def test_with_no_trusted_proxies_the_header_is_never_believed(self):
        self.assertEqual(client_ip_from("203.0.113.9", "10.0.0.5", ()), "203.0.113.9")

    def test_a_peer_that_is_not_a_trusted_proxy_cannot_set_the_header(self):
        self.assertEqual(client_ip_from("203.0.113.9", "10.0.0.5", self.PROXIES), "203.0.113.9")

    def test_a_trusted_proxy_passes_on_the_real_client(self):
        self.assertEqual(client_ip_from("172.16.0.5", "198.51.100.7", self.PROXIES), "198.51.100.7")

    def test_the_rightmost_untrusted_entry_is_used_and_a_forged_left_part_is_ignored(self):
        self.assertEqual(client_ip_from("172.16.0.5", "10.0.0.5, 198.51.100.7", self.PROXIES), "198.51.100.7")

    def test_a_chain_of_trusted_proxies_is_walked_from_the_right(self):
        self.assertEqual(client_ip_from("172.16.0.5", "198.51.100.7, 172.16.0.9, 10.9.0.1", self.PROXIES), "198.51.100.7")

    def test_an_unparseable_forwarded_entry_returns_none_so_the_caller_fails_closed(self):
        self.assertIsNone(client_ip_from("172.16.0.5", "198.51.100.7, not-an-ip", self.PROXIES))
        self.assertFalse(ip_allowed(None, parse_allowed_ips("198.51.100.0/24")))

    def test_a_trusted_proxy_with_no_header_is_just_the_proxy(self):
        self.assertEqual(client_ip_from("172.16.0.5", "", self.PROXIES), "172.16.0.5")
        self.assertEqual(client_ip_from("172.16.0.5", " , ", self.PROXIES), "172.16.0.5")

    def test_when_every_entry_is_a_trusted_proxy_the_leftmost_is_returned(self):
        self.assertEqual(client_ip_from("172.16.0.5", "172.16.0.8, 172.16.0.9", self.PROXIES), "172.16.0.8")

    def test_a_missing_direct_address_is_passed_through(self):
        self.assertIsNone(client_ip_from(None, "198.51.100.7", self.PROXIES))


if __name__ == "__main__":
    unittest.main()
