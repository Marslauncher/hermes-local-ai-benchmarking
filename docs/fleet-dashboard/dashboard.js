(() => {
  "use strict";
  const fixture = globalThis.FleetDashboardFixture;
  const live = new URLSearchParams(location.search).get("mode") === "live";
  if (live && location.hostname === "127.0.0.1") {
    // The optional loopback collector serves this page and its assets only.
    document.body.dataset.siteRoot = "https://marslauncher.github.io/hermes-local-ai-benchmarking/";
    document.body.dataset.siteCurrentHref = `${location.origin}${location.pathname}${location.search}`;
  }
  const $ = id => document.getElementById(id);
  const el = (tag, label, classname) => {
    const element = document.createElement(tag);
    if (label !== undefined) element.textContent = label;
    if (classname) element.className = classname;
    return element;
  };
  const format = (value, unit) => value === null || value === undefined ? "—" : `${Number(value.toFixed(1))}${unit}`;
  const selected = new Set();
  const portResults = new Map();
  let devices = live ? [] : fixture.makeDevices();
  let activeSubnet = null;
  let busy = false;
  let vendorEnabled = !live;
  let captureEnabled = !live;
  let tooltip;
  let tooltipAnchor;
  const chartData = new WeakMap();
  let chartFrame;

  function tell(message, isError = false) {
    const status = $("operation-status");
    status.hidden = !message;
    status.dataset.error = String(isError);
    status.textContent = message;
  }

  async function api(path, body) {
    const response = await fetch(`/api/${path}`, body === undefined ? undefined : {
      method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body)
    });
    const data = await response.json();
    if (!response.ok) throw new Error(data.error || "The local collector did not respond.");
    return data;
  }

  async function job(path, body) {
    const { id } = await api(path, body);
    while (true) {
      await new Promise(resolve => setTimeout(resolve, 850));
      const report = await api(`jobs/${id}`);
      if (report.error) throw new Error(report.error);
      if (report.done) return report.value;
      tell(report.progress || "Operation running…");
    }
  }

  function summary() {
    const up = devices.filter(device => device.reachable);
    const latest = up.map(device => device.history.at(-1)).filter(Boolean);
    const latencies = latest.map(sample => sample.latencyMs).filter(Number.isFinite).sort((a, b) => a - b);
    const mid = Math.floor(latencies.length / 2);
    const median = latencies.length ? (latencies[mid] + latencies[(latencies.length - 1) >> 1]) / 2 : null;
    const losses = latest.map(sample => sample.lossPct).filter(Number.isFinite);
    const loss = losses.length ? losses.reduce((total, value) => total + value, 0) / losses.length : null;
    $("online-count").textContent = up.length;
    $("offline-count").textContent = devices.length - up.length;
    $("median-rtt").textContent = format(median, " ms");
    $("mean-loss").textContent = format(loss, "%");

    $("subnets").replaceChildren(...Array.from({ length: 4 }, (_, subnet) => {
      const button = el("button", undefined, "subnet");
      button.type = "button";
      button.dataset.subnet = subnet;
      button.setAttribute("aria-pressed", String(activeSubnet === subnet));
      button.append(el("strong", `192.168.${subnet}.0/24`),
        el("span", `${up.filter(device => device.subnet === subnet).length} reachable`));
      button.onclick = () => { activeSubnet = activeSubnet === subnet ? null : subnet; render(); };
      return button;
    }));
  }

  function chart(canvas, history, key, expanded = false) {
    chartData.set(canvas, { history, key, expanded });
    const factor = Math.max(1, globalThis.devicePixelRatio || 1);
    const width = canvas.clientWidth || canvas.width;
    const height = canvas.clientHeight || canvas.height;
    canvas.width = width * factor;
    canvas.height = height * factor;
    const context = canvas.getContext("2d");
    if (!context) return;
    context.scale(factor, factor);
    const padX = expanded ? 34 : 3, padY = expanded ? 11 : 3;
    const numbers = history.map(sample => sample[key]);
    const max = key === "lossPct" ? 100 : Math.max(5, ...numbers.filter(Number.isFinite)) * 1.12;
    const plotHeight = height - 2 * padY, plotWidth = width - 2 * padX;
    const style = getComputedStyle(canvas);
    context.lineWidth = 1;
    context.strokeStyle = style.getPropertyValue("--fleet-chart-grid").trim();
    context.fillStyle = style.getPropertyValue("--fleet-chart-label").trim();
    context.font = "10px system-ui";
    const lines = expanded ? [0, .25, .5, .75, 1] : [1];
    for (const level of lines) {
      const y = padY + plotHeight * level;
      context.beginPath();
      context.moveTo(padX, y); context.lineTo(width - padX, y); context.stroke();
      if (expanded) context.fillText(String(Math.round(max * (1 - level))), 4, y + 3);
    }
    context.beginPath();
    context.lineWidth = expanded ? 2.5 : 1.8;
    context.strokeStyle = style.getPropertyValue(key === "lossPct" ? "--fleet-chart-loss" : "--fleet-chart-latency").trim();
    let continuous = false;
    numbers.forEach((value, index) => {
      if (!Number.isFinite(value)) { continuous = false; return; }
      const x = padX + plotWidth * index / Math.max(numbers.length - 1, 1);
      const y = height - padY - plotHeight * value / max;
      if (continuous) context.lineTo(x, y);
      else { context.moveTo(x, y); context.lineTo(x + 1, y); }
      continuous = true;
    });
    context.stroke();
  }

  function redrawCharts() {
    if (chartFrame !== undefined) cancelAnimationFrame(chartFrame);
    chartFrame = requestAnimationFrame(() => {
      chartFrame = undefined;
      document.querySelectorAll(".fleet-dashboard canvas, .spark-popover canvas").forEach(canvas => {
        const data = chartData.get(canvas);
        if (data && canvas.clientWidth && canvas.clientHeight) chart(canvas, data.history, data.key, data.expanded);
      });
      positionTooltip();
    });
  }

  function removeTooltip() {
    tooltip?.remove();
    tooltip = undefined;
    tooltipAnchor?.setAttribute("aria-expanded", "false");
    tooltipAnchor = undefined;
  }

  function positionTooltip() {
    if (!tooltip || !tooltipAnchor) return;
    const rect = tooltipAnchor.getBoundingClientRect();
    const top = rect.top >= tooltip.offsetHeight + 6 ? rect.top - tooltip.offsetHeight - 6 : rect.bottom + 6;
    tooltip.style.top = `${Math.max(6, Math.min(top, innerHeight - tooltip.offsetHeight - 6))}px`;
    tooltip.style.left = `${Math.max(6, Math.min(rect.left, innerWidth - tooltip.offsetWidth - 6))}px`;
  }

  function expandedSpark(button, device) {
    removeTooltip();
    tooltipAnchor = button;
    tooltipAnchor.setAttribute("aria-expanded", "true");
    tooltip = el("div", undefined, "spark-popover");
    tooltip.setAttribute("role", "tooltip");
    tooltip.append(el("strong", `${device.ip} · Latency (ms)`));
    const canvas = el("canvas");
    tooltip.append(canvas, el("p", `${device.history.length} samples · click the chart for loss and sample details`));
    document.body.append(tooltip);
    positionTooltip();
    chart(canvas, device.history, "latencyMs", true);
  }

  function updateSelection() {
    const size = selected.size;
    $("selection-count").textContent = `${size} selected`;
    $("refresh").disabled = busy;
    $("probe").disabled = $("scan").disabled = busy || !size || size > 8;
    $("capture").disabled = busy || size !== 1 || !captureEnabled;
    $("vendor").disabled = busy || !size || size > 8 || !vendorEnabled;
  }

  function spark(device) {
    const button = el("button", undefined, "spark");
    button.type = "button";
    button.setAttribute("aria-label", `Details and latency history for ${device.ip}`);
    button.setAttribute("aria-expanded", "false");
    const canvas = el("canvas");
    canvas.setAttribute("aria-hidden", "true");
    button.append(canvas);
    const close = () => { button.setAttribute("aria-expanded", "false"); removeTooltip(); };
    button.addEventListener("mouseenter", () => expandedSpark(button, device));
    button.addEventListener("focus", () => expandedSpark(button, device));
    button.addEventListener("mouseleave", close);
    button.addEventListener("blur", close);
    button.onclick = () => { close(); location.hash = `device/${device.ip}`; };
    requestAnimationFrame(() => chart(canvas, device.history, "latencyMs"));
    return button;
  }

  function renderDevice(device) {
    const row = el("tr", undefined, "device-line");
    row.dataset.ip = device.ip;
    row.setAttribute("aria-selected", String(selected.has(device.ip)));
    const check = el("input");
    check.type = "checkbox";
    check.disabled = !device.reachable;
    check.checked = selected.has(device.ip);
    check.setAttribute("aria-label", `Select ${device.ip}`);
    check.onchange = () => {
      if (check.checked) selected.add(device.ip);
      else selected.delete(device.ip);
      row.setAttribute("aria-selected", String(check.checked));
      updateSelection();
    };
    const selector = el("td"); selector.append(check);
    const address = el("td");
    const link = el("a", device.ip, "numeric"); link.href = `#device/${device.ip}`;
    address.append(link, el("small", device.name));
    const details = el("td"); details.append(el("code", device.mac || "Unknown"), el("small", device.vendor || "Unknown"));
    const latest = device.history.at(-1) || {};
    const history = el("td"); history.append(spark(device));
    const ports = portResults.get(device.ip);
    const status = el("td", device.reachable ? "Reachable" : "Unresponsive", device.reachable ? "state-up" : "state-down");
    const portCell = el("td", ports ? ports.open.join(", ") || "None detected" : "—", "numeric");
    if (ports?.complete === false) portCell.append(el("small", `${ports.tested.toLocaleString()} / 65,535 tested`));
    row.append(selector, address, status, details, el("td", format(latest.latencyMs, " ms"), "numeric"),
      el("td", format(latest.lossPct, "%"), "numeric"), history, portCell);
    return row;
  }

  function inventory() {
    const search = $("search").value.trim().toLowerCase();
    const showOffline = $("show-offline").checked;
    const matches = devices.filter(device => (showOffline || device.reachable) &&
      (activeSubnet === null || device.subnet === activeSubnet) &&
      [device.ip, device.name, device.vendor, device.mac].some(value => (value || "").toLowerCase().includes(search)));
    $("device-count").textContent = `${matches.length} shown${showOffline ? "" : " · unresponsive hidden"}`;
    const container = $("inventory");
    if (!matches.length) { container.replaceChildren(el("p", "No devices match the current view.", "empty")); return; }
    const table = el("table");
    const head = el("thead"), headings = el("tr");
    ["Select", "Address", "Status", "MAC / vendor", "Latency (ms)", "Loss (%)", "Latency history", "Open TCP ports"]
      .forEach(name => { const th = el("th", name); th.scope = "col"; headings.append(th); });
    head.append(headings); table.append(head);
    const body = el("tbody");
    for (let subnet = 0; subnet < 4; subnet += 1) {
      const group = matches.filter(device => device.subnet === subnet);
      if (!group.length) continue;
      const line = el("tr", undefined, "subnet-row");
      line.dataset.subnet = subnet;
      const label = el("th", `192.168.${subnet}.0/24`);
      label.colSpan = 8; line.append(label); body.append(line, ...group.map(renderDevice));
    }
    table.append(body);
    const wrapper = el("div", undefined, "table-wrap");
    wrapper.tabIndex = 0;
    wrapper.setAttribute("role", "region");
    wrapper.setAttribute("aria-label", "Scrollable inventory");
    wrapper.append(table); container.replaceChildren(wrapper);
  }

  function detail(device) {
    const back = el("a", "← Network overview", "back");
    back.href = "#overview";
    const identity = el("div", undefined, "detail-title");
    identity.append(el("h1", device.ip), el("p", `${device.name} · 192.168.${device.subnet}.0/24`));
    const grid = el("div", undefined, "detail-grid");
    const metrics = el("section", undefined, "panel");
    const left = el("canvas", undefined, "detail-chart");
    const right = el("canvas", undefined, "detail-chart");
    left.setAttribute("aria-label", "Latency history in milliseconds"); left.setAttribute("role", "img");
    right.setAttribute("aria-label", "Packet loss history in percent"); right.setAttribute("role", "img");
    metrics.append(el("h2", "Performance history"), el("h3", "Latency (ms)"), left, el("p", `${device.history.length} observations`),
      el("h3", "Packet loss (%)"), right);
    const profile = el("section", undefined, "panel");
    const list = el("dl");
    [["Status", device.reachable ? "Reachable" : "Unresponsive"], ["MAC", device.mac || "Unknown"],
      ["Manufacturer", device.vendor || "Unknown"], ["Open TCP ports", portResults.has(device.ip)
        ? portResults.get(device.ip).open.join(", ") || "None detected" : "No inventory recorded"]]
      .forEach(([label, value]) => list.append(el("dt", label), el("dd", value)));
    profile.append(el("h2", "Device details"), list);
    const deviceEvents = live ? [] : fixture.events.filter(event => event.ip === device.ip);
    if (deviceEvents.length) {
      const events = el("section", undefined, "device-events");
      events.append(el("h3", "Observed events (UTC)"));
      const items = el("ul");
      deviceEvents.forEach(event => items.append(el("li", `${event.at.slice(11, 19)} · ${event.level} · ${event.message}`)));
      events.append(items); profile.append(events);
    }
    if (device.history.length) {
      const details = el("details"); details.append(el("summary", "Sample values"));
      const table = el("table"), caption = el("caption", "Observed latency and loss"), head = el("thead"), headings = el("tr");
      ["Observed (UTC)", "Latency (ms)", "Loss (%)"].forEach(value => { const th = el("th", value); th.scope = "col"; headings.append(th); });
      head.append(headings); table.append(caption, head);
      const body = el("tbody");
      device.history.slice().reverse().forEach(sample => {
        const row = el("tr");
        row.append(el("td", sample.at.replace("T", " ").slice(0, 16)), el("td", format(sample.latencyMs, " ms")), el("td", format(sample.lossPct, "%")));
        body.append(row);
      });
      table.append(body);
      const wrapper = el("div", undefined, "table-wrap");
      wrapper.tabIndex = 0;
      wrapper.setAttribute("role", "region");
      wrapper.setAttribute("aria-label", "Scrollable sample history");
      wrapper.append(table); details.append(wrapper); profile.append(details);
    }
    grid.append(metrics, profile);
    $("detail").replaceChildren(back, identity, grid);
    requestAnimationFrame(() => { chart(left, device.history, "latencyMs", true); chart(right, device.history, "lossPct", true); });
  }

  function render() {
    removeTooltip();
    const route = location.hash.match(/^#device\/(192\.168\.[0-3]\.\d{1,3})$/);
    const device = route && devices.find(item => item.ip === route[1]);
    $("detail").hidden = !device; $("overview").hidden = Boolean(device);
    if (device) detail(device);
    else { summary(); inventory(); updateSelection(); }
  }

  async function operate(operation) {
    if (busy) return;
    const ips = [...selected];
    busy = true;
    updateSelection();
    tell("Working…");
    try {
      if (operation === "discovery") {
        devices = live ? await job("discover", {}) : fixture.makeDevices();
        for (const ip of selected) if (!devices.some(device => device.ip === ip && device.reachable)) selected.delete(ip);
        tell(`Discovery complete. ${devices.filter(device => device.reachable).length} reachable.`);
      } else if (operation === "ping") {
        if (live) devices = await job("ping", { ips });
        else fixture.ping(devices, ips);
        for (const ip of selected) if (!devices.some(device => device.ip === ip && device.reachable)) selected.delete(ip);
        tell(`Ping samples updated for ${ips.length} device${ips.length === 1 ? "" : "s"}.`);
      } else if (operation === "ports") {
        if (live && !window.confirm(`Inventory all TCP ports on ${ips.join(", ")}?`)) { tell(""); return; }
        const outcome = live ? await job("ports", { ips }) : fixture.portInventory(devices, ips);
        outcome.forEach(row => portResults.set(row.ip, row));
        const partial = outcome.some(row => row.complete === false);
        tell(`TCP inventory ${partial ? "stopped at its time limit" : "complete"} for ${outcome.length} device${outcome.length === 1 ? "" : "s"}.`);
      } else if (operation === "capture") {
        const outcome = live ? await job("capture", { ips }) : fixture.packetHeaders(devices, ips);
        $("capture-meta").textContent = `${outcome.simulated ? "Synthetic sample" : "Live packet headers"} · ${outcome.ip}`;
        $("capture-output").textContent = outcome.lines.join("\n") || "No packets captured in the time limit.";
        $("capture-dialog").showModal();
        tell("Packet header sample available.");
      } else {
        if (live) devices = await job("vendors", { ips });
        tell(live ? "Eligible manufacturer prefixes queued. Results update as they arrive." :
          `Vendor results ready for ${ips.length} selected device${ips.length === 1 ? "" : "s"}.`);
      }
    } catch (error) { tell(error.message, true); }
    finally { busy = false; render(); }
  }

  $("search").addEventListener("input", inventory);
  $("show-offline").addEventListener("change", inventory);
  for (const [id, operation] of Object.entries({ refresh: "discovery", probe: "ping", scan: "ports", capture: "capture", vendor: "vendors" }))
    $(id).addEventListener("click", () => operate(operation));
  window.addEventListener("hashchange", render);
  window.addEventListener("resize", redrawCharts);
  document.addEventListener("site-ui:change", redrawCharts);
  window.addEventListener("scroll", positionTooltip, true);
  render();
  if (live) {
    $("mode").textContent = "Live local collector";
    $("snapshot-label").textContent = "History is saved on this host. Run discovery to refresh the network.";
    api("config").then(config => {
      vendorEnabled = config.vendorEnabled; captureEnabled = config.captureEnabled;
      return api("devices");
    }).then(inventory => { devices = inventory; render(); })
      .catch(error => { tell(error.message, true); $("mode").textContent = "Collector unavailable"; });
    setInterval(async () => {
      if (busy || document.activeElement?.closest("#overview input, #overview button, #detail")) return;
      try {
        const latest = await api("devices");
        if (JSON.stringify(latest) === JSON.stringify(devices)) return;
        devices = latest;
        for (const ip of selected) if (!devices.some(device => device.ip === ip && device.reachable)) selected.delete(ip);
        render();
      } catch (error) {
        tell(error.message, true);
      }
    }, 15000);
  }
})();
