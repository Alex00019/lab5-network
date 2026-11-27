import unittest
from ipaddress import IPv4Network

import audit
import netcalc


class TestNetkit(unittest.TestCase):
    def test_slash24(self):
        info = netcalc.subnet_info("192.168.10.35/24")
        self.assertEqual(info["Адрес сети"], "192.168.10.0")
        self.assertEqual(info["Broadcast"], "192.168.10.255")
        self.assertEqual(info["Количество узлов"], 254)

    def test_slash30(self):
        self.assertEqual(netcalc.subnet_info("10.0.0.5/30")["Количество узлов"], 2)

    def test_slash32(self):
        self.assertEqual(netcalc.subnet_info("8.8.8.8/32")["Количество узлов"], 0)

    def test_link_local(self):
        self.assertEqual(netcalc.subnet_info("169.254.1.5/16")["Тип адреса"], "link-local")

    def test_public(self):
        self.assertEqual(netcalc.subnet_info("8.8.8.8/32")["Тип адреса"], "публичный")

    def test_parse_formats(self):
        self.assertEqual(netcalc.parse_cidr("10.0.0.5/26"),
                         netcalc.parse_cidr(" 10.0.0.5  255.255.255.192 "))

    def test_parse_invalid(self):
        with self.assertRaises(ValueError):
            netcalc.parse_cidr("192.168.1.300/24")

    def test_growth(self):
        self.assertEqual(netcalc.with_growth(60, 10), 66)

    def test_vlsm_order_and_plan(self):
        deps = {"B": 50, "A": 100, "C": 10}
        plan = netcalc.vlsm("10.0.0.0/24", deps)
        self.assertEqual([p["subnet"].prefixlen for p in plan], [25, 26, 28])
        self.assertEqual(str(plan[0]["subnet"]), "10.0.0.0/25")
        self.assertEqual(netcalc.check_plan("10.0.0.0/24", plan), [])

    def test_overlap(self):
        plan = netcalc.vlsm("10.0.0.0/24", {"A": 100, "B": 50})
        plan[1]["subnet"] = IPv4Network("10.0.0.64/26")
        self.assertTrue(netcalc.check_plan("10.0.0.0/24", plan))

    def test_not_enough_addresses(self):
        with self.assertRaises(netcalc.CapacityError):
            netcalc.vlsm("10.0.0.0/26", {"A": 50, "B": 30})

    def test_min_base_prefix(self):
        self.assertEqual(netcalc.min_base_prefix("10.0.0.0/26", {"A": 50, "B": 30}),
                         IPv4Network("10.0.0.0/25"))

    def test_audit(self):
        plan = {"A": IPv4Network("10.0.0.0/24")}
        rows = [dict(hostname=f"pc{i}", department="A", ip=ip, gateway="10.0.0.1")
                for i, ip in enumerate(("10.0.0.2", "10.0.0.2", "10.0.0.255"))]
        self.assertEqual([code for _, code, _ in audit.audit(plan, rows)], ["E5", "E4"])
