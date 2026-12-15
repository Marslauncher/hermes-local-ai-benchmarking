(function (root) {
  "use strict";
  const cidr = "192.168.0.0/22";
  const sampleTime = Date.UTC(2026, 0, 12, 12);
  const deviceKinds = ["Gateway", "Access switch", "Workstation", "Standby sensor"];
  const vendorNames = ["Harbor Networks", "Harbor Networks", "Juniper Grove Labs", "Unknown"];
  const samplesPerDevice = 24;
  const events = [
    { ip: "192.168.2.12", at: "2026-01-12T03:00:00Z", level: "Info", message: "LLDP neighbour observed on port 8." },
    { ip: "192.168.2.12", at: "2026-01-12T04:00:00Z", level: "Warning", message: "Port 8 link down." },
    { ip: "192.168.2.12", at: "2026-01-12T04:00:08Z", level: "Info", message: "STP change on port 8, VLAN 230." },
    { ip: "192.168.2.12", at: "2026-01-12T04:02:00Z", level: "Info", message: "Port 8 link up." },
    { ip: "192.168.0.33", at: "2026-01-12T18:00:00Z", level: "Info", message: "DHCP lease observed." }
  ];

  function makeDevices() {
    return Array.from({ length: 4 }, (_, subnet) => [1, 12, 33, 240].map((suffix, kind) => {
      const baseline = 1.1 + subnet * 1.3 + kind * .7;
      const history = Array.from({ length: samplesPerDevice }, (_, i) => {
        const outage = kind === 3 && i >= 19;
        const incident = subnet === 2 && kind === 1 && i >= 15 && i <= 18;
        return {
          at: new Date(sampleTime - (23 - i) * 3_600_000).toISOString(),
          latencyMs: outage ? null : +(baseline + ((i * (kind + 3) + subnet) % 11) / 5 + (incident ? 9 : 0)).toFixed(1),
          lossPct: outage ? 100 : incident ? 25 : 0
        };
      });
      return {
        subnet, ip: `192.168.${subnet}.${suffix}`, name: `${deviceKinds[kind]} ${subnet + 1}`,
        reachable: kind !== 3, mac: `02:A0:00:00:0${subnet}:0${kind + 1}`, vendor: vendorNames[kind],
        simulated: true, history
      };
    })).flat();
  }

  function selectDevices(devices, ips, { one = false } = {}) {
    if (!Array.isArray(ips) || !ips.length || ips.length > (one ? 1 : 8) || new Set(ips).size !== ips.length) {
      throw new Error(one ? "Select one reachable device." : "Select 1–8 distinct reachable devices.");
    }
    const selection = ips.map(ip => devices.find(device => device.ip === ip));
    if (selection.some(device => !device?.reachable)) throw new Error("Select only reachable devices in the lab.");
    return selection;
  }

  function portInventory(devices, ips) {
    return selectDevices(devices, ips).map(({ ip }) => ({
      ip, open: ip.endsWith(".1") ? [22, 53, 443] : ip.endsWith(".12") ? [22, 443, 8443] : [135, 445, 3389],
      range: "1–65535", simulated: true
    }));
  }

  function packetHeaders(devices, ips) {
    const [{ ip }] = selectDevices(devices, ips, { one: true });
    const peer = `192.168.${ip.split(".")[2]}.${ip.endsWith(".1") ? 160 : 1}`;
    return {
      ip, simulated: true,
      lines: [
        `00:00:01.108 IPv4 ${peer} → ${ip} ICMP echo request (84 B)`,
        `00:00:01.112 IPv4 ${ip} → ${peer} ICMP echo reply (84 B)`,
        `00:00:02.210 IPv4 ${peer}:49421 → ${ip}:443 TCP SYN (60 B)`,
        `00:00:02.214 IPv4 ${ip}:443 → ${peer}:49421 TCP SYN/ACK (60 B)`
      ]
    };
  }

  function ping(devices, ips) {
    return selectDevices(devices, ips).map(device => {
      const { latencyMs, at, lossPct } = device.history.at(-1);
      const sample = { at: new Date(Date.parse(at) + 3_600_000).toISOString(), latencyMs, lossPct };
      device.history = [...device.history.slice(1), sample];
      return { ip: device.ip, ...sample };
    });
  }

  const fixture = { cidr, sampleTime, events, makeDevices, selectDevices, portInventory, packetHeaders, ping };
  if (typeof module === "object" && module.exports) module.exports = fixture;
  else root.FleetDashboardFixture = fixture;
})(globalThis);
