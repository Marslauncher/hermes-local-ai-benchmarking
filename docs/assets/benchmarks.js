"use strict";

const repository = "https://github.com/Marslauncher/hermes-local-ai-benchmarking";
const scriptIndex = `${repository}/tree/main/benchmarks`;
const methodologyIndex = `${repository}/blob/main/docs/local-ai-testing-and-deployment.md`;
const modelManifest = `${repository}/blob/main/benchmarks/model-manifest.json`;
const searchInput = document.querySelector("#benchmark-search");
const searchLabel = document.querySelector('label[for="benchmark-search"]');
const view = document.querySelector("#benchmark-view");
const intelligenceLanding = document.querySelector("#intelligence-landing");
const recommendationPanel = document.querySelector("#benchmark-recommendation");
const status = document.querySelector("#status");
const methodology = document.querySelector("#methodology-link");
const scriptLink = document.querySelector("#scripts-link");
const navLinks = Array.from(document.querySelectorAll(".suite-nav [data-suite]"));
const collator = new Intl.Collator(undefined, { numeric: true, sensitivity: "base" });
const sizeFormat = new Intl.NumberFormat(undefined, { maximumFractionDigits: 2 });
const integerFormat = new Intl.NumberFormat();
const rateFormat = new Intl.NumberFormat(undefined, { minimumFractionDigits: 2, maximumFractionDigits: 2 });
const fleetReasoningTables = new Set(["matched-fleet-reasoning", "measured-fleet-trials"]);
const effortOrder = ["Off", "Low", "Medium", "High", "XHigh"];

const sorts = new Map();
const fleetFilters = new Map();
let suites = new Map();
let sourceSuites = [];
let rawResults;
let benchmarkPayload;
let lastBenchmarkCheck = 0;
let modelCatalog = { state: "idle", models: [] };
let masterComparison = { state: "idle" };
let query = "";
let searchFrame = 0;
const runtimeHeaders = new Map([
  ["Median decode (tok/s) · 649 input tokens", "649 input (tok/s)"],
  ["Median decode (tok/s) · 2,791 input tokens", "2,791 input (tok/s)"],
  ["Median decode (tok/s) · 9,722 input tokens", "9,722 input (tok/s)"],
  ["Median first token (s) · 9,722 input tokens", "First token at 9,722 (s)"],
  ["Median total time (s) · 9,722 input tokens", "Total at 9,722 (s)"]
]);

function element(tag, className, text) {
  const node = document.createElement(tag);
  if (className) node.className = className;
  if (text !== undefined) node.textContent = text;
  return node;
}

function glyph(name) {
  const ns = "http://www.w3.org/2000/svg";
  const node = document.createElementNS(ns, "svg");
  const use = document.createElementNS(ns, "use");
  node.setAttribute("class", "icon");
  node.setAttribute("aria-hidden", "true");
  use.setAttribute("href", `#icon-${name}`);
  node.append(use);
  return node;
}

function evidenceLink(label, href, externalGlyph = false) {
  const url = new URL(href, document.baseURI);
  if (!["https:", "http:"].includes(url.protocol)) throw new Error("Invalid evidence link");
  const link = element("a", "", label);
  link.href = url.href;
  if (externalGlyph) link.append(glyph("external"));
  return link;
}

function sortValue(cell) {
  if (!cell || cell.sort === null || !cell.text.trim() || /^(?:[—–-]|n\/?a)$/i.test(cell.text.trim())) {
    return null;
  }
  return typeof cell.sort === "number" && Number.isFinite(cell.sort)
    ? cell.sort : String(cell.sort ?? cell.text);
}

function compareRows(left, right, column, direction) {
  const a = sortValue(left[column]);
  const b = sortValue(right[column]);
  if (a === null) return b === null ? 0 : 1;
  if (b === null) return -1;
  if (typeof a === "number" && typeof b === "number") return direction * (a - b);
  if (typeof a !== typeof b) return direction * (typeof a === "number" ? -1 : 1);
  return direction * collator.compare(a, b);
}

function numericColumns(table) {
  return table.columns.map((_, index) => {
    const values = table.rows.map(row => sortValue(row[index])).filter(value => value !== null);
    return values.length > 0 && values.every(value => typeof value === "number");
  });
}

function columnLabel(header) {
  return header.replace(/\s+/g, " ").trim();
}

function createTable(table, rows, key) {
  const viewport = element("div", "table-overflow");
  viewport.tabIndex = 0;
  viewport.setAttribute("role", "region");
  viewport.setAttribute("aria-label", `${table.title} table`);
  const matrix = element("table", table.columns.length > 6 ? "benchmark-table wide-table" : "benchmark-table");
  const matchedRuntimes = table.id === "matched-qwen4-runtimes";
  if (matchedRuntimes) matrix.classList.add("runtime-comparison");
  matrix.append(element("caption", "visually-hidden", table.title));
  const header = matrix.createTHead().insertRow();
  let groups = table.groups ?? [{ rows }];
  if (table.groups && rows !== table.rows) {
    const visible = new Set(rows.map(row => JSON.stringify(row)));
    groups = groups.map(group => ({ ...group, rows: group.rows.filter(row => visible.has(JSON.stringify(row))) })).filter(group => group.rows.length);
  }
  const sections = groups.map(group => ({
    ...group,
    body: matrix.createTBody()
  }));
  const types = numericColumns(table);
  const controls = [];
  const bestVisible = new Map();
  for (const index of table.bestColumns ?? []) {
    const candidates = sections.flatMap(section => section.rows)
      .map(row => row[index]?.sort)
      .filter(value => typeof value === "number" && Number.isFinite(value))
      .map(value => Number(value.toFixed(2)));
    if (candidates.length > 1) {
      const best = Math.max(...candidates);
      const count = candidates.filter(value => value === best).length;
      bestVisible.set(index, { best, marker: count > 1 ? "Best visible (tie)" : "Best visible" });
    }
  }

  function renderRows() {
    const sort = sorts.get(key);
    for (const section of sections) {
      const ordered = sort
        ? section.rows.slice().sort((a, b) => compareRows(a, b, sort.column, sort.direction))
        : section.rows;
      const fragment = document.createDocumentFragment();
      if (section.label) {
        const groupRow = element("tr", "comparison-group");
        const groupHeader = element("th");
        groupHeader.scope = "rowgroup";
        groupHeader.colSpan = table.columns.length;
        groupHeader.append(element("span", "", section.label));
        groupRow.append(groupHeader);
        fragment.append(groupRow);
      }
      for (const cells of ordered) {
        const row = document.createElement("tr");
        if (cells[0]?.recommended) row.classList.add("recommended-run");
        table.columns.forEach((_, index) => {
          const cell = cells[index];
          const rowHeader = table.rowHeaders && index === 0;
          const td = element(rowHeader ? "th" : "td", types[index] ? "metric" : "");
          if (rowHeader) td.scope = "row";
          if (cell?.links) {
            td.classList.add("table-evidence");
            for (const link of cell.links) {
              const anchor = evidenceLink(link.label, link.url);
              anchor.setAttribute("aria-label", `${link.label} for ${cell.forRow}`);
              td.append(anchor);
            }
          } else if (cell?.href) {
            td.append(evidenceLink(cell.text, cell.href));
            const response = window.benchmarkResponseButton?.(cell.href);
            if (response) td.append(response);
          } else {
            td.textContent = cell?.text ?? "";
          }
          if (cell?.recommended) td.append(element("span", "current-best-marker", "Current best"));
          const highlight = bestVisible.get(index);
          const marker = cell?.rateMarker ?? (highlight && typeof cell?.sort === "number" && Number(cell.sort.toFixed(2)) === highlight.best ? highlight.marker : null);
          if (marker) {
            td.classList.add("best-metric");
            td.append(element("span", "metric-best-marker", marker));
          }
          if (cell?.detail) td.append(element("span", "cell-detail", cell.detail));
          if (cell?.note) td.append(element("span", "cell-detail cell-note", cell.note));
          if (Array.isArray(cell?.checks)) {
            const grade = element("details", "cell-detail");
            const label = element("summary", "", "Scoring criteria");
            label.setAttribute("aria-label", "Scoring criteria for " + cells[0].text + " on " + cells[1].text);
            grade.append(label);
            for (const check of cell.checks) grade.append(element("p", "", check));
            td.append(grade);
          }
          if (cell?.tooltip) td.title = cell.tooltip;
          row.append(td);
        });
        fragment.append(row);
      }
      section.body.replaceChildren(fragment);
    }
    controls.forEach(({ th, button, label, index }) => {
      const active = sort?.column === index;
      if (active) th.setAttribute("aria-sort", sort.direction === 1 ? "ascending" : "descending");
      else th.removeAttribute("aria-sort");
      const next = active && sort.direction === 1 ? "descending" : "ascending";
      button.setAttribute("aria-label", `Sort by ${label}, ${next}`);
    });
  }

  table.columns.forEach((heading, index) => {
    const th = element("th", types[index] ? "metric" : "");
    th.scope = "col";
    if (index === table.evidenceColumn) {
      th.append(element("span", "plain-column-heading", heading));
      header.append(th);
      return;
    }
    const button = element("button", "sort-control");
    button.type = "button";
    const label = columnLabel(heading);
    const display = matchedRuntimes ? (runtimeHeaders.get(label) ?? heading) : heading;
    if (display !== heading) button.title = label;
    const visibleLabel = element("span");
    display.split("\n").forEach((line, lineIndex) => {
      if (lineIndex) visibleLabel.append(document.createElement("br"));
      visibleLabel.append(line);
    });
    button.append(visibleLabel, glyph("sort"));
    button.addEventListener("click", () => {
      const previous = sorts.get(key);
      const direction = previous?.column === index && previous.direction === 1 ? -1 : 1;
      sorts.set(key, { column: index, direction });
      renderRows();
      status.textContent = `${table.title} sorted by ${label}, ${direction === 1 ? "ascending" : "descending"}.`;
    });
    controls.push({ th, button, label, index });
    th.append(button);
    header.append(th);
  });
  renderRows();
  viewport.append(matrix);
  return viewport;
}

function tableSources(table) {
  if (!table.source && !table.results?.length) return null;
  const container = element("div", "sources");
  container.append(element("span", "", "Source"));
  if (table.source) {
    const basename = new URL(table.source).pathname.split("/").at(-1);
    container.append(evidenceLink(basename ? decodeURIComponent(basename) : "Benchmark report", table.source, true));
  }
  const results = table.results ?? [];
  if (results.length === 1) {
    container.append(evidenceLink(results[0].label, results[0].url, true));
  } else if (results.length > 1) {
    const disclosure = element("details", "source-disclosure");
    const summary = element("summary", "", "Raw samples");
    const links = element("ul");
    for (const { label, url } of results) {
      const item = element("li");
      item.append(evidenceLink(label, url, true));
      links.append(item);
    }
    disclosure.append(summary, links);
    container.append(disclosure);
  }
  return container;
}

function fleetReasoningControls(table, rows, key) {
  const systemColumn = table.columns.indexOf("System");
  const effortColumn = table.columns.indexOf("Requested reasoning");
  const trialsColumn = table.columns.indexOf("Trials");
  if (systemColumn < 0 || effortColumn < 0) return createTable(table, rows, key);

  const systemName = row => row[systemColumn].text;
  const effort = row => row[effortColumn].text;
  const systems = Array.from(new Set(rows.map(systemName))).sort(collator.compare);
  const efforts = new Set(rows.map(effort));
  const levels = [...effortOrder, ...[...efforts].filter(level => !effortOrder.includes(level)).sort(collator.compare)];
  const controls = element("div", "fleet-trial-controls");
  const systemLabel = element("label", "fleet-system-filter", "System");
  const system = element("select");
  system.append(new Option("All systems", ""), ...systems.map(name => new Option(name, name)));
  const previous = fleetFilters.get(key);
  if (systems.includes(previous?.system)) system.value = previous.system;
  systemLabel.append(system);
  const effortButtons = element("div", "fleet-effort-options");
  effortButtons.setAttribute("role", "group");
  effortButtons.setAttribute("aria-label", "Requested reasoning effort");
  effortButtons.append(element("span", "fleet-effort-label", "Requested effort"));
  const viewport = element("div");
  let activeEffort = previous?.effort ?? "";
  const buttons = ["", ...levels].map(level => {
    const button = element("button", "fleet-effort-option");
    button.type = "button";
    button.addEventListener("click", () => {
      activeEffort = level;
      refresh(true);
    });
    effortButtons.append(button);
    return { level, button };
  });

  function refresh(announce = false) {
    const onSystem = system.value ? rows.filter(row => systemName(row) === system.value) : rows;
    const counts = new Map();
    let total = 0;
    for (const row of onSystem) {
      const attempts = trialsColumn < 0 ? 1 : row[trialsColumn].sort;
      const level = effort(row);
      counts.set(level, (counts.get(level) ?? 0) + attempts);
      total += attempts;
    }
    if (activeEffort && !counts.has(activeEffort)) activeEffort = "";
    fleetFilters.set(key, { system: system.value, effort: activeEffort });
    for (const { level, button } of buttons) {
      const count = level ? (counts.get(level) ?? 0) : total;
      button.textContent = `${level || "All efforts"} (${integerFormat.format(count)})`;
      button.setAttribute("aria-pressed", String(activeEffort === level));
      button.disabled = Boolean(level && count === 0);
    }
    const visible = activeEffort ? onSystem.filter(row => effort(row) === activeEffort) : onSystem;
    const priority = row => effort(row) === "Off" ? 1 : 0;
    const ordered = trialsColumn < 0 ? visible.slice().sort((a, b) => priority(a) - priority(b)) : visible;
    viewport.replaceChildren(createTable(table, ordered, key));
    if (announce) {
      const count = activeEffort ? counts.get(activeEffort) : total;
      status.textContent = `${integerFormat.format(count)} trials showing in ${table.title}.`;
    }
  }

  system.addEventListener("change", () => refresh(true));
  controls.append(systemLabel, effortButtons);
  refresh();
  const fragment = document.createDocumentFragment();
  fragment.append(controls, viewport);
  return fragment;
}

function comparison(suite, table, rows = table.rows, headingTag = "h2") {
  const key = `${suite.id}/${table.id}`;
  const section = element("section", "comparison");
  section.id = key;
  const header = element("div", "table-heading");
  const heading = element(headingTag, "", table.title);
  heading.id = `${key}-title`;
  section.setAttribute("aria-labelledby", heading.id);
  header.append(heading);
  const sources = tableSources(table);
  if (sources) header.append(sources);
  section.append(header);
  if (table.kind === "reference") {
    section.append(element("p", "reference-note", "Reference information"));
  }
  section.append(suite.id === "fleet" && fleetReasoningTables.has(table.id)
    ? fleetReasoningControls(table, rows, key) : createTable(table, rows, key));
  if (table.notes) {
    const details = element("details", "table-notes");
    details.append(element("summary", "", "Test notes"), element("p", "", table.notes));
    section.append(details);
  }
  return section;
}

function evidenceList(heading, links) {
  const section = element("div", "evidence-list");
  if (!links.length) return section;
  section.append(element("h3", "", heading));
  for (const { label, url } of links) section.append(evidenceLink(label, url));
  return section;
}

function suiteIntroduction(suite) {
  const intro = element("header", "suite-intro");
  intro.append(element("h2", "", suite.title));
  if (suite.description) intro.append(element("p", "", suite.description));
  const details = element("details", "suite-evidence");
  details.id = `${suite.id}/evidence`;
  details.append(
    element("summary", "", "Methodology, scripts, and raw results"),
    evidenceList("Methodology", suite.methodology ? [{ label: "Benchmark method", url: suite.methodology }] : []),
    evidenceList("Benchmark scripts", suite.scripts ?? []),
    evidenceList("Raw results", suite.results ?? [])
  );
  intro.append(details);
  return intro;
}

function readRoute() {
  try {
    const [suitePath, ...parts] = location.hash.slice(1).split("/");
    const suite = decodeURIComponent(suitePath);
    const table = parts.length ? decodeURIComponent(parts.join("/")) : undefined;
    const additionalViews = ["raw-results", "models", "master-comparison"];
    return { suite: suites.has(suite) || additionalViews.includes(suite) ? suite : "overview", table };
  } catch {
    return { suite: "overview" };
  }
}

function updateNavigation(id) {
  navLinks.forEach(link => {
    if (link.dataset.suite === id) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
  const suite = suites.get(id);
  const searchNames = {
    models: "Search models and checkpoints",
    "master-comparison": "Search models, runtimes, and workloads",
    intelligence: "Search intelligence benchmarks and capability grades"
  };
  const searchText = searchNames[id] ?? "Search tests and runtimes";
  searchLabel.textContent = searchText;
  searchInput.placeholder = searchText;
  if (id === "master-comparison") {
    methodology.href = `${repository}/blob/main/docs/master-comparison-methodology.md`;
    scriptLink.href = `${repository}/blob/main/benchmarks/bench-repo-context.py`;
  } else {
    methodology.href = suite?.methodology || methodologyIndex;
    scriptLink.href = suite && suite.id !== "overview" && suite.scripts?.length
      ? `#${suite.id}/evidence` : scriptIndex;
  }
}

function containsAll(text, terms) {
  const haystack = text.toLowerCase();
  return terms.every(term => haystack.includes(term));
}

function searchTables(terms) {
  return sourceSuites.map(suite => {
    const hits = suite.tables.map(table => {
      const metadata = `${suite.title} ${table.title} ${table.columns.join(" ")}`;
      const rows = containsAll(metadata, terms) ? table.rows : table.rows.filter(row =>
        containsAll(`${metadata} ${row.map(cell => cell.text).join(" ")}`, terms));
      return { table, rows };
    }).filter(hit => hit.rows.length);
    return { suite, hits };
  }).filter(group => group.hits.length);
}

function clearSearch() {
  searchInput.value = "";
  query = "";
  render();
}

function noMatches(message = "No results match your search.") {
  const empty = element("div", "empty-state");
  const clear = element("button", "clear-search", "Clear search");
  clear.type = "button";
  clear.addEventListener("click", () => {
    clearSearch();
    searchInput.focus();
  });
  empty.append(element("p", "", message), clear);
  return empty;
}

function resultSearch(terms) {
  const fragment = document.createDocumentFragment();
  const results = searchTables(terms);
  if (!results.length) {
    status.textContent = "No results match your search.";
    return noMatches();
  }
  const count = results.reduce((total, group) => total + group.hits.length, 0);
  const caption = `${count} matching ${count === 1 ? "table" : "tables"}`;
  fragment.append(element("p", "search-summary", caption));
  status.textContent = caption;
  for (const { suite, hits } of results) {
    const group = element("section", "search-suite");
    group.append(element("h2", "", suite.title));
    for (const { table, rows } of hits) group.append(comparison(suite, table, rows, "h3"));
    fragment.append(group);
  }
  return fragment;
}

function showRawResults(terms) {
  const fragment = document.createDocumentFragment();
  const heading = element("header", "suite-intro");
  heading.append(element("h2", "", "Raw results"),
    element("p", "", "Benchmark samples, transcripts, and runtime evidence."));
  fragment.append(heading);
  const rows = terms.length ? rawResults.rows.filter(row => containsAll(row.map(cell => cell.text).join(" "), terms)) : rawResults.rows;
  if (!rows.length) {
    status.textContent = "No raw results match your search.";
    fragment.append(noMatches());
  } else {
    status.textContent = `${rows.length} ${rows.length === 1 ? "artifact" : "artifacts"}`;
    fragment.append(comparison({ id: "raw-results" }, rawResults, rows, "h3"));
  }
  return fragment;
}

function gibibytes(bytes) {
  return `${sizeFormat.format(bytes / 1024 ** 3)} GiB`;
}

function modelLinks(title, links) {
  const section = element("section", "model-evidence");
  const list = element("ul");
  section.append(element("h3", "", title), list);
  for (const { label, url, bytes } of links) {
    const item = element("li");
    item.append(evidenceLink(label, url, true));
    if (Number.isFinite(bytes)) {
      item.append(element("span", "file-size", `${gibibytes(bytes)} · ${integerFormat.format(bytes)} bytes`));
    }
    list.append(item);
  }
  return section;
}

function modelDetail(model) {
  const article = element("article", "model-detail");
  article.id = `models/${model.id}`;
  const heading = element("header", "suite-intro");
  heading.append(evidenceLink("Back to model catalog", "#models"), element("h2", "", model.name));
  if (model.description) heading.append(element("p", "", model.description));
  article.append(heading);

  const diskSize = Number.isFinite(model.diskBytes)
    ? [...new Set([gibibytes(model.diskBytes), `${integerFormat.format(model.diskBytes)} bytes`, model.diskLabel])]
        .filter(Boolean).join(" · ")
    : model.diskLabel || "Not recorded";
  const facts = [
    ["Role", model.role],
    ["Type", model.type],
    ["Format", model.format],
    ["Quantization", model.quantization],
    ["Disk size", diskSize],
    ["Size basis", model.sizeBasis],
    ["Parameters", model.parameters],
    ["Context window", Number.isFinite(model.context) ? `${integerFormat.format(model.context)} tokens` : model.context],
    ["Revision", model.revision, "code"]
  ];
  const metadata = element("dl", "model-facts");
  for (const [label, value, tag] of facts) {
    if (value === undefined || value === null || value === "") continue;
    const pair = element("div");
    const definition = element("dd");
    if (tag) definition.append(element(tag, "", value));
    else definition.textContent = value;
    pair.append(element("dt", "", label), definition);
    metadata.append(pair);
  }
  article.append(metadata);

  for (const [title, links] of [
    ["Model files", model.files], ["Sources", model.sources], ["Benchmark evidence", model.benchmarks]
  ]) {
    if (links?.length) article.append(modelLinks(title, links));
  }
  status.textContent = model.name;
  return article;
}

function modelText(model) {
  return [
    model.id, model.name, model.role, model.type, model.format, model.quantization,
    model.diskLabel, model.sizeBasis, model.parameters, model.context, model.revision, model.description,
    Number.isFinite(model.diskBytes) ? gibibytes(model.diskBytes) : "",
    ...(model.files ?? []).map(file => file.label)
  ].join(" ");
}

function showModels(terms, id) {
  if (["idle", "loading"].includes(modelCatalog.state)) {
    status.textContent = "Loading model catalog…";
    return element("p", "state-message", status.textContent);
  }
  if (modelCatalog.state === "error") {
    status.textContent = "Model catalog could not be loaded.";
    const fallback = element("p", "state-message", `${status.textContent} `);
    fallback.append(evidenceLink("View the model manifest on GitHub", modelManifest));
    return fallback;
  }
  if (id && !terms.length) {
    const model = modelCatalog.models.find(item => item.id === id);
    if (model) return modelDetail(model);
    status.textContent = "This model is not in the catalog.";
    const missing = element("div", "empty-state");
    missing.append(element("p", "", status.textContent), evidenceLink("Browse model catalog", "#models"));
    return missing;
  }

  const fragment = document.createDocumentFragment();
  const heading = element("header", "suite-intro");
  heading.append(element("h2", "", "Model catalog"),
    element("p", "", "Open a model for its pinned files, weight quantization, disk size, and test results. Disk sizes are based on recorded file bytes and exclude runtime memory and KV cache."),
    evidenceLink("Compare decode speed across context windows", "#master-comparison"));
  fragment.append(heading);
  const visible = modelCatalog.models.filter(model => containsAll(modelText(model), terms));
  if (!visible.length) {
    status.textContent = terms.length ? "No models match your search." : "No models are recorded.";
    fragment.append(terms.length ? noMatches(status.textContent) : element("p", "state-message", status.textContent));
    return fragment;
  }
  const table = {
    title: "Model and checkpoint comparison",
    columns: ["Model", "Role", "Type", "Format", "Quantization", "Disk size (GiB)"],
    rows: visible.map(model => [
      { text: model.name, href: `#models/${encodeURIComponent(model.id)}` },
      ...[model.role, model.type, model.format, model.quantization].map(value => ({ text: value || "—" })),
      Number.isFinite(model.diskBytes)
        ? { text: sizeFormat.format(model.diskBytes / 1024 ** 3), sort: model.diskBytes }
        : { text: model.diskLabel || "Not recorded", sort: null }
    ])
  };
  status.textContent = `${visible.length} ${visible.length === 1 ? "model" : "models"}`;
  if (terms.length) fragment.append(element("p", "search-summary", status.textContent));
  const tableView = createTable(table, table.rows, "models/index");
  tableView.classList.add("model-index");
  fragment.append(tableView);
  return fragment;
}

async function loadModelCatalog() {
  modelCatalog.state = "loading";
  try {
    const response = await fetch("assets/model-catalog.json");
    if (!response.ok) throw new Error("Model catalog request failed");
    const data = await response.json();
    if (!Array.isArray(data.models)) throw new Error("Invalid model catalog data");
    modelCatalog = { state: "ready", models: data.models };
  } catch {
    modelCatalog.state = "error";
  }
  if (readRoute().suite === "models") {
    render();
    navigateToFragment();
  }
}

function comparisonCell(result, bestRate) {
  if (!result) return { text: "—", sort: null };
  const hasRate = Number.isFinite(result.decode);
  const text = hasRate ? rateFormat.format(result.decode) : "—";
  const tokens = typeof result.input === "number" ? integerFormat.format(result.input) : result.input;
  const input = tokens ? `Input ${tokens}` : "";
  const samples = Number.isFinite(result.samples) ? `n=${result.samples}` : "";
  return {
    text,
    sort: hasRate ? result.decode : null,
    rateMarker: hasRate && text === bestRate?.value ? bestRate.label : null,
    detail: [input, samples].filter(Boolean).join(" · "),
    note: result.note || result.cache,
    tooltip: [
      tokens ? `Input tokens ${tokens}` : "",
      samples ? `${result.samples} ${result.samples === 1 ? "sample" : "samples"}` : "",
      result.cache,
      result.note
    ].filter(Boolean).join(" · ")
  };
}

function bestDecodeRates(rows, tiers) {
  return tiers.map(tier => {
    const rates = rows.map(row => row.results[tier.id]?.decode).filter(Number.isFinite);
    if (!rates.length) return null;
    return { value: rateFormat.format(Math.max(...rates)), label: rates.length === 1 ? "Only rate" : "Best rate" };
  });
}

function showMasterComparison(terms, selectedCohort) {
  if (masterComparison.state === "error") {
    status.textContent = "Master comparison could not be loaded.";
    const fallback = element("p", "state-message", `${status.textContent} `);
    fallback.append(evidenceLink("View the benchmark reports on GitHub", `${repository}#benchmark-comparisons`));
    return fallback;
  }
  if (masterComparison.state !== "ready") {
    status.textContent = "Loading master comparison…";
    return element("p", "state-message", status.textContent);
  }

  const { intro, tiers: allTiers, cohorts, rows, recommendation } = masterComparison.data;
  const cohort = cohorts.find(item => item.id === selectedCohort);
  const tiers = cohort
    ? allTiers.filter(tier => rows.some(row => row.cohort === cohort.id && row.results[tier.id]))
    : allTiers;
  const fragment = document.createDocumentFragment();
  const heading = element("header", "suite-intro master-intro");
  heading.append(element("h2", "", "Master context comparison"), element("p", "", intro));
  const controls = element("div", "master-controls");
  const label = element("label", "", "Matched workload");
  label.htmlFor = "comparison-workload";
  const picker = element("select");
  picker.id = "comparison-workload";
  picker.setAttribute("aria-describedby", "comparison-workload-detail");
  for (const option of [{ id: "", label: "All workloads" }, ...cohorts]) {
    const choice = element("option", "", option.label);
    choice.value = option.id;
    picker.append(choice);
  }
  picker.value = cohort?.id ?? "";
  picker.addEventListener("change", () => {
    const suffix = picker.value ? `/${encodeURIComponent(picker.value)}` : "";
    history.replaceState(null, "", `#master-comparison${suffix}`);
    render();
    document.querySelector("#comparison-workload")?.focus({ preventScroll: true });
  });
  controls.append(label, picker);
  const explanation = element("p", "master-workload-detail",
    cohort ? [cohort.description, cohort.metrics].filter(Boolean).join(" ")
      : "Rows are grouped by workload. Sort a context column to rank runs within each group, or choose a workload to see only those runs.");
  explanation.id = "comparison-workload-detail";
  fragment.append(heading, controls, explanation);
  const groups = (cohort ? [cohort] : cohorts).map(item => ({
    label: cohort ? "" : item.label,
    rows: rows.filter(row => row.cohort === item.id && containsAll([
      row.model, row.run, row.host, row.note, item.label, item.description,
      ...tiers.flatMap(tier => {
        const result = row.results[tier.id];
        return result ? [tier.label, result.input, result.cache, result.note] : [];
      })
    ].join(" "), terms))
  })).filter(group => group.rows.length);
  const visibleCount = groups.reduce((count, group) => count + group.rows.length, 0);
  if (!visibleCount) {
    status.textContent = "No benchmark runs match your search.";
    fragment.append(noMatches(status.textContent));
    return fragment;
  }

  function comparisonRow(row, bestRates) {
    const modelCell = { text: row.model, recommended: row.id === recommendation?.rowId };
    if (row.modelId) modelCell.href = `#models/${encodeURIComponent(row.modelId)}`;
    return [
      modelCell,
      { text: row.run, note: row.note },
      { text: row.host },
      ...tiers.map((tier, index) => comparisonCell(row.results[tier.id], bestRates[index])),
      { text: "", links: [row.source, ...(row.additionalSources ?? []), row.method].filter(Boolean), forRow: `${row.model}, ${row.run}, ${row.host}` }
    ];
  }

  const columns = ["Model", "Configuration", "Host", ...tiers.map(tier => `${tier.label}\n(tok/s)`), "Evidence"];
  const tableGroups = groups.map(group => {
    const bestRates = bestDecodeRates(group.rows, tiers);
    return { label: group.label, rows: group.rows.map(row => comparisonRow(row, bestRates)) };
  });
  const table = {
    title: "Decode speed by context tier",
    columns,
    rows: tableGroups.flatMap(group => group.rows),
    groups: tableGroups,
    rowHeaders: true,
    evidenceColumn: columns.length - 1
  };
  status.textContent = `${visibleCount} benchmark ${visibleCount === 1 ? "run" : "runs"}`;
  const caption = element("p", "master-legend",
    `${status.textContent} · Best rate marks the fastest visible runs in each workload, including displayed ties. Only rate marks a lone measurement. Current best marks the verified Hermes choice. n is the sample count. A dash marks an unmeasured tier. Scroll horizontally to see every tier.`);
  const tableView = createTable(table, table.rows, `master-comparison/${cohort?.id ?? "all"}`);
  tableView.classList.add("master-table");
  fragment.append(caption, tableView);
  return fragment;
}

async function loadMasterComparison() {
  masterComparison.state = "loading";
  try {
    const response = await fetch("assets/master-comparison.json");
    if (!response.ok) throw new Error("Master comparison request failed");
    const data = await response.json();
    if (![data.tiers, data.cohorts, data.rows].every(Array.isArray)) throw new Error("Invalid master comparison data");
    masterComparison = { state: "ready", data };
  } catch {
    masterComparison.state = "error";
  }
  const suite = readRoute().suite;
  if (suite === "master-comparison") render();
  else if (suite === "overview") renderRecommendation(suite);
}

function renderRecommendation(suite) {
  const recommendation = masterComparison.data?.recommendation;
  recommendationPanel.hidden = !recommendation || !["overview", "master-comparison"].includes(suite);
  if (recommendationPanel.hidden || recommendationPanel.hasChildNodes()) return;

  const heading = element("p", "recommendation-label", "Current best model");
  heading.id = "current-best-heading";
  const reasons = element("ul", "recommendation-reasons");
  for (const reason of recommendation.reasons) {
    const item = element("li");
    const explanation = element("p", "", `${reason.text} `);
    explanation.append(evidenceLink(reason.source.label, reason.source.url));
    item.append(element("strong", "", reason.title), explanation);
    reasons.append(item);
  }
  const footer = element("div", "recommendation-footer");
  const profile = element("p", "recommendation-profile", "Hermes profile ");
  profile.append(element("code", "", recommendation.profile));
  const links = element("div", "recommendation-links");
  links.append(...recommendation.links.map(link => evidenceLink(link.label, link.url)));
  footer.append(profile, links);
  recommendationPanel.append(
    heading,
    element("p", "recommendation-title", recommendation.name),
    element("p", "recommendation-config", recommendation.configuration),
    element("p", "recommendation-summary", recommendation.summary),
    reasons,
    footer
  );
}

function qwen4RuntimeComparison(apple, windows) {
  const region = element("section", "chart-card");
  region.id = "qwen4-platforms";
  const top = element("div", "chart-card-head");
  const link = evidenceLink("See individual results", "#intelligence/qwen4-cuda-update");
  top.append(element("h3", "", "Qwen4 · Accuracy and speed by system"), link);
  const controls = element("div", "chart-controls");
  const view = element("div", "dashboard-primary");
  view.setAttribute("aria-live", "polite");
  function picker(name, list) {
    const label = element("label", "chart-select");
    const select = document.createElement("select");
    for (const value of list) select.add(new Option(value, value));
    label.append(element("span", "", name), select);
    controls.append(label);
    select.addEventListener("change", draw);
    return select;
  }
  const platform = picker("Hardware", ["Windows 3090", "Mac"]);
  const effort = picker("Reasoning", ["Low", "Off", "High"]);
  const measure = picker("Compare with accuracy", ["Median decode", "First visible answer", "Total request time"]);
  const notes = element("p", "chart-explanation");
  function meter(value, max, caption, speed) {
    const box = element("div", speed ? "chart-meter speed-meter" : "chart-meter");
    const track = element("div", "chart-meter-track");
    track.setAttribute("aria-hidden", "true");
    const fill = element("span", "chart-meter-fill");
    fill.style.width = (100 * value / max) + "%";
    track.append(fill);
    box.append(element("strong","",caption), track);
    return box;
  }
  function draw() {
    const pc = platform.value === "Windows 3090";
    const table = pc ? windows : apple;
    link.href = "#intelligence/" + table.id;
    const index = measure.selectedIndex;
    const unit = ["tok/s", "s", "min"][index];
    const metric = (pc ? 5 : 4) + index;
    const rows = table.rows.filter(row => row[2].text === effort.value);
    const max = Math.max(1, ...rows.map(row => row[metric].sort));
    const ceiling = max > 50 ? Math.ceil(max / 50) * 50 : Math.ceil(max * 10) / 10;
    view.replaceChildren();
    for (const letter of ["A", "B"]) {
      const name = platform.value + " " + letter;
      const host = element("div", "reasoning-bars");
      host.append(element("h4", "", name));
      const subset = rows.filter(row => row[0].text === name);
      if (subset.length) {
        const header = element("div", "reasoning-bar-head");
        for (const label of ["Runtime", "Correct / 54", measure.value + " (" + unit + ")"])
          header.append(element("span", "", label));
        host.append(header);
      } else {
        host.append(element("p", "chart-explanation", "No verified " + effort.value + " panel on this system for these builds."));
      }
      subset.sort((a,b) => b[3].sort-a[3].sort || a[pc ? 7 : 6].sort-b[pc ? 7 : 6].sort);
      for (const row of subset) {
        const item = element("div", "reasoning-bar-row");
        const score = row[3], timing = row[metric];
        const runtime = element("strong", "", row[1].text);
        runtime.style.overflowWrap = "anywhere";
        const detail = element("div", "reasoning-bar-detail", score.detail + " · " + row[pc ? 8 : 7].text + " blank");
        item.append(runtime, meter(score.sort,54,score.text,false), meter(timing.sort,ceiling,timing.text+" "+unit,true), detail);
        host.append(item);
      }
      view.append(host);
    }
    notes.textContent = "Both panels share a 0–" + ceiling + " " + unit + " scale. " +
      (index === 0 ? "Higher decode is faster. Reasoning tokens count toward speed. " : "Shorter times are faster. ") +
      (pc ? "The weights and memory layouts differ. Only complete panels appear. Seppia stopped early on B." :
        "The oMLX reader was adapted for MXFP4. Its Medium setting repeated High. tqLLM requested Low but verified only that reasoning was active. Decode timing methods differ.");
  }
  region.append(top, element("p", "chart-explanation",
    "One point per correct answer across 54 selected questions, including four code tests. Ranked by score, then total request time. These direct calls measure a different workload from the Hermes tasks."), controls, view, notes);
  draw();
  return region;
}

function glimmerWaitComparison(timing, pilot) {
  const region = element("section", "chart-card");
  region.id = "glimmer-first-answer";
  const head = element("div", "chart-card-head");
  head.append(element("h3", "", "Glimmer on Mac · How soon can you read the first answer?"),
    evidenceLink("See the three builds and raw measurements", timing.source, true));
  const controls = element("div", "chart-controls");
  const grid = element("div", "dashboard-primary");
  grid.setAttribute("aria-live", "polite");
  const select = (caption, choices, initial) => {
    const label = element("label", "chart-select");
    const input = document.createElement("select");
    for (const [name, value] of choices) input.add(new Option(name, value, false, value === initial));
    label.append(element("span", "", caption), input);
    controls.append(label);
    return input;
  };
  const sizes = [...new Set(timing.rows.map(r => r[1].sort))].sort((a,b) => a-b);
  const size = select("Input tokens", sizes.map(n => [n.toLocaleString("en-US"), String(n)]),
    String(sizes.find(n => n >= 16000) ?? sizes[0]));
  const cycle = select("Prompt", [["Fresh","Fresh"],["Immediate repeat","Repeat"]], "Fresh");
  function metric(value, ceiling, label) {
    const box = element("div", "chart-meter");
    if (value == null) {
      box.append(element("span", "reasoning-bar-unmeasured", "Pending"));
      return box;
    }
    const track = element("div", "chart-meter-track");
    track.setAttribute("aria-hidden","true");
    const fill = element("span", "chart-meter-fill");
    fill.style.width = (100 * value / ceiling) + "%";
    track.append(fill);
    box.append(element("strong","",label), track);
    return box;
  }
  function update() {
    grid.replaceChildren();
    const rows = timing.rows.filter(row => String(row[1].sort) === size.value && row[2].text === cycle.value);
    const ceiling = Math.max(1,Math.ceil(Math.max(...rows.flatMap(row => row.slice(3,6).map(c => c.sort || 0)))));
    for (const row of rows) {
      const bars = element("div", "reasoning-bars");
      const title = element("div", "reasoning-bar-head");
      title.append(element("strong","",row[0].text), element("span","","First visible (s)"), element("span","","Pilot (/54)"));
      bars.append(title);
      for (const [i, name] of ["1.9.1","PR disabled","PR enabled"].entries()) {
        const item = element("div", "reasoning-bar-row");
        const score = pilot.rows.find(p => p[0].text === row[0].text && p[1].text === name)?.[2];
        const t = row[i+3];
        item.append(element("strong","",name), metric(t.sort,ceiling,t.text),
          metric(score?.sort,1,score?.text));
        bars.append(item);
      }
      const diff = row[6].sort;
      const info = element("div","chart-point-summary");
      info.append(element("strong","",diff == null ? "Waiting for both PR runs" :
        Math.abs(diff).toFixed(1) + "% " + (diff >= 0 ? "less" : "more") + " time with INT8 prefill"),
        element("span","","Wait scale 0–" + ceiling + " s · shorter is faster"));
      bars.append(info);
      grid.append(bars);
    }
  }
  for (const input of [size,cycle]) input.addEventListener("change", update);
  region.append(head,element("p","chart-explanation",
    "With a fresh 16K prompt, INT8 prefill saved about 10 seconds on both Macs. Repeating the same prompt saved little. Compare the two PR settings to isolate the change."),controls,grid,
    element("p","chart-explanation","Wait is the median of three exact retrievals at Low reasoning. The separate 54-question pilot awards one point per correct answer. Pilot scores stay fixed when you change the prompt length."));
  update();
  return region;
}

function reasoningComparison(table) {
  const region = element("section", "chart-card");
  region.id = "qwen4-reasoning-comparison";
  const head = element("div", "chart-card-head");
  head.append(element("h3", "", "Qwen4 on RTX 3090 · What does faster decoding cost in accuracy?"),
    evidenceLink("See all 54 cases per run", table.source, true));
  const controls = element("div", "chart-controls");
  const picker = element("label", "chart-select");
  const select = document.createElement("select");
  for (const name of ["Off", "Low", "High"]) select.add(new Option(name, name, false, name === "Low"));
  picker.append(element("span", "", "Reasoning effort"), select);
  controls.append(picker);
  const grid = element("div", "dashboard-primary");
  grid.setAttribute("aria-live", "polite");
  const ceiling = Math.ceil(Math.max(...table.rows.flatMap(row => [row[5].sort, row[6].sort])) / 100) * 100;
  function meter(cell, max, speed) {
    const el = element("div", speed ? "chart-meter speed-meter" : "chart-meter");
    const track = element("div", "chart-meter-track");
    track.setAttribute("aria-hidden", "true");
    const fill = element("span", "chart-meter-fill");
    fill.style.width = (100 * cell.sort / max) + "%";
    track.append(fill);
    el.append(element("strong", "", cell.text), track);
    return el;
  }
  function update() {
    grid.replaceChildren();
    for (const row of table.rows.filter(r => r[1].text === select.value)) {
      const bars = element("div", "reasoning-bars");
      const header = element("div", "reasoning-bar-head");
      header.append(element("strong", "", row[0].text), element("span", "", "Correct (/54)"),
        element("span", "", "Sustained decode (tok/s)"));
      bars.append(header);
      for (const [i, name] of ["Control", "Hybrid"].entries()) {
        const bar = element("div", "reasoning-bar-row");
        bar.append(element("strong", "", name), meter(row[2+i], 54, false), meter(row[5+i], ceiling, true));
        bars.append(bar);
      }
      const change = row[3].sort - row[2].sort;
      const score = change === 0 ? "the same score" : Math.abs(change) + (change > 0 ? " more" : " fewer") + " correct";
      const summary = element("div", "chart-point-summary");
      summary.append(element("strong", "", "Hybrid · " + score + " · " + (row[6].sort / row[5].sort).toFixed(2) + "× decode speed"),
        element("span", "", "All 54 requests · " + row[7].text + " min control · " + row[8].text + " min hybrid"));
      bars.append(summary);
      grid.append(bars);
    }
  }
  select.addEventListener("change", update);
  update();
  region.append(head, element("p", "chart-explanation",
    "Control runs llamAmpere with Xylolabs. Hybrid runs qwen4_fast with DFlash2. Each correct answer earns one point. These are direct model calls. Medium rendered as High."), controls, grid,
    element("p", "chart-explanation", "Both PCs repeated the same questions. Speed bars share a 0–" + ceiling + " tok/s scale and include reasoning and unsuccessful attempts."));
  return region;
}


function runtimeCheckChart(windows, apple, splash, seppia, currentMac, currentPC, fixedMac, splash193) {
  const region = element("section", "chart-card");
  region.id = "runtime-checks-dec24";
  const head = element("div", "chart-card-head");
  const title = element("h3");
  const link = evidenceLink("View measurements", "#intelligence/ninfer-effort");
  head.append(title, link);
  const controls = element("div", "chart-controls");
  const picker = element("label", "chart-select");
  const select = document.createElement("select");
  if (splash193) select.add(new Option("M5 Pro B · Splash 1.9.3 · 13 GiB", "splash193"));
  if (currentMac) select.add(new Option("M5 Pro · Splash 1.9.2 · 13 GiB", "splash192"));
  if (fixedMac) select.add(new Option("M5 Pro · Splash 1.9.1 · 13 GiB", "fixed191"));
  if (currentPC) select.add(new Option("RTX 3090 B · Seppia 0.8.5", "seppia085"));
  if (splash) select.add(new Option("M5 Pro · Splash 1.9.1 · automatic", "splash"));
  if (seppia) select.add(new Option("RTX 3090 B · Seppia 0.8.4", "seppia"));
  select.add(new Option("RTX 3090 · Qwen4 on NInfer", "effort"));
  select.add(new Option("M5 Pro · Glimmer prompt processing", "prefill"));
  picker.append(element("span", "", "Compare"), select);
  controls.append(picker);
  const chart = element("div", "dashboard-primary");
  chart.setAttribute("aria-live", "polite");
  const caption = element("p", "chart-explanation");
  function meter(cell, max, second) {
    const box = element("div", second ? "chart-meter speed-meter" : "chart-meter");
    const track = element("div", "chart-meter-track");
    track.setAttribute("aria-hidden", "true");
    const fill = element("span", "chart-meter-fill");
    fill.style.width = (100 * cell.sort / max) + "%";
    track.append(fill);
    box.append(element("strong", "", cell.text), track);
    return box;
  }
  function draw() {
    const macEffort = ["fixed191", "splash", "splash192", "splash193"].includes(select.value);
    const pc = select.value === "effort";
    const cuda = select.value === "seppia" || select.value === "seppia085";
    const reasoning = macEffort || pc || cuda;
    const data = { splash193, fixed191: fixedMac, splash192: currentMac, seppia085: currentPC, splash, seppia,
      effort: windows, prefill: apple }[select.value];
    const y = reasoning ? 3 : 4;
    const maxLeft = reasoning ? 54 : Math.ceil(Math.max(...data.rows.map(r => r[2].sort)) / 100) * 100;
    const maxRight = Math.ceil(Math.max(...data.rows.map(r => r[y].sort)));
    title.textContent = reasoning ? "Does extra reasoning earn its time?" : "Where does the Neural Engine save time?";
    link.href = "#intelligence/" + data.id;
    chart.replaceChildren();
    for (const host of new Set(data.rows.map(row => row[0].text))) {
      const rows = data.rows.filter(row => row[0].text === host);
      const panel = element("div", "reasoning-bars");
      const header = element("div", "reasoning-bar-head");
      header.append(element("strong", "", host), element("span", "", reasoning ? "Correct (/54)" : "Prompt (tok/s)"),
        element("span", "", reasoning ? "Time (min)" : "Decode (tok/s)"));
      panel.append(header);
      for (const row of rows) {
        const bar = element("div", "reasoning-bar-row");
        bar.append(element("strong", "", reasoning ? row[1].text : (row[1].text === "GPU only" ? "GPU" : "Mixed")),
          meter(row[2], maxLeft, false), meter(row[y], maxRight, true));
        panel.append(bar);
      }
      const note = element("div", "chart-point-summary");
      if (macEffort || cuda) {
        const off = rows.find(r => r[1].text === "Off");
        const best = rows.reduce((a,b) => b[2].sort > a[2].sort ||
          (b[2].sort === a[2].sort && b[3].sort < a[3].sort) ? b : a);
        const gain = best[2].sort - off[2].sort;
        const minutes = best[3].sort - off[3].sort;
        note.append(element("strong", "", best[1].text + " · " + best[2].text + " of 54 correct"),
          element("span", "", best === off ? "Off led on accuracy or tied with less time." :
            (gain ? "+" + gain + " correct" : "Same score") + " vs Off · " +
            Math.abs(minutes).toFixed(2) + (minutes < 0 ? " min saved" : " min longer")));
      } else if (pc) {
        const off = rows.find(r => r[1].text === "Off");
        const high = rows.find(r => r[1].text === "High");
        const extra = high[2].sort - off[2].sort;
        note.append(element("strong", "", "High vs Off · " + (extra ? (extra > 0 ? "+" : "") + extra + " correct" : "same total correct")),
          element("span", "", (high[3].sort - off[3].sort).toFixed(2) + " additional minutes · " +
            off[4].text + "/4 to " + high[4].text + "/4 coding checks · " + high[0].detail));
      } else {
        const gpu = rows.find(r => r[1].text === "GPU only");
        const mixed = rows.find(r => r[1].text !== "GPU only");
        note.append(element("strong", "", (gpu[3].sort - mixed[3].sort).toFixed(2) + " s saved on the prompt"),
          element("span", "", "First Neural Engine setup took " + mixed[5].text + " s. All records were present, with extra text."));
      }
      panel.append(note);
      chart.append(panel);
    }
    caption.textContent = select.value === "splash193" ?
      "Mac B · Qwen4 with Splash 1.9.3. Low passed 47 of 54 cases, one fewer than 1.9.2. Its median first visible text arrived in 0.816 s versus 0.989 s. Each correct answer earns one point. Medium uses High. One run per effort." :
      select.value === "fixed191" ?
      "Qwen4 · Splash 1.9.1 with a 13 GiB expert cache. The same cache on 1.9.2 gave more correct answers on Low on each Mac, despite slower median decode. Each correct answer earns one point. Medium renders as High." :
      select.value === "splash192" ?
      "Qwen4 · Splash 1.9.2. Low earned 48 of 54 points on each Mac. Two unanswered questions used about two-thirds of the time. All 12 Hermes tasks passed separately. Medium renders as High. Each correct answer earns one point." :
      select.value === "seppia085" ?
      "Qwen4 · Seppia 0.8.5. Low and High earned 48 of 54 points each. Low finished 64 seconds sooner. All pass and miss outcomes matched 0.8.4. The original Hermes coding file still needs review. Medium renders as High." : cuda ?
      "Qwen4 · Seppia 0.8.4 with GPU and system memory. Each correct answer earns one point. Low and High solved the same 48 questions. Low finished 52 seconds sooner. High repeated one wrong answer until the token limit. The seven Hermes tasks have separate scores." : macEffort ?
      "Qwen4 · oMLX 0.8.9 and Splash 1.9.1 with DFlash2. One point per correct answer. Time includes misses. Medium renders as High. Low matched or beat High on both Macs. Mac B’s High delegation stopped on repetitive reasoning. A separate diagnostic passed." : pc ?
      "NInfer 0.28.0 · One point per accepted answer. Shorter time is better. Compare efforts within each PC because memory settings differed. Medium uses High. The seven Hermes workflows are graded separately." :
      "Nanoattention · Mixed uses GPU and Neural Engine. Medians of three trials with the same 1,368-token input. Processing the prompt got faster. Generating the answer stayed near 18 tok/s.";
  }
  select.addEventListener("change", draw);
  region.append(head, controls, chart, caption);
  draw();
  return region;
}


function renderIntelligenceLanding(suite) {
  const data = suites.get("intelligence");
  intelligenceLanding.hidden = !data || !["overview", "master-comparison"].includes(suite) || Boolean(query.trim());
  if (intelligenceLanding.hidden) return;
  if (intelligenceLanding.dataset.view === suite && intelligenceLanding.hasChildNodes()) return;
  intelligenceLanding.dataset.view = suite;
  intelligenceLanding.replaceChildren();

  const heading = element("h2", "", suite === "overview" ? "Intelligence and real-world capability" : "Intelligence benchmarks");
  heading.id = "intelligence-landing-heading";
  const links = element("nav", "intelligence-discovery-links");
  links.setAttribute("aria-label", "Intelligence benchmark evidence");
  links.append(evidenceLink("Matched reasoning table", "#intelligence/matched-reasoning-pilot"),
    evidenceLink("Mac · Mistral 5", "#architecture-sweep/mistral-5-nano-95b-with-oxil"),
    evidenceLink("Mac · Five updates", "#architecture-sweep/five-inference-changes-on-m5-pro"),
    evidenceLink("Mac · Unsloth v3.5", "#architecture-sweep/unsloth-dynamic-v3-5-on-splash"),
    evidenceLink("Mac · OXIL memory and SSD", "#architecture-sweep/oxil-hyprex-on-swift-qwen4"),
    evidenceLink("RTX 3090 · Seppia effort", "#intelligence/seppia-084-effort"),
    evidenceLink("RTX 3090 · Seppia task grades", "#intelligence/seppia-084-hermes"),
    evidenceLink("RTX 3090 · Seppia 54 cases", "#intelligence/seppia-084-cases"),
    evidenceLink("RTX 3090 · Seppia memory", "#intelligence/seppia-084-placement"),
    evidenceLink("RTX 3090 · Seppia releases", "#intelligence/seppia-builds"),
    evidenceLink("RTX 3090 · Seppia speed probes", "#intelligence/seppia-084-probes"),
    evidenceLink("Mac · Qwen4 reasoning", "#intelligence/splash-effort"),
    evidenceLink("Mac · Hermes by effort", "#intelligence/splash-effort-tasks"),
    evidenceLink("Mac · Scores by question set", "#intelligence/splash-effort-subsets"),
    evidenceLink("Mac · 54 cases", "#intelligence/splash-effort-cases"),
    evidenceLink("RTX 3090 · NInfer effort", "#intelligence/ninfer-effort"),
    evidenceLink("RTX 3090 · Hermes grades", "#intelligence/ninfer-hermes"),
    evidenceLink("RTX 3090 · 54 cases", "#intelligence/ninfer-cases"),
    evidenceLink("RTX 3090 · NInfer memory", "#intelligence/ninfer-placement"),
    evidenceLink("RTX 3090 · NInfer code speed", "#intelligence/ninfer-code-probes"),
    evidenceLink("Mac · Neural Engine vs GPU", "#intelligence/apple-nanoattention-glimmer"),
    evidenceLink("Mac · DFlash2 replay", "#intelligence/apple-dflash-replay"),
    evidenceLink("Mac · Gemma and AtomicChat", "#intelligence/apple-hermes-tasks"),
    evidenceLink("Mac · Reasoning controls", "#intelligence/apple-reasoning-controls"),
    evidenceLink("Mac · Qwen4 quants", "#intelligence/apple-qwen4-quants"),
    evidenceLink("Mac · 95B memory", "#intelligence/apple-nemochonk"),
    evidenceLink("Mac · Missed questions", "#intelligence/apple-pilot-misses"),
    evidenceLink("Hermes · Native checks", "#intelligence/apple-native-followup"),
    evidenceLink("Mac · Bienenelfe vs Qwen4", "#intelligence/apple-bienenelfe-low"),
    evidenceLink("Mac · Splash pilot", "#intelligence/apple-splash-pilot"),
    evidenceLink("Hermes · Splash tasks", "#intelligence/apple-splash-hermes"),
    evidenceLink("Mac · Short streams", "#intelligence/apple-off-stream"),
    evidenceLink("Core ML · Neural Engine", "#intelligence/apple-expert-plan"),
    evidenceLink("Sushi · KV cache", "#intelligence/apple-sushi"),
    evidenceLink("Methods and fixes · Dec 24", "https://github.com/Marslauncher/hermes-local-ai-benchmarking/blob/main/docs/dec24-apple.md"),
    evidenceLink("Mac · Qwen4 reasoning", "#intelligence/apple-qwen4-pilot"),
    evidenceLink("oMLX · workflow grades", "#intelligence/omlx-workflows"),
    evidenceLink("oMLX · retrieval", "#intelligence/omlx-recall"),
    evidenceLink("RTX 3090 · Hermes and memory", "#intelligence/windows-dec23-native"),
    evidenceLink("RTX 3090 · task deductions", "#intelligence/windows-dec23-tasks"),
    evidenceLink("Glimmer · first answer", "#intelligence/glimmer-wait"),
    evidenceLink("Glimmer · scores and coding", "#intelligence/glimmer-compact"),
    evidenceLink("RTX 3090 · new runtimes", "#intelligence/qwen4-cuda-update"),
    evidenceLink("Qwen4 · conversation reuse", "#intelligence/qwen4-turn-reuse"),
    evidenceLink("Mac · Glimmer in Hermes", "#intelligence/glimmer-hermes-effort"),
    evidenceLink("RTX 3090 · reasoning and speed", "#intelligence/qwen4-fast-reasoning"),
    evidenceLink("Qwen4 Low · speed and accuracy", "#intelligence/qwen4-fast-low"),
    evidenceLink("Hybrid vs control in Hermes", "#intelligence/qwen4-fast-low-tasks"),
    evidenceLink("400–500 tok/s replay", "#intelligence/qwen4-fast-low-speed"),
    evidenceLink("RTX 3090 rerun", "#intelligence/qwen4-pinned"),
    evidenceLink("Qwen4 Hermes grades", "#intelligence/qwen4-pinned-tasks"),
    evidenceLink("Uncached coding speed", "#intelligence/qwen4-pinned-speed"),
    evidenceLink("54 cases · 32K output", "#intelligence/extended-pilot"),
    evidenceLink("RTX 3090 accuracy and time", "#intelligence/windows-final-pilot"),
    evidenceLink("Hermes completion and grades", "#intelligence/windows-final-workflows"),
    evidenceLink("Task evidence by setting", "#intelligence/windows-final-tasks"),
    evidenceLink("Qwen4 on RTX 3090", "#intelligence/qwen4-windows-workflows"),
    evidenceLink("Cascade-3 repeat trials", "#intelligence/cascade-repeats"),
    evidenceLink("Qwen4 coding and delegation", "#intelligence/qwen4-native-32k"),
    evidenceLink("Glimmer Low vs Medium", "#intelligence/glimmer-native-20g"),
    evidenceLink("Cascade-3 workflows", "#intelligence/cascade-native-32k"),
    evidenceLink("Question diagnostics", "#intelligence/qwen4-wording"),
    evidenceLink("RTX 3090 coding speed", "#intelligence/qwen4-3090-speed"),
    evidenceLink("Cascade-3 answer limits", "#intelligence/cascade-completion"),
    evidenceLink("Native Hermes grades", "#intelligence/native-hermes-intelligence"),
    evidenceLink("Scoring and interpretation", `${repository}/blob/main/docs/benchmark-score-interpretation.md`, true),
    evidenceLink("Runtime qualification status", "#intelligence/daily-runtime-qualification-progress"),
    evidenceLink("Source updates", "#intelligence/runtime-refresh"));
  const currentLinks = element("nav", "intelligence-discovery-links");
  currentLinks.setAttribute("aria-label", "Qwen4 and Muse release comparisons");
  const releases = [
    ["Mac B · Muse b13801 vs b13833", "muse30-pilot"],
    ["Mac B · Muse b13833 Hermes tasks", "muse30-native"],
    ["Mac B · Muse b13833 case outcomes", "muse30-cases"],
    ["Mac B · Muse b13833 synthetic checks", "muse30-probes"],
    ["Mac B · llama.cpp b13815 vs b13857", "llama01-pilot"],
    ["Mac B · llama.cpp b13801 vs b13815", "llama30-pilot"],
    ["Mac B · b13815 Hermes tasks", "llama30-native"],
    ["Mac B · b13815 case outcomes", "llama30-cases"],
    ["Mac B · b13815 short generation", "llama30-probes"],
    ["Mac B · Muse and Qwen4 Low", "muse29-pilot"],
    ["Mac B · Low by dataset", "muse29-datasets"],
    ["Mac B · Muse case outcomes", "muse29-cases"],
    ["Mac B · llama.cpp b13731 vs b13801", "llama29-pilot"],
    ["Mac B · Hermes task times", "llama29-native"],
    ["Mac B · 162 case outcomes", "llama29-cases"],
    ["Mac B · short generation", "llama29-probes"],
    ["Mac B · Splash 1.9.1–1.9.3", "splash-193-compare"],
    ["Mac B · edits and memory", "splash-193-checks"],
    ["Mac B · 1.9.3 reasoning", "splash-193-effort"],
    ["Mac B · 1.9.3 Hermes", "splash-193-effort-tasks"],
    ["Mac B · 1.9.3 datasets", "splash-193-effort-subsets"],
    ["Mac B · 1.9.3 cases", "splash-193-effort-cases"],
    ["Mac · llama.cpp Hermes checks", "llama27-native"],
    ["Mac · llama.cpp accuracy", "llama27-pilot"],
    ["Mac · llama.cpp datasets", "llama27-subsets"],
    ["Mac · llama.cpp short probes", "llama27-speed"],
    ["Mac · matched Splash releases", "splash-fixed-cache"],
    ["Mac · matched Hermes and memory", "splash-fixed-tasks"],
    ["Mac · High medians", "splash-high-repeat"],
    ["Mac · 24 High tasks", "splash-high-trials"],
    ["Mac · 1.9.1 fixed cache cases", "splash-191-fixed-cases"],
    ["Qwen4 Low · prior controls", "qwen4-low-versions"],
    ["Mac · Splash 1.9.2", "splash-192-effort"],
    ["Mac · Hermes tasks", "splash-192-effort-tasks"],
    ["Mac · code edits", "splash-192-edits"],
    ["Mac · dataset scores", "splash-192-effort-subsets"],
    ["Mac · 54 cases", "splash-192-effort-cases"],
    ["RTX 3090 · Seppia 0.8.5", "seppia-085-effort"],
    ["RTX 3090 · Hermes grades", "seppia-085-hermes"],
    ["RTX 3090 · 54 cases", "seppia-085-cases"],
    ["RTX 3090 · placement", "seppia-085-placement"]
  ];
  for (const [label, id] of releases) {
    if (data.tables.some(t => t.id === id)) currentLinks.append(evidenceLink(label, "#intelligence/" + id));
  }
  intelligenceLanding.append(heading);
  if (currentLinks.childElementCount) {
    currentLinks.prepend(links.firstElementChild);
    if (data.tables.some(t => t.id === "muse30-pilot")) {
      currentLinks.append(evidenceLink("Muse release comparison and grading", repository + "/blob/main/docs/dec30-muse-pilot.md", true));
    }
    if (data.tables.some(t => t.id === "llama01-pilot")) {
      currentLinks.append(evidenceLink("Qwen4 XL January 1 comparison and grading", repository + "/blob/main/docs/jan01-llama-matched.md", true));
    }
    if (data.tables.some(t => t.id === "llama30-pilot")) {
      currentLinks.append(evidenceLink("Qwen4 XL release comparison and grading", repository + "/blob/main/docs/dec30-llama-matched.md", true));
    }
    if (data.tables.some(t => t.id === "muse29-pilot")) {
      currentLinks.append(evidenceLink("Muse pilot method and grading", repository + "/blob/main/docs/dec29-muse-pilot.md", true));
    }
    if (data.tables.some(t => t.id === "llama29-pilot")) {
      currentLinks.append(evidenceLink("Qwen4 XL method and tqLLM support", repository + "/blob/main/docs/dec29-llama-matched.md", true));
    }
    if (data.tables.some(t => t.id === "splash-193-compare")) {
      currentLinks.append(evidenceLink("Splash 1.9.3 method", repository + "/blob/main/docs/dec28-splash-193.md", true));
    }
    currentLinks.append(evidenceLink("Dec 25 method", repository + "/blob/main/docs/dec25-evening.md", true));
    const history = element("details", "intelligence-history");
    history.append(element("summary", "", "Earlier releases, other models and scoring guides"), links);
    intelligenceLanding.append(currentLinks, history);
  } else {
    intelligenceLanding.append(links);
  }
  if (suite === "overview") {
    intelligenceLanding.append(element("p", "intelligence-landing-description", "Compare exact test accuracy, sustained generated-token speed and objective task results across the standalone fleet."));
    const latestPC = data.tables.find(t => t.id === "ninfer-effort");
    const latestMac = data.tables.find(t => t.id === "apple-nanoattention-glimmer");
    const latestEfforts = data.tables.find(t => t.id === "splash-effort");
    const latestSeppia = data.tables.find(t => t.id === "seppia-084-effort");
    const splash193 = data.tables.find(t => t.id === "splash-193-effort");
    const fixedMac = data.tables.find(t => t.id === "splash-191-fixed");
    const currentMac = data.tables.find(t => t.id === "splash-192-effort");
    const currentPC = data.tables.find(t => t.id === "seppia-085-effort");
    if (latestPC && latestMac) intelligenceLanding.append(
      runtimeCheckChart(latestPC, latestMac, latestEfforts, latestSeppia, currentMac, currentPC, fixedMac, splash193));
    const apple = data.tables.find(t => t.id === "apple-qwen4-pilot");
    const cuda = data.tables.find(t => t.id === "qwen4-cuda-update");
    if (apple && cuda) intelligenceLanding.append(qwen4RuntimeComparison(apple, cuda));
    const wait = data.tables.find(t => t.id === "glimmer-wait");
    const pilot = data.tables.find(t => t.id === "glimmer-compact");
    if (wait && pilot) intelligenceLanding.append(glimmerWaitComparison(wait, pilot));
    const reasoning = data.tables.find(t => t.id === "qwen4-fast-reasoning");
    if (reasoning) intelligenceLanding.append(reasoningComparison(reasoning));
    window.renderBenchmarkDashboard(intelligenceLanding, data, suites.get("overview"));
  } else {
    const coverage = data.tables.find(table => table.id === "matched-reasoning-pilot")?.coverage;
    if (coverage) intelligenceLanding.append(element("p", "intelligence-coverage-summary",
      `${coverage.current_statuses.measured ?? 0} of ${coverage.current_cells} exact reasoning cells measured. Open the overview for charts and interpretation.`));
    intelligenceLanding.append(evidenceLink("View interactive charts", "#overview"));
  }
}

function tableChooser(suite, selected) {
  const region = element("div", "suite-table-chooser");
  const label = element("label", "", "Compare");
  const select = element("select");
  select.append(...suite.tables.map(table => new Option(table.title, table.id, false, table.id === selected)));
  select.addEventListener("change", () => { location.hash = `#${suite.id}/${select.value}`; });
  label.append(select);
  region.append(label);
  return region;
}

function render() {
  if (!suites.size) return;
  const route = readRoute();
  if (["overview", "master-comparison"].includes(route.suite) && masterComparison.state === "idle") {
    void loadMasterComparison();
  }
  renderIntelligenceLanding(route.suite);
  renderRecommendation(route.suite);
  updateNavigation(route.suite);
  const terms = query.trim().toLowerCase().split(/\s+/).filter(Boolean);
  if (route.suite === "models") {
    if (modelCatalog.state === "idle") void loadModelCatalog();
    view.replaceChildren(showModels(terms, route.table));
    return;
  }
  if (route.suite === "master-comparison") {
    view.replaceChildren(showMasterComparison(terms, route.table));
    return;
  }
  if (route.suite === "raw-results") {
    view.replaceChildren(showRawResults(terms));
    return;
  }
  if (terms.length) {
    view.replaceChildren(resultSearch(terms));
    return;
  }
  const suite = suites.get(route.suite);
  const fragment = document.createDocumentFragment();
  if (suite.id === "overview") {
    const featuredLink = element("p", "master-discovery");
    featuredLink.append(evidenceLink("Compare decode speed across context windows", "#master-comparison"));
    fragment.append(featuredLink);
  } else {
    fragment.append(suiteIntroduction(suite));
  }
  if (suite.id === "overview") {
    const archive = element("div", "overview-data-archive");
    archive.append(element("h2", "", "Detailed benchmark data"));
    for (const table of suite.tables) {
      const disclosure = element("details", "overview-table-disclosure");
      disclosure.open = route.table === table.id;
      disclosure.append(element("summary", "", table.title), comparison(suite, table, table.rows, "h3"));
      archive.append(disclosure);
    }
    fragment.append(archive, suiteIntroduction(suite));
  } else if (suite.id === "intelligence" && suite.tables.length) {
    const selected = suite.tables.find(table => table.id === route.table) ?? suite.tables[0];
    fragment.append(tableChooser(suite, selected.id), comparison(suite, selected, selected.rows, "h3"));
  } else {
    for (const table of suite.tables) fragment.append(comparison(suite, table, table.rows, "h3"));
  }
  status.textContent = `${suite.title}, ${suite.tables.length} comparison tables`;
  view.replaceChildren(fragment);
}

function navigateToFragment() {
  const route = readRoute();
  if (!route.table) return;
  const target = document.getElementById(`${route.suite}/${route.table}`);
  if (!target) return;
  if (target instanceof HTMLDetailsElement) target.open = true;
  const disclosure = target.closest("details.overview-table-disclosure");
  if (disclosure) disclosure.open = true;
  target.scrollIntoView({ block: "start" });
}

function orderOverview(tables, featured) {
  const priority = ["matched-reasoning-pilot", "llama01-pilot", "muse30-pilot", "llama30-pilot", "muse29-pilot", "llama29-pilot", "weighted-intelligence-summary", "native-hermes-intelligence", "matched-qwen4-runtimes", "qwen4-reasoning-modes-in-hermes"];
  for (const item of featured) {
    if (item.suite === "overview" && !priority.includes(item.table)) priority.push(item.table);
  }
  const rank = table => {
    const index = priority.indexOf(table.id);
    return index < 0 ? priority.length : index;
  };
  return tables.slice().sort((a, b) => rank(a) - rank(b));
}

function configure(data, intelligence) {
  intelligenceLanding.replaceChildren();
  const featuredIntelligence = intelligence?.tables.filter(table => ["matched-reasoning-pilot", "llama01-pilot", "muse30-pilot", "llama30-pilot", "muse29-pilot", "llama29-pilot", "weighted-intelligence-summary", "native-hermes-intelligence"].includes(table.id)) ?? [];
  sourceSuites = data.suites.map(suite => suite.id === "overview"
    ? { ...suite, tables: orderOverview([...featuredIntelligence, ...suite.tables], data.featured ?? []) }
    : suite);
  if (intelligence) sourceSuites.push(intelligence);
  suites = new Map(sourceSuites.map(suite => [suite.id, suite]));
  const overview = suites.get("overview");
  const standalone = suites.get("standalone");
  const runtimes = overview.tables.filter(table => table.id === "matched-qwen4-runtimes");
  const additionalRuntimeTables = standalone.tables.filter(table => /draft.depth|matched qwen|qwen4 runtime/i.test(table.title));
  suites.set("serving-runtimes", {
    ...standalone,
    id: "serving-runtimes",
    title: "Serving runtimes",
    description: "Compare serving stacks and speculative decoding on the Qwen4 checkpoints.",
    tables: [...runtimes, ...additionalRuntimeTables]
  });

  const exl3 = suites.get("exl3");
  const swift = overview.tables.filter(table => table.id === "swift-qwen4-on-hermes");
  suites.set("exl3", { ...exl3, title: "EXL3 and Swift", tables: [...exl3.tables, ...swift] });

  rawResults = {
    id: "inventory",
    title: "Raw artifact inventory",
    columns: ["Artifact", "Test family"],
    source: `${repository}/tree/main/results`,
    rows: data.artifacts.map(item => [
      { text: item.path, href: item.url },
      { text: item.group }
    ])
  };
}

searchInput.addEventListener("input", () => {
  query = searchInput.value;
  cancelAnimationFrame(searchFrame);
  searchFrame = requestAnimationFrame(render);
});

document.addEventListener("click", event => {
  if (event.button !== 0 || event.ctrlKey || event.metaKey || event.altKey || event.shiftKey) return;
  if (event.target.closest(".skip-link")) {
    event.preventDefault();
    document.querySelector("#main").focus();
    document.querySelector("#main").scrollIntoView({ block: "start" });
    return;
  }
  const link = event.target.closest("a[data-suite], a[data-clear-search]");
  if (!link || !link.getAttribute("href").startsWith("#")) return;
  if (location.hash === link.hash) {
    clearSearch();
    if (readRoute().table) navigateToFragment();
    else window.scrollTo(0, 0);
  }
});

window.addEventListener("hashchange", () => {
  if (location.hash === "#main") return;
  clearSearch();
  if (readRoute().table) navigateToFragment();
  else window.scrollTo(0, 0);
  void revalidateFleet();
});

document.addEventListener("visibilitychange", () => void revalidateFleet());

async function readBenchmarkData() {
  lastBenchmarkCheck = Date.now();
  const [response, intelligenceResponse] = await Promise.all([
    fetch("assets/benchmark-data.json", { cache: "no-cache" }),
    fetch("assets/intelligence-scorecard.json", { cache: "no-cache" }).catch(error => { console.warn("Intelligence scorecard unavailable", error); return null; })
  ]);
  if (!response.ok) throw new Error(`Benchmark data request failed with HTTP ${response.status}`);
  const payload = await response.text();
  const intelligencePayload = intelligenceResponse?.ok ? await intelligenceResponse.text() : "";
  const combined = `${payload}\n${intelligencePayload}`;
  if (combined === benchmarkPayload) return false;
  configure(JSON.parse(payload), intelligencePayload ? JSON.parse(intelligencePayload) : null);
  benchmarkPayload = combined;
  return true;
}

async function revalidateFleet() {
  if (document.hidden || readRoute().suite !== "fleet" || Date.now() - lastBenchmarkCheck < 60_000) return;
  try {
    if (await readBenchmarkData()) render();
  } catch (error) {
    console.warn("Could not refresh fleet results.", error);
  }
}

async function initialize() {
  view.append(element("p", "state-message", "Loading benchmark results…"));
  try {
    await readBenchmarkData();
    render();
    navigateToFragment();
  } catch (error) {
    console.error(error);
    const fallback = element("p", "state-message", "Benchmark data could not be loaded. ");
    fallback.append(evidenceLink("View benchmark comparisons on GitHub", `${repository}#benchmark-comparisons`));
    view.replaceChildren(fallback);
  } finally {
    view.setAttribute("aria-busy", "false");
  }
}

initialize();
