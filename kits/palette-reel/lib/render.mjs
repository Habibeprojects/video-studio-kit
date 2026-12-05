// Palette reel renderer. Serves the reel folder over a local HTTP server (the page fetches ../palettes.json) and
// steps the seek(t) contract of reel/index.html. Chromium can't start in Claude's sandbox: run in the terminal panel.
//   node lib/render.mjs <reel> frames              -> <reel>/out/frames/f0001.png ... (30 fps, length = window.__D)
//   node lib/render.mjs <reel> stills 3.4 9.5 ...  -> <reel>/out/stills/t3.40.png ...
//   node lib/render.mjs <reel> shoot               -> <reel>/freebie/img/<site>.jpg (each finished site, 1440x900)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';

const here = path.resolve(process.argv[2] || die('usage: node render.mjs <reel folder> frames|stills t..|shoot'));
const mode = process.argv[3] || 'frames';
function die(m) { console.error(m); process.exit(1); }
const { chromium } = await import(process.env.PLAYWRIGHT_MODULE || 'playwright');
const types = { '.html': 'text/html', '.json': 'application/json', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.png': 'image/png', '.js': 'text/javascript', '.webp': 'image/webp' };
const server = http.createServer((req, res) => {
  const p = path.join(here, decodeURIComponent(new URL(req.url, 'http://x').pathname));
  if (!p.startsWith(here) || !fs.existsSync(p) || fs.statSync(p).isDirectory()) { res.writeHead(404); return res.end(); }
  res.writeHead(200, { 'content-type': types[path.extname(p).toLowerCase()] || 'application/octet-stream' });
  fs.createReadStream(p).pipe(res);
});
await new Promise(r => server.listen(0, '127.0.0.1', r));
const base = `http://127.0.0.1:${server.address().port}`;
// the studio's Playwright wants an older Chromium build: use the newest headless shell this Mac has
const cache = path.join(process.env.HOME, 'Library/Caches/ms-playwright');
const shellDir = fs.existsSync(cache) ? fs.readdirSync(cache).filter(d => d.startsWith('chromium_headless_shell')).sort().pop() : null;
const shell = shellDir && path.join(cache, shellDir, 'chrome-headless-shell-mac-arm64/chrome-headless-shell');
const browser = await chromium.launch(shell && fs.existsSync(shell) ? { executablePath: shell } : {});

if (mode === 'shoot') {
  const cfg = JSON.parse(fs.readFileSync(path.join(here, 'palettes.json'), 'utf8'));
  const out = path.join(here, 'freebie', 'img'); fs.mkdirSync(out, { recursive: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1 });
  for (const s of cfg.sections) {
    await page.goto(`${base}/site/${s.site}.html`, { waitUntil: 'networkidle' });
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: path.join(out, s.site + '.jpg'), type: 'jpeg', quality: 86 });
    console.log('shot', s.site);
  }
} else {
  const out = path.join(here, 'out', mode === 'stills' ? 'stills' : 'frames');
  fs.rmSync(out, { recursive: true, force: true }); fs.mkdirSync(out, { recursive: true });
  const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
  page.on('console', m => { if (m.type() === 'error') console.error('page:', m.text()); });
  await page.goto(`${base}/reel/index.html`);
  await page.waitForFunction(() => document.body.dataset.ready === '1' || document.body.dataset.error, null, { timeout: 60000 });
  const err = await page.evaluate(() => document.body.dataset.error);
  if (err) die('reel page error: ' + err + '\n(a missing trigger word means palettes.json and the spoken words disagree: run reel.sh check)');
  const D = await page.evaluate(() => window.__D);
  const times = mode === 'stills' ? process.argv.slice(4).map(Number) : Array.from({ length: Math.round(D * 30) }, (_, i) => i / 30);
  const t0 = Date.now();
  for (let i = 0; i < times.length; i++) {
    await page.evaluate(t => window.seek(t), times[i]);
    const name = mode === 'stills' ? `t${times[i].toFixed(2)}.png` : `f${String(i + 1).padStart(4, '0')}.png`;
    await page.screenshot({ path: path.join(out, name) });
  }
  console.log(`${times.length} frames (D=${D}s) in ${((Date.now() - t0) / 1000).toFixed(1)} s -> ${out}`);
}
await browser.close(); server.close();
