#!/usr/bin/env node
// The shaders of the web game. On Windows a browser translates each one for Direct3D: seconds a piece, much more on a busy machine.
//   node tools/web-shaders.mjs time <address or dir of build-web> [module folder with puppeteer-core]
//       starts the game like a player and says how long everything takes; ends with an error when it is too long.
//   node tools/web-shaders.mjs record <dir of build-web> [module folder]
//       goes through all stages and writes <dir>/shaders.json.gz, which web/boot.js has translated before the game begins.
// FLAGS="--use-angle=..." goes to Chrome. SwiftShader is quick at this, d3d11-warp is Windows without a graphics card.
import { createReadStream, existsSync, statSync, writeFileSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { extname, join, resolve } from 'node:path';
import { gzipSync } from 'node:zlib';
const [mode, where, modules = '.'] = process.argv.slice(2);
if (!['time', 'record'].includes(mode) || !where) { console.error('web-shaders: time or record, and where'); process.exit(2); }
const puppeteer = createRequire(join(resolve(modules), 'x.js'))('puppeteer-core');
const kinds = { '.html': 'text/html', '.js': 'text/javascript' };
const server = createServer((q, a) => {
  const file = join(resolve(where), decodeURIComponent(new URL(q.url, 'http://x').pathname).replace(/\/$/, '/index.html'));
  if (!existsSync(file)) return a.writeHead(404).end();
  a.writeHead(200, { 'content-type': kinds[extname(file)] ?? 'application/octet-stream', 'content-length': statSync(file).size });
  createReadStream(file).pipe(a);
});
await new Promise((go) => server.listen(0, '127.0.0.1', go));
const home = /^https?:/.test(where) ? where : `http://127.0.0.1:${server.address().port}/`;
const chrome = process.env.CHROME ?? ['C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome'].find(existsSync);
const flags = ['--mute-audio', '--ignore-gpu-blocklist', '--disable-gpu-shader-disk-cache', ...(process.env.FLAGS ?? '').split(' ').filter(Boolean)];
const browser = await puppeteer.launch({ executablePath: chrome, headless: true, timeout: 240e3, protocolTimeout: 900e3, args: flags, defaultViewport: { width: 1280, height: 720 } });
const since = (t) => ((Date.now() - t) / 1000).toFixed(1);
let bad = 0;
/// Every program the game itself makes, not those that web/boot.js has made for it: `got(milliseconds, vertex, fragment, names)`.
async function open(got) {
  const page = await browser.newPage();
  await page.exposeFunction('gotProgram', got);
  page.on('pageerror', (e) => { if (!String(e).includes('control flow')) { bad++; console.log('pageerror', String(e).slice(0, 300)); } });
  page.on('console', (m) => { if (m.type() === 'error') console.log('error', m.text().slice(0, 300)); });
  await page.evaluateOnNewDocument(() => {
    const p = WebGL2RenderingContext.prototype;
    const { linkProgram, getProgramParameter, bindAttribLocation } = p;
    const names = new WeakMap(), begun = new Map();
    p.bindAttribLocation = function (program, place, name) { names.set(program, [...(names.get(program) ?? []), [place, name]]); bindAttribLocation.call(this, program, place, name); };
    p.linkProgram = function (program) {
      if (this.canvas.id === 'game' && !program.early) begun.set(program, this.getAttachedShaders(program).sort((a, b) => this.getShaderParameter(b, this.SHADER_TYPE) - this.getShaderParameter(a, this.SHADER_TYPE)).map((s) => this.getShaderSource(s)));
      linkProgram.call(this, program);
    };
    p.getProgramParameter = function (program, what) {
      const t = performance.now(), r = getProgramParameter.call(this, program, what);
      if (what === this.LINK_STATUS && begun.has(program)) { window.gotProgram(Math.round(performance.now() - t), ...begun.get(program), names.get(program) ?? []); begun.delete(program); }
      return r;
    };
  });
  return page;
}
const lit = (page, ms) => page.waitForFunction(() => document.documentElement.dataset.game === 'on', { timeout: ms, polling: 250 });
try {
  if (mode === 'time') {
    const took = [];
    const page = await open((ms, _, fragment) => { took.push(ms); if (ms > 500) console.log(`  not made beforehand: ${ms} ms, ${fragment.length} letters`); });
    const start = Date.now();
    await page.goto(home);
    await page.waitForSelector('#go:not([hidden])', { timeout: 600e3 });
    const play = since(start), pressed = Date.now();
    await page.evaluate(() => { setTimeout(() => document.getElementById('go').click(), 20); });
    await lit(page, 600e3);
    const first = since(pressed);
    took.sort((a, b) => b - a);
    console.log(`Play is there after ${play} s, the first picture ${first} s later`);
    console.log(`${took.length} programs made by the game itself, ${(took.reduce((n, ms) => n + ms, 0) / 1000).toFixed(1)} s in all; the slowest: ${took.slice(0, 8).join(' ')} ms`);
    if (Number(first) > Number(process.env.MOST ?? 1e9)) { bad++; console.log('too long'); }
  } else {
    const sources = [], programs = [], known = new Set();
    const place = (text) => { let i = sources.indexOf(text); if (i < 0) i = sources.push(text) - 1; return i; };
    let soon = 0;
    for (const stage of ['title', 'arrival', 'maze', 'rush', 'wake', 'escape', 'dawn']) {
      const start = Date.now();
      const page = await open((_, vertex, fragment, names) => {
        const one = [place(vertex), place(fragment), names], key = JSON.stringify(one);
        if (!known.has(key)) { known.add(key); programs.push(one); }
      });
      // The picture that players get at first, not the lightest one of a machine without a graphics card.
      await page.evaluateOnNewDocument(() => localStorage.setItem('HollowPyramid', '1 0 0 1 0 0'));
      await page.goto(`${home}?from=${stage}&auto&cold`);
      await lit(page, 300e3);
      await new Promise((go) => setTimeout(go, 12e3));
      await page.close();
      if (stage === 'maze') soon = programs.length;
      console.log(`${stage}: ${programs.length} programs, ${since(start)} s`);
    }
    const all = gzipSync(JSON.stringify({ sources, programs, soon }), { level: 9 });
    writeFileSync(join(resolve(where), 'shaders.json.gz'), all);
    console.log(`${programs.length} programs of ${sources.length} shaders, ${soon} of them before the game begins; ${(all.length / 1000).toFixed(0)} kB packed`);
    if (soon < 5) bad++;
  }
} catch (e) { bad++; console.log(String(e)); }
server.close();
browser.process()?.kill();
process.exit(bad ? 1 : 0);
