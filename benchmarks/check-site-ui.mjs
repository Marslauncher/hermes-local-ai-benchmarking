/** Test the shared Pages UI without additional browser dependencies. */
import assert from 'node:assert/strict';
import { spawn } from 'node:child_process';
import { once } from 'node:events';
import { mkdtemp, mkdir, readFile, rm, stat, writeFile } from 'node:fs/promises';
import { createServer } from 'node:http';
import { tmpdir } from 'node:os';
import { extname, join, resolve, sep } from 'node:path';
import { setTimeout as delay } from 'node:timers/promises';
import { fileURLToPath } from 'node:url';

const docs = resolve(process.argv[2] ?? fileURLToPath(new URL('../docs/', import.meta.url)));
const evidence = process.argv[3] ? resolve(process.argv[3]) : null;
const chrome = process.env.PAGES_QA_CHROME ?? '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome';
const mount = '/hermes-local-ai-benchmarking/';
const pages = [
  { key: 'overview', path: '#master-comparison', ready: '.master-table tbody tr' },
  { key: 'capability-showdown', path: 'capability-showdown/', ready: 'table tbody tr' },
  { key: 'source-watch', path: 'source-watch/', ready: '#rows tr' },
  { key: 'fleet-dashboard', path: 'fleet-dashboard/', ready: '#inventory table tbody tr' },
  { key: 'paired-controls', path: 'paired-controls/', ready: '#runs tbody tr' },
  { key: 'dual-tb5', path: 'dual-tb5/', ready: '.report table tbody tr' },
];
const expectedPaths = pages.map(({path}) => mount + path.split('#')[0]);
const types = { '.css': 'text/css', '.html': 'text/html', '.js': 'text/javascript', '.json': 'application/json', '.csv': 'text/csv', '.png': 'image/png', '.svg': 'image/svg+xml' };
const errors = [];
const missing = [];
const report = [];
let browser, server, profile, client;

function connect(address) {
  const socket = new WebSocket(address);
  const requests = new Map();
  let id = 0;
  const connected = once(socket, 'open');
  socket.addEventListener('message', ({data}) => {
    const message = JSON.parse(data);
    if (message.method === 'Runtime.exceptionThrown') {
      errors.push(message.params.exceptionDetails.exception?.description ?? message.params.exceptionDetails.text);
    }
    if (message.method === 'Network.responseReceived') {
      const {url, status} = message.params.response;
      if (url.startsWith('http://127.0.0.1:') && status >= 400) missing.push(`${status} ${url}`);
    }
    if (!message.id) return;
    const request = requests.get(message.id);
    if (!request) return;
    requests.delete(message.id);
    clearTimeout(request.timer);
    if (message.error) request.reject(Error(message.error.message));
    else request.resolve(message.result);
  });
  return { connected, close: () => socket.close(), call(method, params = {}) {
    return new Promise((resolve, reject) => {
      const number = ++id;
      const timer = setTimeout(() => { requests.delete(number); reject(Error(`CDP timed out: ${method}`)); }, 15000);
      requests.set(number, {resolve, reject, timer});
      socket.send(JSON.stringify({id: number, method, params}));
    });
  }};
}

async function evaluate(expression) {
  const result = await client.call('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
  if (result.exceptionDetails) throw Error(result.exceptionDetails.exception?.description ?? result.exceptionDetails.text);
  return result.result.value;
}

async function eventually(expression, label) {
  for (let attempt = 0; attempt < 100; attempt++) {
    try { if (await evaluate(expression)) return; } catch {}
    await delay(100);
  }
  throw Error(`Timed out waiting for ${label}`);
}

async function viewport(width, height, scale = 1) {
  await client.call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: scale, mobile: false });
  await delay(230);
}

async function openPage(base, page) {
  await client.call('Page.navigate', {url: base + mount + page.path});
  const selector = JSON.stringify(page.ready);
  await eventually(`document.readyState === 'complete' && document.documentElement.dataset.siteReady === 'true' && !!document.querySelector(${selector})`, page.key);
}

async function appearance(theme, accent, density) {
  await evaluate(`(() => {
    const open = document.querySelector('.site-appearance-button');
    if (open.getAttribute('aria-expanded') !== 'true') open.click();
    for (const [id, value] of ${JSON.stringify([['site-theme-choice',theme],['site-accent-choice',accent],['site-density-choice',density]])}) {
      const select = document.getElementById(id);
      select.value = value;
      select.dispatchEvent(new Event('change', {bubbles:true}));
    }
    if (open.getAttribute('aria-expanded') === 'true') open.click();
    return true;
  })()`);
}

async function inspectPage(page, label) {
  const info = await evaluate(`(() => {
    const doc = document.documentElement;
    const nav = document.querySelector('.site-global-nav');
    const links = Array.from(nav.querySelectorAll('a[href]'));
    const current = links.filter(a => a.getAttribute('aria-current') === 'page');
    const main = document.querySelector('main');
    const selected = document.querySelector('.site-content');
    const skip = document.querySelector('.site-skip-link');
    const scrollRegions = Array.from(document.querySelectorAll('main div')).filter(el => {
      const style = getComputedStyle(el);
      return (style.overflowX === 'auto' || style.overflowX === 'scroll') && el.querySelector('table');
    });
    const overflowingTables = scrollRegions.filter(el => el.scrollWidth > el.clientWidth + 1).length;
    const palette = getComputedStyle(doc);
    return { title: document.title, page: document.body.dataset.sitePage,
      links: links.map(a => new URL(a.href).pathname), current: current.map(a => new URL(a.href).pathname),
      heading: main.querySelector('h1')?.textContent.trim(), skip: !!(skip && document.querySelector(skip.hash)),
      innerWidth, scrollWidth: doc.scrollWidth, contentWidth: selected.getBoundingClientRect().width,
      sidebarWidth: document.querySelector('#site-sidebar').getBoundingClientRect().width,
      sidebarScrollWidth: document.querySelector('#site-sidebar').scrollWidth,
      sidebarClientWidth: document.querySelector('#site-sidebar').clientWidth,
      labelWidths: Array.from(nav.querySelectorAll('.site-link-label')).map(el => el.getBoundingClientRect().width),
      theme: doc.dataset.uiTheme, accent: doc.dataset.uiAccent, density: doc.dataset.uiDensity,
      collapsed: doc.dataset.navCollapsed, drawer: doc.dataset.navDrawerOpen,
      bodyBackground: getComputedStyle(document.body).backgroundColor, bodyColor: getComputedStyle(document.body).color,
      accentColor: palette.getPropertyValue('--ui-accent').trim(), cellPadding: palette.getPropertyValue('--ui-cell-padding').trim(),
      overflowingTables, tables: main.querySelectorAll('table').length };
  })()`);
  assert.equal(info.page, page.key, `${label}: correct page`);
  assert.equal(info.links.length, pages.length, `${label}: all six pages linked`);
  assert.deepEqual([...info.links].sort(), [...expectedPaths].sort(), `${label}: valid page paths`);
  assert.deepEqual(info.current, [mount + page.path.split('#')[0]], `${label}: current page`);
  assert.ok(info.heading && info.skip && info.tables > 0, `${label}: heading, accessible skip link, data table rendered`);
  assert.ok(info.scrollWidth <= info.innerWidth + 2, `${label}: document overflow ${info.scrollWidth} > ${info.innerWidth}`);
  return info;
}

async function capture(name) {
  if (!evidence) return;
  const shot = await client.call('Page.captureScreenshot', {format: 'png', captureBeyondViewport: false});
  await writeFile(join(evidence, `${name}.png`), Buffer.from(shot.data, 'base64'));
}

async function main() {
  if (evidence) await mkdir(evidence, {recursive:true});
  server = createServer(async (req, res) => {
    try {
      const pathname = decodeURIComponent(new URL(req.url, 'http://127.0.0.1').pathname);
      if (pathname === '/favicon.ico') { res.writeHead(204).end(); return; }
      if (!pathname.startsWith(mount)) { res.writeHead(404).end(); return; }
      const relative = pathname.slice(mount.length);
      let file = resolve(docs, relative);
      if (file !== docs && !file.startsWith(docs + sep)) { res.writeHead(403).end(); return; }
      if ((await stat(file)).isDirectory()) file = join(file, 'index.html');
      res.writeHead(200, {'Content-Type':types[extname(file)] ?? 'application/octet-stream'}).end(await readFile(file));
    } catch { res.writeHead(404).end(); }
  });
  server.listen(0, '127.0.0.1');
  await once(server, 'listening');
  const base = `http://127.0.0.1:${server.address().port}`;
  profile = await mkdtemp(join(tmpdir(), 'pages-ui-qa-'));
  browser = spawn(chrome, ['--headless=new','--no-first-run','--no-default-browser-check','--disable-background-networking','--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'], {stdio:'ignore'});
  let port;
  for (let n = 0; n < 80; n++) {
    try { port = Number((await readFile(join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0]); if (port) break; } catch {}
    await delay(125);
  }
  assert.ok(port, 'Chrome debug port');
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  client = connect(targets.find(target => target.type === 'page').webSocketDebuggerUrl);
  await client.connected;
  await client.call('Page.enable');
  await client.call('Runtime.enable');
  await client.call('Network.enable');

  await viewport(1600, 900);
  await openPage(base, pages[0]);
  await eventually(`!document.querySelector('#intelligence-landing').hidden && !!document.querySelector('#intelligence-landing a[href$="#overview"]')`, 'master: landing intelligence visible');
  assert.ok(await evaluate(`document.querySelector('#intelligence-landing').getBoundingClientRect().top < document.querySelector('main h1').getBoundingClientRect().top`), 'master: intelligence shown before general title');
  await appearance('dark', 'blue', 'compact');
  await eventually(`document.documentElement.dataset.uiTheme === 'dark' && document.documentElement.dataset.uiAccent === 'blue' && document.documentElement.dataset.uiDensity === 'compact'`, 'custom preferences');
  for (const page of pages) {
    await viewport(1600, 900);
    await openPage(base, page);
    let initial = await inspectPage(page, `${page.key} desktop persisted`);
    assert.equal(initial.theme, 'dark');
    assert.equal(initial.accent, 'blue');
    assert.equal(initial.density, 'compact');
    if (initial.collapsed === 'true') await evaluate(`document.querySelector('.site-nav-toggle').click()`);
    await delay(100);
    const expanded = await inspectPage(page, `${page.key} expanded`);
    await capture(`${page.key}-desktop-dark`);
    await evaluate(`document.querySelector('.site-nav-toggle').click()`);
    await delay(100);
    const collapsed = await inspectPage(page, `${page.key} minimized`);
    assert.equal(collapsed.collapsed,'true');
    assert.ok(collapsed.contentWidth > expanded.contentWidth + 100, `${page.key}: minimized nav frees space`);
    assert.ok(collapsed.sidebarWidth <= 90, `${page.key}: compact rail`);
    assert.ok(collapsed.labelWidths.every(width => width <= 2), `${page.key}: labels visually hidden in compact rail`);
    assert.ok(collapsed.sidebarScrollWidth <= collapsed.sidebarClientWidth + 2, `${page.key}: compact rail has no horizontal overflow`);
    if (page.key === 'overview') await capture('overview-desktop-minimized');
    await appearance('light','violet','comfortable');
    const light = await inspectPage(page, `${page.key} light`);
    assert.equal(light.theme,'light');
    assert.equal(light.accent,'violet');
    assert.equal(light.density,'comfortable');
    assert.notEqual(light.bodyBackground, collapsed.bodyBackground, `${page.key}: actual light/dark backgrounds change`);
    assert.notEqual(light.bodyColor, collapsed.bodyColor, `${page.key}: actual light/dark foregrounds change`);
    // 800×450 CSS pixels also simulates the reflow available at 200% desktop zoom.
    for (const [width, height, scale] of [[1024,768,1],[844,390,1],[800,450,2],[640,390,1],[390,844,1],[320,640,1]]) {
      await viewport(width,height,scale);
      const responsive = await inspectPage(page, `${page.key} ${width}×${height}`);
      if (width <= 390) assert.ok(responsive.overflowingTables > 0 || page.key === 'fleet-dashboard', `${page.key}: large table stays locally scrollable`);
    }
    await viewport(390,844);
    const toggle = `document.querySelector('.site-nav-toggle')`;
    await evaluate(`${toggle}.click()`);
    await eventually(`document.documentElement.dataset.navDrawerOpen === 'true'`, `${page.key}: mobile drawer open`);
    await eventually(`getComputedStyle(document.querySelector('#site-sidebar')).visibility === 'visible' && document.querySelector('#site-sidebar').getBoundingClientRect().left >= -1`, `${page.key}: drawer visible after transition`);
    await eventually(`document.activeElement === document.querySelector(".site-global-link")`, `${page.key}: focus moves into opened drawer`);
    const drawerPosition = await evaluate(`(() => {
      const sidebar = document.querySelector('#site-sidebar');
      const first = sidebar.querySelector('.site-global-link');
      const header = document.querySelector('.site-topbar');
      return { headerBottom: header.getBoundingClientRect().bottom, firstTop: first.getBoundingClientRect().top, sidebarTop: sidebar.getBoundingClientRect().top, scrollTop: sidebar.scrollTop, computedTop: getComputedStyle(sidebar).top, offset: getComputedStyle(document.documentElement).getPropertyValue("--ui-topbar-offset"), heightVar: getComputedStyle(document.documentElement).getPropertyValue("--ui-topbar-height"), headerHeight: header.getBoundingClientRect().height };
    })()`);
    assert.ok(drawerPosition.firstTop >= drawerPosition.headerBottom - 1, `${page.key}: first mobile nav link above header ${JSON.stringify(drawerPosition)}`);
    await capture(`${page.key}-mobile-nav`);
    const lastLinkVisible = await evaluate(`(() => {
      const sidebar = document.querySelector('#site-sidebar');
      const links = sidebar.querySelectorAll('a[href]');
      sidebar.scrollTop = sidebar.scrollHeight;
      const last = links[links.length - 1].getBoundingClientRect();
      const header = document.querySelector('.site-topbar').getBoundingClientRect();
      return last.bottom <= innerHeight + 1 && last.top >= header.bottom - 1;
    })()`);
    assert.ok(lastLinkVisible, `${page.key}: last mobile navigation item accessible by scrolling`);
    await client.call('Input.dispatchKeyEvent', {type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
    await client.call('Input.dispatchKeyEvent', {type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
    await eventually(`document.documentElement.dataset.navDrawerOpen !== 'true' && getComputedStyle(document.querySelector('#site-sidebar')).visibility === 'hidden'`, `${page.key}: mobile Escape closes drawer completely`);
    await capture(`${page.key}-mobile-light`);
    await appearance('dark','blue','compact');
    report.push({page:page.key, desktop:[expanded.contentWidth,collapsed.contentWidth], light:light.bodyBackground, dark:collapsed.bodyBackground, responsiveViewports:6, passed:true});
  }
  const intelligenceData = JSON.parse(await readFile(join(docs, 'assets', 'intelligence-scorecard.json'), 'utf8'));
  const reasoningSummary = intelligenceData.tables.find(table => table.id === 'matched-reasoning-pilot');
  const nativeSummary = intelligenceData.tables.find(table => table.id === 'native-hermes-intelligence');
  const academicSummary = intelligenceData.tables.find(table => table.id === 'weighted-intelligence-summary');
  const overview = {key:'overview',path:'#overview',ready:'#intelligence-landing .benchmark-chart'};
  await viewport(1600,900);
  await openPage(base,overview);
  await eventually(`!!document.querySelector('.dashboard-primary svg') && !!document.querySelector('.task-delegation-card')`,'overview: responsive benchmark charts and task cards');
  assert.ok(await evaluate(`document.querySelector('#intelligence-landing').getBoundingClientRect().top < document.querySelector('main h1').getBoundingClientRect().top`),'overview: chart landing before title');
  assert.equal(await evaluate(`document.querySelectorAll('.dashboard-kpi').length`),4,'overview: coverage KPIs');
  assert.equal(await evaluate(`document.querySelectorAll('.task-delegation-card').length`),14,'overview: all task cards');
  assert.equal(await evaluate(`document.querySelectorAll('.task-delegation-card .task-platform-pair .task-platform-candidate').length`),28,'overview: separate macOS and Windows result per task');
  assert.ok(await evaluate(`document.querySelector('.task-availability-note').textContent.includes('persistent pool')`),'overview: availability policy visible');
  assert.ok(await evaluate(`Array.from(document.querySelectorAll('.overview-table-disclosure')).every(d=>!d.open)`),'overview: detailed tables collapsed');
  await evaluate(`document.querySelector('.dashboard-primary svg .chart-point').focus()`);
  assert.ok(await evaluate(`document.activeElement.classList.contains('chart-point')`),'overview: plot data point keyboard focus');
  await evaluate(`document.querySelector('.dashboard-primary .chart-point-summary .response-drilldown-button').click()`);
  await eventually(`document.querySelector('dialog[open] .response-case') && document.querySelector('dialog[open] .response-text')`,'overview: recorded academic response popup');
  assert.ok(await evaluate(`document.querySelector('dialog[open]').innerText.includes('Actual model response') && document.querySelector('dialog[open]').innerText.includes('Why this score') && document.querySelector('dialog[open] .response-case-picker select').options.length===54`),'overview: all 54 response cases and scoring accessible');
  await client.call('Input.dispatchKeyEvent',{type:'keyDown',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
  await client.call('Input.dispatchKeyEvent',{type:'keyUp',key:'Escape',code:'Escape',windowsVirtualKeyCode:27});
  await eventually(`!document.querySelector('dialog[open]')`,'overview: Escape dismisses response');
  await evaluate(`document.querySelector('.task-delegation-card .task-platform-candidate:nth-child(2) .response-drilldown-button').click()`);
  await eventually(`document.querySelector('dialog[open] .response-meta')?.textContent.includes('Windows 3090')`,'overview: exact Windows candidate response');
  await eventually(`document.querySelector('dialog[open] .response-reference')`,'overview: native task popup has matched reference outputs');
  await evaluate(`Array.from(document.querySelectorAll('dialog[open] .response-reference')).find(b=>b.textContent.includes('Fable')).click()`);
  await eventually(`document.querySelector('dialog[open] .response-meta')?.textContent.includes('fable') || document.querySelector('dialog[open] .response-meta')?.textContent.includes('Fable')`,'overview: actual Fable reference response rendered');
  await evaluate(`document.querySelector('dialog[open] .response-back').click()`);
  await eventually(`document.querySelector('dialog[open] .response-reference')`,'overview: back to exact local response');
  await evaluate(`document.querySelector('dialog[open] .response-close').click()`);
  await inspectPage(overview,'overview: chart dashboard desktop');
  await capture('overview-dashboard-desktop');
  await viewport(390,844);
  await inspectPage(overview,'overview: chart dashboard mobile');
  assert.ok(await evaluate(`Array.from(document.querySelectorAll('.task-platform-candidate')).filter(el=>el.clientWidth>0).every(el=>el.scrollWidth<=el.clientWidth+2)`),'overview: platform card text wraps at mobile width');
  await capture('overview-dashboard-mobile');

  const detail = {key:'overview',path:'#intelligence',ready:'#benchmark-view .comparison tbody tr'};
  await viewport(1600,900);
  await openPage(base,detail);
  assert.equal(await evaluate(`document.querySelector('#benchmark-view .comparison').id`),'intelligence/matched-reasoning-pilot','intelligence: matched table first');
  assert.equal(await evaluate(`document.querySelector('#benchmark-view .comparison tbody').querySelectorAll('tr').length`),reasoningSummary.rows.length,'intelligence: every matched reasoning route');
  assert.ok(await evaluate(`document.querySelector('#intelligence-landing').hidden`),'intelligence: no duplicated dashboard');
  await evaluate(`(()=>{const select=document.querySelector('.suite-table-chooser select');select.value='native-hermes-intelligence';select.dispatchEvent(new Event('change'));})()`);
  await eventually(`!!document.getElementById('intelligence/native-hermes-intelligence')`,'intelligence: native table selected');
  assert.equal(await evaluate(`document.getElementById('intelligence/native-hermes-intelligence').querySelectorAll('tbody tr').length`),nativeSummary.rows.length,'intelligence: all native routes');
  await evaluate(`(()=>{const select=document.querySelector('.suite-table-chooser select');select.value='local-delegation-hosts';select.dispatchEvent(new Event('change'));})()`);
  await eventually(`!!document.getElementById('intelligence/local-delegation-hosts')`,'intelligence: per-host delegation detail selected');
  assert.equal(await evaluate(`document.getElementById('intelligence/local-delegation-hosts').querySelectorAll('tbody tr').length`),56,'intelligence: 14 tasks by four hosts');
  await evaluate(`(()=>{const select=document.querySelector('.suite-table-chooser select');select.value='weighted-intelligence-summary';select.dispatchEvent(new Event('change'));})()`);
  await eventually(`!!document.getElementById('intelligence/weighted-intelligence-summary')`,'intelligence: academic detail selected');
  assert.equal(await evaluate(`document.getElementById('intelligence/weighted-intelligence-summary').querySelectorAll('tbody tr:not(.comparison-group)').length`),academicSummary.rows.length,'intelligence: all academic routes');
  const first = `document.getElementById('intelligence/weighted-intelligence-summary').querySelector('thead button.sort-control')`;
  await evaluate(`${first}.click()`);
  assert.ok(await evaluate(`${first}.closest('th').hasAttribute('aria-sort')`),'intelligence: detail sort works');
  await inspectPage(detail,'intelligence: desktop');
  await viewport(390,844);
  const mobile=await inspectPage(detail,'intelligence: mobile');
  assert.ok(mobile.overflowingTables>0,'intelligence: wide tables scroll locally');
  await capture('intelligence-mobile');
  await viewport(1600,900);
  await openPage(base,pages[0]);
  await appearance('system','teal','compact');
  await client.call('Emulation.setEmulatedMedia',{features:[{name:'prefers-color-scheme',value:'dark'}]});
  await eventually(`document.documentElement.dataset.uiTheme === 'dark'`, 'system dark preference');
  await client.call('Emulation.setEmulatedMedia',{features:[{name:'prefers-color-scheme',value:'light'}]});
  await eventually(`document.documentElement.dataset.uiTheme === 'light'`, 'system light preference');
  assert.deepEqual(missing, [], 'local requests succeed');
  assert.deepEqual(errors, [], 'no runtime exceptions');
  const result = {passed: true, pageCount: pages.length, report, missing, errors};
  if (evidence) await writeFile(join(evidence,'site-ui-results.json'),JSON.stringify(result,null,2));
  console.log(JSON.stringify(result,null,2));
}

try { await main(); } finally {
  client?.close();
  if (browser && browser.exitCode === null) { browser.kill(); await once(browser,'exit').catch(()=>{}); }
  await new Promise(resolve => { if (server) server.close(resolve); else resolve(); });
  if (profile) await rm(profile,{recursive:true,force:true,maxRetries:5,retryDelay:100});
}
