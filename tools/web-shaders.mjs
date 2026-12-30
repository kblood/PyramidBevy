#!/usr/bin/env node
// How long the browser takes to make each shader program of the web game, and which are the slow ones:
//   node tools/web-shaders.mjs <address or dir of build-web> <dir for the slowest sources> [module folder] [seconds]
// On Windows a browser translates them for Direct3D, which can take a hundred times as long as elsewhere.
import { createReadStream, existsSync, mkdirSync, statSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { extname, join, resolve } from 'node:path';
const [where, out, modules = '.', seconds = '200'] = process.argv.slice(2);
const puppeteer = createRequire(join(resolve(modules), 'x.js'))('puppeteer-core');
const kinds = { '.html': 'text/html', '.js': 'text/javascript' };
const server = createServer((q, a) => {
  const file = join(resolve(where), decodeURIComponent(new URL(q.url, 'http://x').pathname).replace(/\/$/, '/index.html'));
  if (!existsSync(file)) return a.writeHead(404).end();
  a.writeHead(200, { 'content-type': kinds[extname(file)] ?? 'application/octet-stream', 'content-length': statSync(file).size });
  createReadStream(file).pipe(a);
});
await new Promise((go) => server.listen(0, '127.0.0.1', go));
mkdirSync(out, { recursive: true });
const chrome = process.env.CHROME ?? ['C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome'].find(existsSync);
const browser = await puppeteer.launch({ executablePath: chrome, headless: true, timeout: 120e3, protocolTimeout: 1200e3, args: ['--mute-audio', '--ignore-gpu-blocklist', '--disable-gpu-shader-disk-cache', ...(process.env.FLAGS ?? '').split(' ').filter(Boolean)], defaultViewport: { width: 1280, height: 720 } });
const start = Date.now();
const all = [];
try {
  const page = await browser.newPage();
  await page.evaluateOnNewDocument(() => {
    const p = WebGL2RenderingContext.prototype;
    const { linkProgram, getProgramParameter, getAttachedShaders, getShaderSource } = p;
    const begun = new WeakMap();
    p.linkProgram = function (program) { begun.set(program, [performance.now(), getAttachedShaders.call(this, program).map((s) => getShaderSource.call(this, s))]); linkProgram.call(this, program); };
    p.getProgramParameter = function (program, what) {
      const t = performance.now();
      const r = getProgramParameter.call(this, program, what);
      if (what === this.LINK_STATUS && begun.has(program)) { const [, sources] = begun.get(program); begun.delete(program); console.debug('@' + JSON.stringify([Math.round(performance.now() - t), Math.round(performance.now()), sources])); }
      return r;
    };
  });
  page.on('console', (m) => {
    const t = m.text();
    if (!t.startsWith('@')) return m.type() === 'error' && console.log('error', t.slice(0, 200));
    const [ms, at, sources] = JSON.parse(t.slice(1));
    all.push({ ms, sources });
    console.log(`${((Date.now() - start) / 1000).toFixed(1)} s  #${all.length}  ${ms} ms  lines ${sources.map((s) => s.split('\n').length).join('+')}`);
  });
  await page.goto(/^https?:/.test(where) ? where : `http://127.0.0.1:${server.address().port}/`);
  await page.waitForSelector('#go:not([hidden])', { timeout: 60e3 });
  await page.evaluate(() => { setTimeout(() => document.getElementById('go').click(), 50); });
  await new Promise((go) => setTimeout(go, Number(seconds) * 1000));
} catch (e) { console.log(String(e)); }
all.sort((a, b) => b.ms - a.ms);
console.log(`${all.length} programs, ${(all.reduce((n, p) => n + p.ms, 0) / 1000).toFixed(1)} s in all`);
all.slice(0, Number(process.env.KEEP ?? 6)).forEach((p, i) => p.sources.forEach((s, j) => writeFileSync(join(out, `${i}-${p.ms}ms-${j}.glsl`), s)));
server.close();
browser.process()?.kill();
process.exit(0);
