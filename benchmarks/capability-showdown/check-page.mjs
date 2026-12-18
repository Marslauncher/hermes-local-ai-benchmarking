/** Isolated Chrome verification of the static Pages build over a loopback server. */
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdtemp, mkdir, readFile, rm, stat, writeFile } from "node:fs/promises";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { extname, join, resolve, sep } from "node:path";
import { setTimeout as sleep } from "node:timers/promises";

const chrome = process.env.PAGES_QA_CHROME ?? "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const site = resolve(process.argv[2] ?? "outputs/public-repo/docs");
const outputDirectory = resolve(process.argv[3] ?? "work/pages-qa");
const mount = "/mac-hermes-local-ai/";
const modelData=JSON.parse(await readFile(join(site,'data.json'),'utf8')).models;
const expectedModels=modelData.length;
const expectedPlatforms=Object.fromEntries(['Cloud','Windows RTX 3090','macOS Apple Silicon'].map(p=>[p,modelData.filter(m=>(m.platform||(m.kind==='Cloud'?'Cloud':'Windows RTX 3090'))===p).length]));
const types = {
  ".css": "text/css", ".html": "text/html", ".js": "text/javascript",
  ".json": "application/json", ".png": "image/png", ".svg": "image/svg+xml",
  ".woff2": "font/woff2",
};
const failedRequests = [];
const runtimeErrors = [];
let page;
let browser;
let server;
let profile;

function connect(url) {
  const socket = new WebSocket(url);
  const isReady = once(socket, "open");
  const requests = new Map();
  let nextId = 1;
  socket.addEventListener("message", ({ data }) => {
    const reply = JSON.parse(data);
    if (reply.method === "Runtime.exceptionThrown") {
      runtimeErrors.push(reply.params.exceptionDetails.exception?.description ?? reply.params.exceptionDetails.text);
    }
    const request = requests.get(reply.id);
    if (!request) return;
    requests.delete(reply.id);
    clearTimeout(request.timer);
    if (reply.error) request.reject(Error(reply.error.message));
    else request.resolve(reply.result);
  });
  return {
    close: () => socket.close(),
    async call(method, params = {}) {
      await isReady;
      const id = nextId++;
      return new Promise((resolve, reject) => {
        const timer = setTimeout(() => {
          requests.delete(id);
          reject(Error(`Chrome command timed out: ${method}`));
        }, 10000);
        requests.set(id, { resolve, reject, timer });
        socket.send(JSON.stringify({ id, method, params }));
      });
    },
  };
}

async function run(expression) {
  const result = await page.call("Runtime.evaluate", { expression, returnByValue: true, awaitPromise: true });
  if (result.exceptionDetails) throw Error(result.exceptionDetails.exception?.description ?? result.exceptionDetails.text);
  return result.result.value;
}

async function navigate(width, height, mobile) {
  await page.call("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile });
  await page.call("Page.navigate", { url: `http://127.0.0.1:${server.address().port}${mount}` });
  for (let attempt = 0; attempt < 80; attempt += 1) {
    try {
      if (await run('document.readyState === "complete" && Boolean(document.querySelector("main table"))')) break;
    } catch {}
    if (attempt === 79) throw Error("No rendered benchmark tables became available");
    await sleep(125);
  }
  await run("document.fonts.ready");
  const screenshot = await page.call("Page.captureScreenshot", { format: "png", captureBeyondViewport: false });
  await writeFile(join(outputDirectory, `chrome-${width}x${height}.png`), Buffer.from(screenshot.data, "base64"));
  return run(`(() => ({
    viewport: [innerWidth, innerHeight],
    pageWidth: document.documentElement.scrollWidth,
    title: document.title,
    h1: document.querySelector("h1")?.textContent.trim(),
    headings: [...document.querySelectorAll("main h2, main h3")].slice(0, 8).map(h => h.textContent.trim()),
    visibleTables: [...document.querySelectorAll("main table")].filter(t => t.getClientRects().length).length,
    githubEvidenceLinks: [...document.links].filter(a => a.href.includes("github.com/Marslauncher/mac-hermes-local-ai")).length
  }))()`);
}

async function main() {
  await mkdir(outputDirectory, { recursive: true });
  const html = await stat(join(site, "index.html"));
  if (!html.isFile()) throw Error("Missing site index");
  server = createServer(async (request, response) => {
    let pathname;
    try {
      pathname = decodeURIComponent(new URL(request.url, "http://127.0.0.1").pathname);
      if (!pathname.startsWith(mount)) throw Error("Outside the project mount");
      const relative = pathname.slice(mount.length);
      const filename = resolve(site, relative || "index.html");
      if (!filename.startsWith(site + sep)) throw Error("Outside the document root");
      const body = await readFile(filename);
      response.writeHead(200, { "content-type": types[extname(filename)] || "application/octet-stream" });
      response.end(body);
    } catch {
      if (!pathname?.endsWith("favicon.ico")) failedRequests.push(pathname ?? request.url);
      response.writeHead(404).end();
    }
  });
  server.listen(0, "127.0.0.1");
  await once(server, "listening");
  profile = await mkdtemp(join(tmpdir(), "benchmark-pages-chrome-"));
  browser = spawn(chrome, [
    "--headless=new", "--disable-background-networking", "--disable-extensions",
    "--disable-gpu", "--no-default-browser-check", "--no-first-run",
    "--remote-debugging-port=0", `--user-data-dir=${profile}`,
    "--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1", "about:blank",
  ], { stdio: "ignore" });
  let port;
  for (let attempt = 0; attempt < 80; attempt += 1) {
    try { port = (await readFile(join(profile, "DevToolsActivePort"), "utf8")).split("\n")[0]; } catch {}
    if (port) break;
    if (browser.exitCode !== null || attempt === 79) throw Error("Isolated Chrome did not start");
    await sleep(125);
  }
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  const tab = targets.find(target => target.type === "page");
  page = connect(tab.webSocketDebuggerUrl);
  await page.call("Runtime.enable");
  await page.call("Page.enable");
  const desktop = await navigate(1536, 1024, false);
  for(let i=0;i<50;i++){if(await run('document.querySelectorAll("#matrix tbody tr").length==='+expectedModels))break;await sleep(100)}
  const interactions=await run(`(async()=>{const count=document.querySelectorAll('#matrix tbody tr').length;const tabs=document.querySelectorAll('#tabs [role=tab]');tabs[1].click();const fable=document.querySelector('#card h3').textContent;const checked=document.querySelector('#tab-fable-52').getAttribute('aria-selected');document.querySelector('#sort').value='coding';document.querySelector('#sort').dispatchEvent(new Event('change'));const sorted=document.querySelectorAll('#matrix tbody tr').length;document.querySelector('#tab-fable-52').dispatchEvent(new KeyboardEvent('keydown',{key:'ArrowRight',bubbles:true}));const keyboard=document.querySelector('#tab-qwen4-35b').getAttribute('aria-selected');const filter=document.querySelector('#platform'),filters={};for(const p of ['Cloud','Windows RTX 3090','macOS Apple Silicon','all']){filter.value=p;filter.dispatchEvent(new Event('change'));const rows=[...document.querySelectorAll('#matrix tbody tr')].filter(r=>r.querySelector('th[scope=row]'));filters[p]={rows:rows.length,visible:document.querySelector('#visible-count').textContent}}return {count,tabs:tabs.length,fable,checked,sorted,keyboard,filters}})()`);
  const mobile=await navigate(390,844,true);
  const mobileScroll=await run(`(()=>{const div=document.querySelector('.table-wrap');div.scrollLeft=200;return {client:div.clientWidth,scroll:div.scrollWidth,offset:div.scrollLeft}})()`);
  const report={desktop,mobile,interactions,mobileScroll,failedRequests,runtimeErrors};
  await writeFile(join(outputDirectory,'chrome-report.json'),JSON.stringify(report,null,2)+'\n');console.log(JSON.stringify(report,null,2));
  if(runtimeErrors.length||failedRequests.length||interactions.count!==expectedModels||interactions.tabs!==expectedModels||interactions.checked!=='true'||interactions.keyboard!=='true'||interactions.sorted!==expectedModels||Object.entries(expectedPlatforms).some(([p,n])=>interactions.filters[p]?.rows!==n)||interactions.filters.all?.rows!==expectedModels||mobileScroll.offset<=0||mobile.pageWidth>390)process.exitCode=1;
}

try {
  await main();
} finally {
  page?.close();
  if (browser && browser.exitCode === null) {
    const ended = once(browser, "exit");
    browser.kill("SIGTERM");
    await Promise.race([ended, sleep(2000)]);
  }
  if (server?.listening) await new Promise(resolve => server.close(resolve));
  if (profile) await rm(profile, { recursive: true, force: true }).catch(() => {});
}
