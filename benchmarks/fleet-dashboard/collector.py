#!/usr/bin/env python3
"""Optional, loopback-only local network inventory for the fixed benchmark CIDR."""

import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import mimetypes
import os
from pathlib import Path
import platform
import re
import secrets
import socket
import subprocess
import threading
from time import monotonic, sleep
from urllib.parse import urlsplit
from urllib.error import HTTPError
from urllib.request import Request, urlopen


NETWORK = ipaddress.ip_network("192.168.0.0/22")
SUBNETS = tuple(NETWORK.subnets(new_prefix=24))
HOST_COUNT = sum(subnet.num_addresses - 2 for subnet in SUBNETS)
HERE = Path(__file__).resolve().parents[2] / "docs/fleet-dashboard"
FRONTEND = {name: HERE / name for name in ("index.html", "dashboard.css", "dashboard.js", "fixture.js")}
FRONTEND.update({f"assets/{name}": HERE.parent / "assets" / name
                 for name in ("site-ui.css", "site-ui.js")})
HOST_LIMIT = 8
HISTORY_LIMIT = 168
PING_WORKERS = 24
PORT_WORKERS = 24
PORT_CHUNK = 256
PORT_TIMEOUT_SECONDS = .18
SCAN_TIME_SECONDS = 1200
MAC = re.compile(r"\b(?:[0-9a-f]{2}[:-]){5}[0-9a-f]{2}\b", re.IGNORECASE)


def scoped_ip(value):
    if not isinstance(value, str):
        raise ValueError("Supply an IPv4 address inside the lab network.")
    try:
        ip = ipaddress.IPv4Address(value)
    except ipaddress.AddressValueError:
        raise ValueError("Supply an IPv4 address inside the lab network.") from None
    if ip not in NETWORK or ip.packed[-1] in (0, 255):
        raise ValueError("Target is outside the lab host range.")
    return str(ip)


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def ping_command(ip, count, system):
    if system == "Windows":
        return ["ping", "-n", str(count), "-w", "500", ip]
    timeout = "500" if system == "Darwin" else "1"
    return ["ping", "-n", "-c", str(count), "-W", timeout, ip]


def parse_ping(output, count, success):
    measurements = [
        float(number.replace(",", ".")) / (2 if operator == "<" else 1)
        for operator, number in re.findall(r"\btime\s*([=<])\s*(\d+(?:[.,]\d+)?)\s*ms", output, re.IGNORECASE)
    ][:count]
    if measurements:
        return True, round(sum(measurements) / len(measurements), 2), round(100 * (1 - len(measurements) / count), 1)
    # Some locale-specific ping output lacks a parseable RTT despite a successful exit.
    return success, None, None if success else 100.0


def ping(ip, count=1):
    try:
        completed = subprocess.run(ping_command(ip, count, platform.system()), capture_output=True, text=True,
                                   timeout=count + 2, errors="replace", env={**os.environ, "LC_ALL": "C"})
    except subprocess.TimeoutExpired:
        return False, None, 100.0
    return parse_ping(completed.stdout, count, completed.returncode == 0)


def mac_for(ip):
    system = platform.system()
    command = (["arp", "-a", ip] if system == "Windows" else
               ["arp", "-an", ip] if system == "Darwin" else ["ip", "neigh", "show", "to", ip])
    try:
        outcome = subprocess.run(command, capture_output=True, text=True, timeout=3, errors="replace")
    except (OSError, subprocess.TimeoutExpired):
        return None
    matching_lines = [line for line in outcome.stdout.splitlines()
                      if re.search(rf"(?<![\d.]){re.escape(ip)}(?![\d.])", line)]
    for line in matching_lines:
        match = MAC.search(line)
        if match:
            return match.group().replace("-", ":").upper()
    return None


def vendor_prefix(mac):
    if not mac or not MAC.fullmatch(mac):
        return None
    raw = mac.replace("-", "").replace(":", "").upper()
    if int(raw[:2], 16) & 3 or raw == "000000000000":
        return None
    return raw[:6]


def manufacturer(prefix):
    external = Request(f"https://www.macvendorlookup.com/api/v2/{prefix}000000",
                       headers={"Accept": "application/json", "User-Agent": "FleetInventory/1.0"})
    try:
        with urlopen(external, timeout=6) as response:
            data = [] if response.status == 204 else json.load(response)
        names = [row.get("company") for row in data if isinstance(row, dict)] if isinstance(data, list) else []
        return next((name for name in names if isinstance(name, str) and name.strip()), "Unknown")
    except HTTPError as error:
        if error.code != 404:
            raise RuntimeError("The manufacturer service rejected the request.") from None
        return "Unknown"


def open_port(ip, port):
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as peer:
            peer.settimeout(PORT_TIMEOUT_SECONDS)
            return peer.connect_ex((ip, port)) == 0
    except (TimeoutError, OSError):
        return False


def capture_headers(ip, interface):
    command = ["tcpdump", "-q", "-n", "-l", "-tttt", "-s", "64", "-c", "20", "-i", interface, "ip and host " + ip]
    with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace") as process:
        try:
            output, errors = process.communicate(timeout=8)
        except subprocess.TimeoutExpired:
            process.terminate()
            try:
                output, errors = process.communicate(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                output, errors = process.communicate()
        if process.returncode not in (0, -15, -9):
            raise RuntimeError("Packet capture is unavailable on the configured interface. " + errors[:200].strip())
    return {"ip": ip, "simulated": False, "lines": output.splitlines()[:20]}


class Collector:
    def __init__(self, state, vendor_enabled, interface):
        self.state_path = state
        self.vendor_enabled = vendor_enabled
        self.interface = interface
        self.state_lock = threading.Lock()
        self.job_lock = threading.Lock()
        self.jobs = {}
        self.devices = {}
        self.vendors = {}
        self.vendor_queue = deque()
        self.vendor_pending = set()
        self.vendor_errors = set()
        self.vendor_worker = False
        if state and state.is_file():
            document = json.loads(state.read_text())
            self.devices = {scoped_ip(device["ip"]): device for device in document["devices"]}
            self.vendors = document.get("vendors", {})

    def snapshot(self):
        with self.state_lock:
            return sorted(self.devices.values(), key=lambda item: ipaddress.IPv4Address(item["ip"]))

    def update(self, ip, measurement, mac=None):
        reachable, latency, loss = measurement
        subnet = int(ip.split(".")[2])
        with self.state_lock:
            previous = self.devices.get(ip, {})
            attributes = {
                "ip": ip, "subnet": subnet, "reachable": reachable,
                "name": f"Discovered host {ip}", "mac": mac or previous.get("mac"), "simulated": False,
                "history": [*previous.get("history", []), {"at": utc_now(), "latencyMs": latency, "lossPct": loss}][-HISTORY_LIMIT:]
            }
            attributes["vendor"] = self.vendor_status(vendor_prefix(attributes["mac"]))
            self.devices[ip] = attributes

    def save(self):
        if not self.state_path:
            return
        with self.state_lock:
            temporary = self.state_path.with_suffix(self.state_path.suffix + ".tmp")
            with os.fdopen(os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as output:
                devices = [{**device, "vendor": self.vendors.get(vendor_prefix(device["mac"]), "Unknown")}
                           for device in self.devices.values()]
                json.dump({"devices": devices, "vendors": self.vendors}, output)
            temporary.replace(self.state_path)

    def targets(self, requested, limit=HOST_LIMIT):
        if not isinstance(requested, list) or not 1 <= len(requested) <= limit:
            raise ValueError(f"Select 1–{limit} reachable devices.")
        ips = list(dict.fromkeys(scoped_ip(value) for value in requested))
        if len(ips) != len(requested):
            raise ValueError("Select each target only once.")
        with self.state_lock:
            if any(not self.devices.get(ip, {}).get("reachable") for ip in ips):
                raise ValueError("Run discovery and select reachable devices from this inventory.")
        return ips

    def discover(self, progress):
        known = {item["ip"] for item in self.snapshot()}
        targets = (str(ip) for subnet in SUBNETS for ip in subnet.hosts())
        with ThreadPoolExecutor(max_workers=PING_WORKERS) as pool:
            for index, (ip, measurement) in enumerate(pool.map(lambda addr: (addr, ping(addr)), targets), 1):
                reachable, _, _ = measurement
                if reachable or ip in known:
                    self.update(ip, measurement, mac_for(ip) if reachable else None)
                if index % 32 == 0:
                    progress(f"Discovery probed {index}/{HOST_COUNT} addresses.")
        self.queue_vendors()
        self.save()
        return self.snapshot()

    def measure(self, ips, progress):
        for index, ip in enumerate(ips, 1):
            progress(f"Measuring packet loss and latency for {index}/{len(ips)} devices.")
            result = ping(ip, 4)
            self.update(ip, result, mac_for(ip) if result[0] else None)
        self.queue_vendors(ips)
        self.save()
        return self.snapshot()

    def refresh_known(self, progress):
        ips = [device["ip"] for device in self.snapshot()]
        with ThreadPoolExecutor(max_workers=PING_WORKERS) as pool:
            for index, (ip, result) in enumerate(pool.map(lambda addr: (addr, ping(addr, 4)), ips), 1):
                self.update(ip, result, mac_for(ip) if result[0] else None)
                if index % 32 == 0:
                    progress(f"Refreshed {index}/{len(ips)} known devices.")
        self.queue_vendors(ips)
        self.save()
        return self.snapshot()

    def inventory_ports(self, ips, progress):
        results = []
        with ThreadPoolExecutor(max_workers=PORT_WORKERS) as pool:
            for ip in ips:
                deadline = monotonic() + SCAN_TIME_SECONDS
                opened = []
                tested = 0
                while tested < 65535 and monotonic() < deadline:
                    ports = range(tested + 1, min(65535, tested + PORT_CHUNK) + 1)
                    opened.extend(port for port, accepts in zip(ports, pool.map(lambda port: open_port(ip, port), ports)) if accepts)
                    tested += len(ports)
                    progress(f"{ip}: tested {tested:,} of 65,535 TCP ports.")
                results.append({"ip": ip, "open": opened, "tested": tested, "complete": tested == 65535, "range": "1–65535"})
        return results

    def capture(self, ips, progress):
        if not self.interface:
            raise ValueError("The operator has not enabled capture for an interface.")
        ip = ips[0]
        progress(f"Collecting packet headers for {ip}, up to eight seconds.")
        return capture_headers(ip, self.interface)

    def vendor_status(self, prefix):
        if prefix in self.vendor_pending:
            return "Lookup queued"
        if prefix in self.vendor_errors:
            return "Lookup unavailable"
        return self.vendors.get(prefix, "Unknown")

    def queue_vendors(self, ips=None, *, retry=False):
        if not self.vendor_enabled:
            return
        start_worker = False
        with self.state_lock:
            devices = self.devices.values() if ips is None else (self.devices[ip] for ip in ips)
            prefixes = {prefix for device in devices if device["reachable"] and (prefix := vendor_prefix(device["mac"]))}
            for prefix in sorted(prefixes.difference(self.vendors, self.vendor_pending)):
                if not retry and prefix in self.vendor_errors:
                    continue
                self.vendor_pending.add(prefix)
                self.vendor_queue.append(prefix)
            for ip, device in self.devices.items():
                self.devices[ip] = {**device, "vendor": self.vendor_status(vendor_prefix(device["mac"]))}
            if self.vendor_queue and not self.vendor_worker:
                start_worker = self.vendor_worker = True
        if start_worker:
            threading.Thread(target=self.drain_vendor_queue, daemon=True).start()

    def drain_vendor_queue(self):
        while True:
            with self.state_lock:
                if not self.vendor_queue:
                    self.vendor_worker = False
                    return
                prefix = self.vendor_queue.popleft()
            try:
                name = manufacturer(prefix)
            except (OSError, ValueError, RuntimeError):
                name = None
            with self.state_lock:
                self.vendor_pending.remove(prefix)
                if name is None:
                    self.vendor_errors.add(prefix)
                else:
                    self.vendors[prefix] = name
                    self.vendor_errors.discard(prefix)
                for ip, device in self.devices.items():
                    if vendor_prefix(device["mac"]) == prefix:
                        self.devices[ip] = {**device, "vendor": self.vendor_status(prefix)}
            try:
                self.save()
            except OSError:
                # The current lookup and remaining queue are still usable in memory.
                pass
            sleep(1)

    def lookup_vendors(self, ips, progress):
        if not self.vendor_enabled:
            raise ValueError("The operator has not opted into public vendor lookup.")
        progress("Queuing eligible manufacturer prefixes.")
        self.queue_vendors(ips, retry=True)
        return self.snapshot()

    def launch(self, operation, body, *, background=False):
        method = {
            "ping": self.measure, "ports": self.inventory_ports,
            "capture": self.capture, "vendors": self.lookup_vendors
        }.get(operation)
        if operation == "discover":
            function = self.discover
        elif operation == "refresh-known" and background:
            function = self.refresh_known
        elif method:
            ips = self.targets(body.get("ips"), 1 if operation == "capture" else HOST_LIMIT)
            function = lambda progress: method(ips, progress)
        else:
            raise ValueError("Unknown inventory operation.")
        with self.job_lock:
            if any(not job["done"] for job in self.jobs.values()):
                raise ValueError("An inventory operation is already running.")
            if len(self.jobs) >= 16:
                del self.jobs[next(iter(self.jobs))]
            job_id = secrets.token_hex(8)
            self.jobs[job_id] = {"done": False, "progress": "Starting…"}

        def update(**fields):
            with self.job_lock:
                self.jobs[job_id].update(fields)

        def run():
            try:
                update(done=True, value=function(lambda text: update(progress=text)))
            except Exception as error:
                update(done=True, error=str(error))

        threading.Thread(target=run, daemon=True).start()
        return job_id

    def job(self, job_id):
        with self.job_lock:
            return dict(self.jobs[job_id]) if job_id in self.jobs else None


def handler_for(collector):
    class Handler(BaseHTTPRequestHandler):
        def write(self, status, mime, content):
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(content)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Content-Security-Policy",
                             "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(content)

        def json(self, status, content):
            self.write(status, "application/json; charset=utf-8", json.dumps(content).encode())

        def check_local(self):
            expected = f"127.0.0.1:{self.server.server_port}"
            if self.headers.get("Host") != expected or self.headers.get("Origin") not in (None, f"http://{expected}"):
                self.json(403, {"error": "Open this collector at its exact loopback URL."})
                return False
            return True

        def do_GET(self):
            if not self.check_local():
                return
            path = urlsplit(self.path).path.lstrip("/") or "index.html"
            if path in FRONTEND and FRONTEND[path].is_file():
                self.write(200, mimetypes.guess_type(path)[0] or "application/octet-stream", FRONTEND[path].read_bytes())
            elif path == "api/devices":
                self.json(200, collector.snapshot())
            elif path == "api/config":
                self.json(200, {"network": str(NETWORK), "vendorEnabled": collector.vendor_enabled,
                                "captureEnabled": bool(collector.interface)})
            elif path.startswith("api/jobs/") and (result := collector.job(path.removeprefix("api/jobs/"))) is not None:
                self.json(200, result)
            else:
                self.json(404, {"error": "The requested endpoint was not found."})

        def do_POST(self):
            if not self.check_local():
                return
            path = urlsplit(self.path).path
            if not path.startswith("/api/") or self.headers.get_content_type() != "application/json":
                self.json(415, {"error": "Use the local JSON API."})
                return
            try:
                length = int(self.headers.get("Content-Length", 0))
                if not 1 <= length <= 4096:
                    raise ValueError("The request JSON must be at most 4 KiB.")
                body = json.loads(self.rfile.read(length))
                if not isinstance(body, dict):
                    raise ValueError("The request must be a JSON object.")
                job_id = collector.launch(path.removeprefix("/api/"), body)
            except (ValueError, TypeError) as error:
                self.json(400, {"error": str(error)})
                return
            self.json(202, {"id": job_id})

    return Handler


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", required=True, action="store_true", help="Enable the explicit on-demand LAN collector.")
    parser.add_argument("--port", type=int, default=8892)
    parser.add_argument("--state", type=Path, help="Optional local history file. Default keeps history in memory.")
    parser.add_argument("--vendor-api", action="store_true", help="Permit manufacturer prefix requests to MACVendorLookup.")
    parser.add_argument("--capture-interface", help="Interface name for bounded packet-header capture, if supported.")
    parser.add_argument("--poll-interval", type=int, default=0, help="Seconds between refreshes of previously discovered devices.")
    args = parser.parse_args()
    if args.capture_interface and not re.fullmatch(r"[A-Za-z0-9_][A-Za-z0-9_.:-]{0,30}", args.capture_interface):
        parser.error("Use a local interface name.")
    if args.poll_interval and args.poll_interval < 60:
        parser.error("Use a poll interval of at least 60 seconds.")
    collector = Collector(args.state, args.vendor_api, args.capture_interface)
    stop = threading.Event()
    if args.poll_interval:
        def poll():
            while not stop.wait(args.poll_interval):
                if collector.snapshot():
                    try:
                        collector.launch("refresh-known", {}, background=True)
                    except ValueError:
                        continue
        threading.Thread(target=poll, daemon=True).start()
    with ThreadingHTTPServer(("127.0.0.1", args.port), handler_for(collector)) as server:
        print(f"Open http://127.0.0.1:{server.server_port}/?mode=live", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            stop.set()


if __name__ == "__main__":
    main()
