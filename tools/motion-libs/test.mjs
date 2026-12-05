// Tests every demo in demos/: renders stills and proves the seek(t) contract is exact.
// Run from the terminal panel:  source tools/env.sh && node tools/motion-libs/test.mjs
// Prints PASS/FAIL per library: "exact" = the frame at 40% is byte-identical whether reached directly or after
// visiting 90% of the timeline. Also encodes a GIF with gifenc from the Konva and Proton canvases.
import fs from "node:fs";
import path from "node:path";
import os from "node:os";
import http from "node:http";
import crypto from "node:crypto";
import { fileURLToPath } from "node:url";
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || "playwright");

const root = path.dirname(fileURLToPath(import.meta.url));
const types = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".map": "application/json" };
const server = http.createServer((req, res) => {
  const p = path.join(root, decodeURIComponent(req.url.split("?")[0]));
  if (!p.startsWith(root) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { "content-type": types[path.extname(p)] || "application/octet-stream" });
  fs.createReadStream(p).pipe(res);
}).listen(0, "127.0.0.1");
await new Promise((r) => server.once("listening", r));
const base = `http://127.0.0.1:${server.address().port}`;

const cache = path.join(os.homedir(), "Library/Caches/ms-playwright");
const shells = fs.existsSync(cache) ? fs.readdirSync(cache).filter((d) => d.startsWith("chromium_headless_shell-")).sort() : [];
const exe = shells.length ? path.join(cache, shells.at(-1), "chrome-headless-shell-mac-arm64/chrome-headless-shell") : null;
const browser = await chromium.launch({ ...(exe && fs.existsSync(exe) ? { executablePath: exe } : {}), args: ["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] });
const out = path.join(root, "out"); fs.mkdirSync(out, { recursive: true });
const hash = (b) => crypto.createHash("sha1").update(b).digest("hex").slice(0, 12);
const results = [];

for (const name of fs.readdirSync(path.join(root, "demos")).filter((f) => f.endsWith(".html")).map((f) => f.replace(".html", ""))) {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1080 } });
  const errors = [];
  page.on("pageerror", (e) => errors.push(e.message));
  try {
    await page.goto(`${base}/demos/${name}.html`);
    await page.waitForFunction(() => typeof window.seek === "function" && window.__D, null, { timeout: 15000 });
    const D = await page.evaluate(() => window.__D);
    const shot = async (t) => { await page.evaluate(async (x) => { await window.seek(x); }, t); return page.screenshot(); };
    for (const f of [0.15, 0.5, 0.97]) fs.writeFileSync(path.join(out, `${name}-${f}.png`), await shot(D * f));
    const a = hash(await shot(D * 0.4));
    await shot(D * 0.9);
    const b = hash(await shot(D * 0.4));
    const c = hash(await shot(D * 0.9));
    const moves = a !== c;
    results.push({ name, exact: a === b, moves, errors: errors.slice(0, 2) });
  } catch (e) { results.push({ name, exact: false, moves: false, errors: [e.message.split("\n")[0], ...errors.slice(0, 1)] }); }
  await page.close();
}

// gifenc: encode 2 s at 12 fps straight from a canvas demo, inside the page
for (const name of ["konva", "proton"]) {
  const page = await browser.newPage({ viewport: { width: 1080, height: 1080 } });
  await page.goto(`${base}/demos/${name}.html`);
  await page.waitForFunction(() => typeof window.seek === "function");
  const r = await page.evaluate(async () => {
    const { GIFEncoder, quantize, applyPalette } = await import("/node_modules/gifenc/dist/gifenc.esm.js");
    const cv = document.querySelector("canvas"); const w = 540, h = 540;
    const small = document.createElement("canvas"); small.width = w; small.height = h; const sc = small.getContext("2d", { willReadFrequently: true });
    const gif = GIFEncoder(); const t0 = performance.now();
    for (let i = 0; i < 24; i++) {
      await window.seek(i / 12);
      sc.fillStyle = getComputedStyle(document.body).backgroundColor; sc.fillRect(0, 0, w, h);
      sc.drawImage(cv, 0, 0, w, h);
      const { data } = sc.getImageData(0, 0, w, h);
      const palette = quantize(data, 256); const index = applyPalette(data, palette);
      gif.writeFrame(index, w, h, { palette, delay: 83 });
    }
    gif.finish();
    return { ms: Math.round(performance.now() - t0), bytes: Array.from(gif.bytes()) };
  });
  fs.writeFileSync(path.join(out, `${name}-gifenc.gif`), Buffer.from(r.bytes));
  results.push({ name: `gifenc (${name}, 24 frames 540px)`, exact: true, moves: true, errors: [], note: `${(r.bytes.length / 1024).toFixed(0)} KB in ${r.ms} ms` });
  await page.close();
}

await browser.close(); server.close();
for (const r of results) console.log(`${r.exact && r.moves && !r.errors.length ? "PASS" : "FAIL"}  ${r.name.padEnd(32)} exact=${r.exact} moves=${r.moves} ${r.note || ""} ${r.errors.join(" | ")}`);
