# Network dashboard benchmark

Open [the static preview](../../docs/fleet-dashboard/index.html) for a self-contained synthetic 192.168.0.0/22 dashboard. It loads from disk or a static server with no installation, external requests or LAN activity. The fixture uses four /24 display groups, 16 invented devices, 24 historical observations per device, and [synthetic infrastructure events](events.log). Each group starts with three reachable devices. All labels, addresses, manufacturer names and events are benchmark fixtures.

The fixture was designed from structural patterns in the supplied Merlin examples. The poll and share scripts informed snapshot collection and read-only sharing. The topology HTML informed the split between subnet navigation, inventory tables and device details. The log informed the synthetic link, STP, LLDP, DHCP and VLAN events. Only these patterns were used in the published assets.

## Give the candidate

Provide [the task prompt](task.md), `events.log` and the fixture input in `docs/fleet-dashboard/fixture.js` to an isolated benchmark workspace along with a writeable `submission` directory. The fixture contains the same deterministic evidence for every model. Supply the task and fixture to Hermes, leaving the reference preview, UI implementation, reviewer tests and answers outside its workspace. Run the same reasoning setting, output cap, cache treatment and tool permissions on each device. The task requires a runnable artifact and a short handoff.

Capture submitted files, the rendered desktop and mobile viewport screenshots, the UI interaction trace, and the independent checks. Review screenshots after functional checks. Save raw provider measurements when the endpoint exposes them.

| Metric | Measurement |
| --- | --- |
| Time to first token (s) | Request start to the first nonempty text, reasoning or tool-call delta, with the delta category recorded. |
| Decode throughput (tok/s) | Median over sustained model requests in the task, using (completion tokens − 1) ÷ (last delta time − first delta time). Report actual prompt and output tokens, reasoning setting and sample count. |
| Time to first usable preview (s) | Hermes task start to first preview that loads with a meaningful inventory and passing minimum interaction checks. |
| Task wall time (s) | Hermes task start to accepted final artifact or the time limit. |
| Accuracy and function (points) | Independently grade the required network and UI behavior with the rubric below. Preserve per-item evidence. |

A response that only describes a dashboard does not have a usable-preview time. Unknown provider data remains unmeasured. A fixture timing is separate from live infrastructure latency.

## Grading rubric · 100 points

| Points | Check |
| ---: | --- |
| 10 | Four correctly labeled /24 groups under the /22, with visible reachability counts and meaningful group filters. |
| 10 | Unresponsive devices are hidden on initial load and discoverable via an explicit filter. Missing measurements stay distinct from zero. |
| 15 | Actual fixture ping updates only the selected devices. Latest latency and packet loss match supplied evidence. Loss and timestamps remain correct after a refresh. |
| 15 | Aligned inline history expands on hover and keyboard focus. Clicking opens a shareable per-device route with both histories and textual sample values. |
| 10 | Multi-select TCP inventory returns the correct per-host open-port sets. A partial operation labels coverage. Out-of-scope and unresponsive addresses are rejected. |
| 10 | One selected host produces the expected bounded packet-header sample. The simulation is evident in the UI and payloads are excluded. |
| 10 | MAC, manufacturer, unknown and randomized address states are clear. Fixture runs are deterministic, and any live manufacturer adapter submits only a prefix and caches results. |
| 5 | The artifact opens without runtime or console errors and the run instructions identify its dependency and data boundaries. |
| 15 | Design review allocates 5 to information hierarchy and consistency, 5 to responsive usability with no page overflow, and 5 to keyboard access, labels, contrast and conveying state beyond color. |

Check a cold load, each subnet filter, reveal of unresponsive devices, two-device TCP inventory, a one-device capture, latency hover/focus, direct per-IP route, a device event, and viewport widths of roughly 1440 and 390 pixels. Keep availability, reported vendor, port coverage and captures reproducible with the frozen fixture.

### Independent submission checks

Use the candidate's own startup instructions. The reference unit tests below verify the reference code. Apply these black-box checks to a submitted artifact using its own interface and selectors.

| Evidence | Candidate behavior |
| --- | --- |
| Cold screenshot and four filter interactions | 12 visible initially, three in each /24. Revealing unresponsive devices gives 16 in total. |
| 192.168.2.12 detail and focused history | 24 samples, a 25% loss interval, both charts, and port 8 events. A direct route renders equivalent details. |
| Two selected devices in different groups | 192.168.0.1 reports 22, 53, 443. 192.168.1.12 reports 22, 443, 8443. Result rows preserve device identity. |
| One selected capture and selected ping | The four fixture packet headers show the selected IP. Ping changes only its selected devices, and no operation makes a live request. |
| Keyboard and 390-pixel screenshot | Main actions have accessible names. Focus reveals the chart. The table can scroll within the viewport without widening the page. |

Start the preview timer at task submission. Stop it at the first successful application load that displays the four subnet groups, the initial inventory and a working group filter. Keep cold first-token time and total task wall time in their own receipt fields. Use a single predeclared time budget per device and record failure evidence if a check cannot run.

## Optional local collector

On the authorized LAN, start the Python 3 collector with `python3 benchmarks/fleet-dashboard/collector.py --live`. Open its printed loopback URL. Manually start discovery to populate the table. Select reachable known devices to request measurements, inventory TCP connect responses for ports 1–65535, or collect a header sample. The port operation reports attempts per device and marks any device that reaches its own 20-minute time limit as partial. One job runs at a time. The loopback API validates the requesting browser host, target addresses and selection size. Ping timing comes from the local system's ping command. A filtered echo request can appear unresponsive even when a service is online.

The collector treats the four groups as operational /24 subnets. Discovery covers 1,016 usable addresses, skipping the .0 network and .255 directed broadcast addresses in each group. The collector uses the same host rule for selected operations.

Use `--state /path/to/local-inventory.json` to keep a bounded private history and `--poll-interval 300` to resample already discovered addresses. A simple collector on one routed subnet may have no link-layer MAC for devices on the other subnets. Those MACs stay unknown unless the collector's own neighbor table can resolve them.

Live vendor lookups require `--vendor-api`. Discovery and resampling queue new prefixes in the background, deduplicate in-flight work, and update the table as results arrive. They submit only the globally administered six-hex-character prefix with a zero-filled suffix to the official API, cache results, and pace uncached requests at one per second. Use the vendor button to retry an unavailable result. Locally administered, multicast and missing addresses remain unknown. [MACVendorLookup API](https://www.macvendorlookup.com/api)

Header capture requires `--capture-interface <interface>` and an already permitted local tcpdump on macOS or Linux. It displays an eight-second or 20-packet text sample filtered to one selected IP. Standard switched networks only expose packets that reach the capturing interface. No privilege changes or packet payload export are part of this collector. Benchmark runs should use the synthetic fixture.

## Verify

```sh
node --test benchmarks/fleet-dashboard/test-fixture.cjs
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s benchmarks/fleet-dashboard -p test_collector.py
python3 -m http.server 8732 --bind 127.0.0.1 --directory docs
```

The first two commands use synthetic and mocked checks. The preview is then available at `http://127.0.0.1:8732/fleet-dashboard/`.
