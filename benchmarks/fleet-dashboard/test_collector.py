"""Unit tests mock all LAN, capture, and manufacturer operations."""

import json
import ipaddress
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from time import monotonic, sleep
import unittest
from unittest.mock import Mock, patch

from collector import Collector, HOST_COUNT, SUBNETS, handler_for, manufacturer, parse_ping, ping_command, scoped_ip, vendor_prefix


class CollectorTests(unittest.TestCase):
    def test_only_the_shared_navigation_assets_are_exposed(self):
        handler = object.__new__(handler_for(Collector(None, False, None)))
        handler.check_local = Mock(return_value=True)
        handler.write = Mock()
        handler.json = Mock()
        for asset in ("/assets/site-ui.css", "/assets/site-ui.js"):
            with self.subTest(asset=asset):
                handler.path = asset
                handler.do_GET()
                status, mime, content = handler.write.call_args.args
                self.assertEqual(status, 200)
                self.assertIn("css" if asset.endswith(".css") else "javascript", mime)
                self.assertTrue(content)
        handler.write.reset_mock()
        for asset in ("/assets/benchmark-data.json", "/assets/../index.html", "/../index.html", "/assets/site-ui.css/extra"):
            with self.subTest(asset=asset):
                handler.path = asset
                handler.do_GET()
                self.assertEqual(handler.json.call_args.args[0], 404)
        handler.write.assert_not_called()

    def test_require_scoped_discovered_distinct_targets(self):
        for invalid in ("example.com", "127.0.0.1", "192.168.4.1", "192.168.0.0", "192.168.3.255", None):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                scoped_ip(invalid)
        collector = Collector(None, False, None)
        collector.update("192.168.0.1", (True, 1.4, 0))
        collector.update("192.168.1.1", (False, None, 100))
        self.assertEqual(collector.targets(["192.168.0.1"]), ["192.168.0.1"])
        for invalid in (["192.168.1.1"], ["192.168.0.2"], ["192.168.0.1", "192.168.0.1"]):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                collector.targets(invalid)

    def test_four_subnet_operational_boundaries(self):
        self.assertEqual(len(SUBNETS), 4)
        self.assertEqual(HOST_COUNT, 1016)
        for subnet in range(4):
            for boundary in (0, 255):
                with self.subTest(subnet=subnet, boundary=boundary), self.assertRaises(ValueError):
                    scoped_ip(f"192.168.{subnet}.{boundary}")
            self.assertEqual(scoped_ip(f"192.168.{subnet}.1"), f"192.168.{subnet}.1")
            self.assertEqual(scoped_ip(f"192.168.{subnet}.254"), f"192.168.{subnet}.254")

    def test_latency_parser_and_platform_arguments(self):
        text = "Reply from 192.168.0.1: bytes=32 time<1ms\nReply from 192.168.0.1: time=7.5 ms\n"
        self.assertEqual(parse_ping(text, 4, True), (True, 4.0, 50.0))
        self.assertEqual(parse_ping("", 4, False), (False, None, 100.0))
        self.assertEqual(parse_ping("", 4, True), (True, None, None))
        self.assertEqual(ping_command("192.168.0.1", 4, "Windows"), ["ping", "-n", "4", "-w", "500", "192.168.0.1"])
        self.assertEqual(ping_command("192.168.0.1", 4, "Linux")[-2:], ["1", "192.168.0.1"])

    def test_history_and_unknown_vendor_remain_local(self):
        with TemporaryDirectory() as directory:
            state = Path(directory) / "inventory.json"
            collector = Collector(state, False, None)
            for _ in range(171):
                collector.update("192.168.0.12", (True, 2.0, 0.0), "02:00:00:00:00:01")
            collector.save()
            result = json.loads(state.read_text())
            self.assertEqual(len(result["devices"][0]["history"]), 168)
            self.assertEqual(result["devices"][0]["vendor"], "Unknown")
            self.assertEqual(Collector(state, False, None).snapshot()[0]["ip"], "192.168.0.12")
            self.assertIsNone(vendor_prefix("02:00:00:00:00:01"))
            self.assertIsNone(vendor_prefix("01:12:24:33:44:55"))
            self.assertEqual(vendor_prefix("00:1A:2B:33:44:55"), "001A2B")
            with self.assertRaises(ValueError):
                collector.lookup_vendors(["192.168.0.12"], lambda _: None)

    def test_port_inventory_full_range_with_mock_connector(self):
        collector = Collector(None, False, None)
        with patch("collector.open_port", lambda _, port: port in (1, 443, 65535)):
            [result] = collector.inventory_ports(["192.168.0.1"], lambda _: None)
        self.assertEqual(result["open"], [1, 443, 65535])
        self.assertEqual(result["tested"], 65535)
        self.assertTrue(result["complete"])

    def test_device_gets_its_own_time_budget(self):
        collector = Collector(None, False, None)
        with (patch("collector.monotonic", side_effect=(0, 1201, 1201, 1202, 2402)),
              patch("collector.PORT_CHUNK", 2),
              patch("collector.open_port", lambda _, port: port == 2)):
            first, second = collector.inventory_ports(["192.168.0.1", "192.168.1.1"], lambda _: None)
        self.assertEqual((first["tested"], first["complete"]), (0, False))
        self.assertEqual((second["tested"], second["complete"], second["open"]), (2, False, [2]))

    def test_capture_requires_explicit_interface(self):
        collector = Collector(None, False, None)
        with patch("collector.capture_headers") as capture:
            with self.assertRaises(ValueError):
                collector.capture(["192.168.0.1"], lambda _: None)
            capture.assert_not_called()

    def test_discovery_queues_vendor_without_waiting_and_deduplicates(self):
        collector = Collector(None, True, None)
        begun = Event()
        release = Event()
        def registered(_prefix):
            begun.set()
            release.wait(2)
            return "Example Manufacturer"
        with (patch("collector.SUBNETS", (ipaddress.ip_network("192.168.0.0/30"),)),
              patch("collector.ping", return_value=(True, 1.0, 0.0)),
              patch("collector.mac_for", side_effect=("00:1A:2B:33:44:55", "00:1A:2B:44:55:66")),
              patch("collector.manufacturer", side_effect=registered) as lookup,
              patch("collector.sleep")):
            result = collector.discover(lambda _: None)
            self.assertEqual([device["vendor"] for device in result], ["Lookup queued", "Lookup queued"])
            self.assertTrue(begun.wait(1))
            collector.queue_vendors()
            release.set()
            deadline = monotonic() + 2
            while collector.vendor_worker and monotonic() < deadline:
                sleep(.005)
            self.assertEqual([device["vendor"] for device in collector.snapshot()], ["Example Manufacturer"] * 2)
            collector.queue_vendors()
            lookup.assert_called_once_with("001A2B")

    def test_vendor_request_only_contains_prefix(self):
        with patch("collector.urlopen") as opener:
            response = opener.return_value.__enter__.return_value
            response.status = 204
            self.assertEqual(manufacturer("001A2B"), "Unknown")
            self.assertEqual(opener.call_args.args[0].full_url, "https://www.macvendorlookup.com/api/v2/001A2B000000")


if __name__ == "__main__":
    unittest.main()
