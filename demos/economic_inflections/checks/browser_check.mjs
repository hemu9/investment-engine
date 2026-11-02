// Browser checks for the Economic Inflections demo. No dependencies: drives a local headless Chrome through the
// DevTools protocol with Node's built-in WebSocket. Opens the demo from file://; nothing is fetched remotely.
//
//   node --experimental-websocket demos/economic_inflections/checks/browser_check.mjs [screenshot-dir]
//
// CHROME may point to a Chrome or Chromium binary (default: the macOS Google Chrome location).
import { spawn } from "node:child_process";
import { mkdtempSync, rmSync, writeFileSync, mkdirSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const HERE = dirname(fileURLToPath(import.meta.url));
const DEMO = resolve(HERE, "..");
const PAGE = "file://" + join(DEMO, "index.html");
const SHOTS = process.argv[2] ? resolve(process.argv[2]) : null;
const CHROME = process.env.CHROME || "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const PORT = 9400 + Math.floor(Math.random() * 400);
const F = JSON.parse(readFileSync(join(DEMO, "fixtures.js"), "utf8").replace(/^window\.INFLECTION_FIXTURES = /, "").trim().replace(/;$/, ""));

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const results = [];
const check = (name, ok, detail = "") => results.push({ name, ok: !!ok, detail: ok ? "" : String(detail).slice(0, 300) });

const profile = mkdtempSync(join(tmpdir(), "ei-chrome-"));
const chrome = spawn(CHROME, ["--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check",
  `--user-data-dir=${profile}`, `--remote-debugging-port=${PORT}`, "--allow-file-access-from-files", "about:blank"],
  { stdio: "ignore" });

let ws, nextId = 1;
const pending = new Map();
const events = [];
async function connect() {
  for (let i = 0; i < 60; i++) {
    try {
      const list = await (await fetch(`http://127.0.0.1:${PORT}/json/list`)).json();
      const page = list.find((t) => t.type === "page");
      if (page) { ws = new WebSocket(page.webSocketDebuggerUrl); break; }
    } catch { /* not up yet */ }
    await sleep(250);
  }
  await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
  ws.onmessage = (m) => {
    const msg = JSON.parse(m.data);
    if (msg.id && pending.has(msg.id)) { pending.get(msg.id)(msg); pending.delete(msg.id); }
    else if (msg.method) events.push(msg);
  };
}
function send(method, params = {}) {
  const id = nextId++;
  ws.send(JSON.stringify({ id, method, params }));
  return new Promise((r) => pending.set(id, r)).then((m) => { if (m.error) throw new Error(method + ": " + m.error.message); return m.result; });
}
async function js(expr) {
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true, awaitPromise: true });
  if (r.exceptionDetails) throw new Error("evaluate: " + (r.exceptionDetails.exception?.description || r.exceptionDetails.text));
  return r.result.value;
}
async function go(hash) {
  await send("Page.navigate", { url: PAGE + hash });
  await sleep(350);
}
async function setHash(hash) { await js(`location.hash = ${JSON.stringify(hash)}`); await sleep(200); }
async function key(k, code, vk, shift = false) {
  const mods = shift ? 8 : 0;
  const text = k === "Enter" ? "\r" : undefined;           // Enter must carry text to activate a button
  await send("Input.dispatchKeyEvent", { type: "keyDown", key: k, code, windowsVirtualKeyCode: vk, modifiers: mods, text });
  await send("Input.dispatchKeyEvent", { type: "keyUp", key: k, code, windowsVirtualKeyCode: vk, modifiers: mods });
  await sleep(40);
}
async function width(w, h = 1100) {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: 1, mobile: w < 600 });
  await sleep(150);
}
async function shot(name) {
  if (!SHOTS) return;
  const { data } = await send("Page.captureScreenshot", { format: "png", captureBeyondViewport: true });
  writeFileSync(join(SHOTS, name + ".png"), Buffer.from(data, "base64"));
}

try {
  await connect();
  await send("Page.enable"); await send("Runtime.enable"); await send("Network.enable"); await send("Log.enable");
  if (SHOTS) mkdirSync(SHOTS, { recursive: true });
  await width(1440);

  // 1 the demo opens on a populated, clickable example
  await go("");
  const ov = await js(`({h1: document.querySelector("h1").textContent, cols: [...document.querySelectorAll(".inf-col-title")].map(e => e.textContent),
    links: document.querySelectorAll(".inf-col a.action").length, ev: document.querySelectorAll(".inf-col button.ev").length,
    band: document.querySelector(".band").textContent})`);
  check("B1 opening shows the three inflections, populated and clickable, in fixture order",
    JSON.stringify(ov.cols) === JSON.stringify(F.inflections.map((i) => i.title)) && ov.links === 3 && ov.ev > 0, JSON.stringify(ov));
  check("B2 the illustrative status is on screen", /Illustrative concept demo/.test(ov.band) && /fictional/.test(ov.band));

  // 2 every inflection view renders its chain, parties, gaps and candidates
  const seenEv = new Set();
  for (const inf of F.inflections) {
    await go("#/inflection/" + inf.id);
    const v = await js(`({h1: document.querySelector("h1").textContent, nodes: document.querySelectorAll(".schematic .node").length,
      rows: document.querySelectorAll(".matrix tbody tr").length, u: document.querySelectorAll(".u-list li").length,
      cos: [...document.querySelectorAll(".schematic a.node-co")].map(a => a.getAttribute("href")),
      cmp: document.querySelectorAll(".compare tbody tr").length, note: document.querySelector(".candidate-note").textContent,
      asof: document.querySelector(".asof").textContent, ev: [...document.querySelectorAll("button.ev")].map(b => b.dataset.ev),
      empties: document.querySelectorAll(".matrix .role-empty").length})`);
    v.ev.forEach((e) => seenEv.add(e));
    check(`B3 ${inf.id}: title, as-of date, ${inf.candidates.length} candidate rows (2 shared + 3 per company nodes)`,
      v.h1 === inf.title && /2027/.test(v.asof) && v.nodes === 2 + 3 * inf.candidates.length &&
      JSON.stringify(v.cos) === JSON.stringify(inf.candidates.map((c) => "#/company/" + c.company_id)), JSON.stringify(v));
    check(`B4 ${inf.id}: every party, unsupported link and search shown; empty roles marked, not filled`,
      v.rows === inf.parties.length && v.u === inf.unsupported_links.length + inf.searches.length && v.empties > 0 &&
      v.cmp === inf.candidates.length && v.note === inf.candidate_note, JSON.stringify(v));
    await shot("desktop-" + inf.id);
  }

  // 3 every company view renders every section, honestly
  for (const [cid, c] of Object.entries(F.companies)) {
    await go("#/company/" + cid);
    const v = await js(`({h1: document.querySelector("h1").textContent, sections: [...document.querySelectorAll(".co-block h2")].map(h => h.textContent),
      cmp: document.querySelector(".cmp-state").textContent, missing: document.querySelectorAll(".missing li").length,
      solve: document.querySelectorAll(".solve tbody tr").length, assess: [...document.querySelectorAll(".assess-level")].map(e => e.textContent),
      cls: document.querySelector(".classif").textContent, surv: document.querySelector("#survival .surv").textContent,
      neg: document.querySelectorAll("#against .plain-list li").length, empties: document.querySelectorAll(".empty").length,
      text: document.querySelector("main").innerText, ev: [...document.querySelectorAll("button.ev")].map(b => b.dataset.ev)})`);
    v.ev.forEach((e) => seenEv.add(e));
    const x = c.expectations;
    check(`B5 ${cid}: name and all ten sections`, v.h1 === c.name && v.sections.length === 10, JSON.stringify(v.sections));
    check(`B6 ${cid}: expectations state shown; unsupported comparisons list missing inputs; a solve shows its table`,
      x.comparison === "ILLUSTRATIVE_SOLVE" ? v.solve === x.solve.length && /not an observed market expectation/.test(v.text)
        : v.missing === x.missing_inputs.length && v.solve === 0, JSON.stringify({ cmp: v.cmp, missing: v.missing, solve: v.solve }));
    check(`B7 ${cid}: confidence, asymmetry and urgency shown separately`,
      JSON.stringify(v.assess) === JSON.stringify(["evidence_confidence", "payoff_asymmetry", "action_urgency"].map((k) => c.assessments[k].level)));
    check(`B8 ${cid}: never shows VALIDATED_ASYMMETRY; risks and negative evidence retained`,
      !/VALIDATED_ASYMMETRY/.test(v.text) && v.neg >= c.negative_evidence.length + c.alternatives.length + c.falsifiers.length &&
      v.surv.length > 0, JSON.stringify({ neg: v.neg, surv: v.surv }));
    if (c.depth === "thin") check(`B9 ${cid}: thin fixture leaves missing sections visibly empty`, v.empties >= 2 && /lightly developed/.test(v.text));
  }
  check("B10 every evidence excerpt is reachable from some view", F && Object.keys(F.evidence).every((e) => seenEv.has(e)),
    Object.keys(F.evidence).filter((e) => !seenEv.has(e)).join(","));

  // 4 evidence opens correctly, shows its family, and returns focus
  await go("#/company/halvard");
  await js(`document.querySelector('#position button.ev[data-ev="E-G5"]') ? 0 : 1`);
  await js(`window.__opener = [...document.querySelectorAll("#position button.ev")].find(b => b.dataset.ev === "E-G5"); window.__opener.focus(); window.__opener.click()`);
  await sleep(150);
  const d = await js(`({open: document.getElementById("evidence-dialog").open, title: document.getElementById("ev-title").textContent,
    excerpt: document.getElementById("ev-excerpt").textContent, fam: document.getElementById("ev-family").textContent,
    focus: document.activeElement.id})`);
  check("B11 evidence opens with its excerpt and names its same-family document", d.open && d.title.startsWith("E-G5") &&
    d.excerpt === F.evidence["E-G5"].excerpt && /E-G6/.test(d.fam) && d.focus === "ev-close", JSON.stringify(d));
  await key("Escape", "Escape", 27);
  const after = await js(`({open: document.getElementById("evidence-dialog").open, back: document.activeElement === window.__opener})`);
  check("B12 Escape closes the evidence and returns focus to the button that opened it", !after.open && after.back, JSON.stringify(after));
  await go("#/inflection/qualification-rule?evidence=E-R4");
  const deep = await js(`({open: document.getElementById("evidence-dialog").open, t: document.getElementById("ev-title").textContent})`);
  check("B13 an evidence deep link opens that excerpt", deep.open && deep.t.startsWith("E-R4"), JSON.stringify(deep));

  // 5 keyboard-only journey: overview -> inflection -> evidence -> company
  await go("");
  let reached = false;
  for (let i = 0; i < 60 && !reached; i++) {
    await key("Tab", "Tab", 9);
    reached = await js(`document.activeElement.matches(".inf-col a.action")`);
  }
  check("B14 Tab reaches the first 'Open the value-capture map' link", reached);
  await key("Enter", "Enter", 13); await sleep(300);
  const k1 = await js(`({hash: location.hash, focus: document.activeElement.tagName})`);
  check("B15 Enter opens the inflection and moves focus to its heading", k1.hash === "#/inflection/grid-equipment" && k1.focus === "H1", JSON.stringify(k1));
  let onEv = false;
  for (let i = 0; i < 40 && !onEv; i++) { await key("Tab", "Tab", 9); onEv = await js(`document.activeElement.matches("button.ev")`); }
  await key("Enter", "Enter", 13); await sleep(150);
  check("B16 Tab then Enter opens an evidence excerpt", onEv && await js(`document.getElementById("evidence-dialog").open`));
  await key("Escape", "Escape", 27);
  let onCo = false;
  for (let i = 0; i < 80 && !onCo; i++) { await key("Tab", "Tab", 9); onCo = await js(`document.activeElement.matches("a.node-co")`); }
  await key("Enter", "Enter", 13); await sleep(300);
  check("B17 Tab then Enter on a company opens its research view", onCo && (await js(`location.hash`)) === "#/company/halvard");
  const focusStyle = await js(`(() => { const a = document.querySelector(".co-nav a"); a.focus(); const s = getComputedStyle(a); return s.outlineStyle + " " + s.outlineWidth; })()`);
  check("B18 focused controls show a visible focus outline", /solid 2px/.test(focusStyle), focusStyle);

  // 6 unknown addresses and section links
  await go("#/company/nope");
  check("B19 an unknown address falls back to the overview with a notice", await js(`!!document.querySelector(".notice") && document.querySelectorAll(".inf-col").length === 3`));
  await go("#/company/sorrel/expectations");
  check("B20 a section link scrolls to that section", await js(`Math.abs(document.getElementById("expectations-h").getBoundingClientRect().top) < 40`));

  // 7 layout at desktop and narrower widths: no horizontal overflow on any view
  const routes = ["", "#/inflection/grid-equipment", "#/inflection/labor-automation", "#/inflection/qualification-rule",
    ...Object.keys(F.companies).map((c) => "#/company/" + c)];
  for (const w of [1440, 1180, 900, 390]) {
    await width(w);
    const over = [];
    for (const r of routes) {
      await go(r);
      const o = await js(`({sw: document.documentElement.scrollWidth, cw: document.documentElement.clientWidth})`);
      if (o.sw > o.cw + 1) over.push(`${r || "#/"} ${o.sw}>${o.cw}`);
    }
    check(`B21 width ${w}px: no horizontal overflow on any of ${routes.length} views`, over.length === 0, over.join("; "));
    if (w !== 1440) {
      await go("#/inflection/labor-automation"); await shot(`w${w}-labor-automation`);
      await go("#/company/arvenna"); await shot(`w${w}-arvenna`);
    }
  }
  await width(1440); await go(""); await shot("desktop-overview");
  await go("#/company/tessaline"); await shot("desktop-tessaline");

  // 8 no errors and nothing fetched from the network
  const exceptions = events.filter((e) => e.method === "Runtime.exceptionThrown");
  const errors = events.filter((e) => e.method === "Log.entryAdded" && e.params.entry.level === "error");
  const remote = events.filter((e) => e.method === "Network.requestWillBeSent" && !/^(file|data):/.test(e.params.request.url));
  check("B22 no script exceptions or console errors", exceptions.length === 0 && errors.length === 0,
    JSON.stringify([...exceptions, ...errors].slice(0, 2)));
  check("B23 no network request other than local files", remote.length === 0, remote.map((e) => e.params.request.url).join(","));
} catch (e) {
  check("B0 browser session", false, e.stack || e);
} finally {
  try { ws && ws.close(); } catch { }
  chrome.kill();
  await sleep(300);
  rmSync(profile, { recursive: true, force: true });
}
const fails = results.filter((r) => !r.ok);
console.log("Economic Inflections browser checks (headless Chrome, file://, no network).");
console.log(`Checks: ${results.length}; failing: ${fails.length}`);
for (const f of fails) console.log(`  FAILS ${f.name}: ${f.detail}`);
console.log(fails.length ? "BROWSER CHECKS FAIL." : "All browser checks hold.");
process.exit(fails.length ? 1 : 0);
