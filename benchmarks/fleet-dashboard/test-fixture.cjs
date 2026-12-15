const assert = require("node:assert/strict");
const { test } = require("node:test");
const fixture = require("../../docs/fleet-dashboard/fixture.js");

test("the snapshot has four distinct subnets, hidden candidates, and reproducible history", () => {
  const devices = fixture.makeDevices();
  assert.deepEqual(devices, fixture.makeDevices());
  for (let subnet = 0; subnet < 4; subnet += 1) {
    const group = devices.filter(row => row.subnet === subnet);
    assert.equal(group.length, 4);
    assert.equal(group.filter(row => row.reachable).length, 3);
    assert.ok(group.every(row => row.ip.startsWith(`192.168.${subnet}.`) && row.history.length === 24));
  }
  assert.ok(devices.find(row => row.ip === "192.168.2.12").history.some(sample => sample.lossPct === 25));
  assert.equal(devices.find(row => row.ip === "192.168.0.240").history.at(-1).latencyMs, null);
});

test("selected ping updates only the selected reachable host", () => {
  const devices = fixture.makeDevices();
  const untouched = JSON.stringify(devices[1]);
  const ip = devices[0].ip;
  const previous = devices[0].history.at(-1).at;
  const [updated] = fixture.ping(devices, [ip]);
  assert.equal(updated.ip, ip);
  assert.equal(Date.parse(updated.at) - Date.parse(previous), 3_600_000);
  assert.equal(devices[0].history.length, 24);
  assert.equal(JSON.stringify(devices[1]), untouched);
});

test("the lab produces complete per-host fixture inventory and bounded packet headers", () => {
  const devices = fixture.makeDevices();
  const ips = ["192.168.0.1", "192.168.1.12"];
  assert.deepEqual(fixture.portInventory(devices, ips).map(item => item.open), [[22, 53, 443], [22, 443, 8443]]);
  const capture = fixture.packetHeaders(devices, ips.slice(1));
  assert.equal(capture.simulated, true);
  assert.equal(capture.lines.length, 4);
  assert.ok(capture.lines.every(line => line.includes(capture.ip)));
  assert.throws(() => fixture.packetHeaders(devices, ips), /one reachable/);
  for (const ips of [["192.168.0.240"], ["192.168.4.1"], ["192.168.0.1", "192.168.0.1"]]) {
    assert.throws(() => fixture.portInventory(devices, ips), /Select/);
  }
});
