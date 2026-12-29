import unittest
from ipman.core import subnet, converter, network, ipv6


class SubnetTests(unittest.TestCase):
    def test_normal(self):
        r = subnet.calculate("192.168.10.45/27")
        self.assertEqual((r["network"], r["broadcast"], r["host_min"], r["host_max"]),
                         ("192.168.10.32", "192.168.10.63", "192.168.10.33", "192.168.10.62"))
        self.assertEqual((r["netmask"], r["wildcard"], r["usable_hosts"]), ("255.255.255.224", "0.0.0.31", 30))
        self.assertEqual(r, subnet.calculate("192.168.10.45/255.255.255.224"))

    def test_edges(self):
        for cidr, count, first, last in [
            ("0.0.0.0/0", 2**32-2, "0.0.0.1", "255.255.255.254"),
            ("192.0.2.0/31", 2, "192.0.2.0", "192.0.2.1"),
            ("255.255.255.255/32", 1, "255.255.255.255", "255.255.255.255"),
            ("::/0", 2**128-1, "::1", "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff"),
            ("2001:db8::/127", 2, "2001:db8::", "2001:db8::1"),
            ("::1/128", 1, "::1", "::1"),
        ]:
            with self.subTest(cidr=cidr):
                r = subnet.calculate(cidr)
                self.assertEqual((r["usable_hosts"],r["host_min"],r["host_max"]), (count,first,last))
                if r["version"] == 6:
                    self.assertIsNone(r["broadcast"])

    def test_pagination(self):
        r = subnet.hosts("2001:db8::/64", offset=2**64-3, limit=3)
        self.assertEqual(len(r["addresses"]), 2)
        self.assertIsNone(r["next_offset"])
        self.assertEqual(subnet.hosts("192.0.2.0/30", limit=1)["next_offset"], 1)
        self.assertEqual(subnet.hosts("192.0.2.0/30", all_addresses=True)["addresses"][0], "192.0.2.0")
        self.assertEqual(subnet.hosts("192.0.2.0/30", offset=99)["addresses"], [])

    def test_invalid(self):
        for value in ("192.0.2.999/24", "192.0.2.0/33", "fe80::1%eth0/64", "192.0.2.0/255.0.255.0"):
            with self.assertRaises(ValueError):
                subnet.calculate(value)
        for kwargs in ({"offset": -1}, {"limit": 0}, {"limit": 4097}):
            with self.assertRaises(ValueError):
                subnet.hosts("::/0", **kwargs)


class ConverterTests(unittest.TestCase):
    def test_ipv4_roundtrip(self):
        r = converter.convert("192.168.1.1")
        self.assertEqual(r["hexadecimal"], "0xC0A80101")
        self.assertEqual(r["decimal"], 3232235777)
        for value, source in [(r["hexadecimal"],"auto"), (str(r["decimal"]),"auto"), (r["binary"],"binary")]:
            self.assertEqual(converter.convert(value, source=source)["ip"], r["ip"])

    def test_ipv6_roundtrip(self):
        r = converter.convert("2001:db8::dead:beef")
        self.assertEqual(converter.convert(r["hexadecimal"])["ip"], r["ip"])
        self.assertEqual(converter.convert(r["binary"], source="binary")["ip"], r["ip"])
        self.assertEqual(converter.convert("1", family="6")["ip"], "::1")
        self.assertEqual(converter.convert("0x00000000000000000000000000000001")["ip"], "::1")
        self.assertEqual(converter.convert(str(2**128-1))["ip"], "ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff")

    def test_invalid(self):
        for value, family in [("0x100000000","4"), (str(2**128),"auto"), ("-1","auto"), ("0xz","auto")]:
            with self.assertRaises(ValueError):
                converter.convert(value, family=family)


class NetworkTests(unittest.TestCase):
    def test_membership_overlap(self):
        self.assertTrue(network.contains("192.0.2.0/24", "192.0.2.128/25")["contains"])
        self.assertFalse(network.contains("192.0.2.0/24", "::1")["contains"])
        self.assertEqual(network.overlap("192.0.2.0/24", "192.0.2.128/25")["intersection"], "192.0.2.128/25")
        self.assertFalse(network.overlap("192.0.2.0/24", "2001:db8::/64")["overlap"])

    def test_split(self):
        self.assertEqual(network.split("192.0.2.0/24",26)["subnets"],
                         ["192.0.2.0/26","192.0.2.64/26","192.0.2.128/26","192.0.2.192/26"])
        self.assertEqual(network.split("::/0",128,offset=2**128-1,limit=1)["subnets"],
                         ["ffff:ffff:ffff:ffff:ffff:ffff:ffff:ffff/128"])
        with self.assertRaises(ValueError):
            network.split("192.0.2.0/24", 23)

    def test_range_aggregate(self):
        self.assertEqual(network.ip_range("192.0.2.32","192.0.2.63")["subnets"], ["192.0.2.32/27"])
        self.assertEqual(network.ip_range("192.0.2.1","192.0.2.6")["subnets"],
                         ["192.0.2.1/32","192.0.2.2/31","192.0.2.4/31","192.0.2.6/32"])
        self.assertEqual(network.aggregate(["192.0.2.0/25","192.0.2.128/25","::1/128"])["subnets"],
                         ["192.0.2.0/24","::1/128"])
        with self.assertRaises(ValueError):
            network.ip_range("192.0.2.2", "192.0.2.1")

    def test_classify(self):
        self.assertTrue(ipv6.classify("100.64.1.1")["cgnat_shared"])
        self.assertFalse(ipv6.classify("100.128.1.1")["cgnat_shared"])
        self.assertTrue(ipv6.classify("172.16.0.1")["rfc1918_private"])
        self.assertTrue(ipv6.classify("fd00::1")["ipv6_unique_local"])
