# Fleet benchmark task · Network dashboard

Create a runnable network management and monitoring dashboard for a 192.168.0.0/22 lab. Show 192.168.0.0/24, 192.168.1.0/24, 192.168.2.0/24 and 192.168.3.0/24 distinctly. Use the supplied fixture and log for this task. Keep the preview and tests self-contained.

- Show reachability, ping latency, packet loss, MAC address and manufacturer for each device. Hide unresponsive rows by default and let an operator reveal them. Distinguish unavailable data from zero and an unknown manufacturer from a failed lookup.
- Add an inline historical chart that expands on pointer hover and keyboard focus. Use a stable per-IP detail route for the full latency and loss timeline, sample values and relevant events.
- Support single or multiple reachable device selections for a comprehensive TCP port inventory. Display open ports per IP and label coverage. Reject out-of-scope targets. Implement one-device packet-header capture against the fixture and make its simulated operation apparent.
- Display registered manufacturer names from the supplied lookup fixture. If you expose an optional live MACVendorLookup adapter, design it around public manufacturer prefixes, caching and explicit opt-in. Keep the benchmark offline.
- Use the sample log to connect link, LLDP, STP, VLAN and DHCP events to the right view where supported by its evidence.
- Deliver an accessible inventory and details flow that works with a keyboard and at desktop and mobile widths. Design the interface around tasks an operator performs. Include exact launch and verification commands and a short note on incomplete observations.

Write the preview, assets and tests to `submission`. Any live network operations described in your handoff should remain dormant while this task runs.
