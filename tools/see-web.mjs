#!/usr/bin/env node
// Opens the built game in a headless, silent Chrome, plays a little with real keys and mouse, and takes pictures:
//   node tools/see-web.mjs <dir of build-web, or an address> <dir for pictures> [module folder with puppeteer-core]
// Without a graphics card (CI): SOFT=1 draws on the processor, SIZE=640x360 makes it lighter, SLOW=4 waits four times as long, POINTS=2 is a fine screen.
import { createReadStream, existsSync, mkdirSync, statSync } from 'node:fs';
import { createServer } from 'node:http';
import { createRequire } from 'node:module';
import { extname, join, resolve } from 'node:path';
const [dir, out, modules = '.'] = process.argv.slice(2);
const puppeteer = createRequire(join(resolve(modules), 'x.js'))('puppeteer-core');
const kinds = { '.html': 'text/html', '.js': 'text/javascript', '.jpg': 'image/jpeg', '.png': 'image/png', '.glb': 'model/gltf-binary', '.ogg': 'audio/ogg', '.ttf': 'font/ttf' };
const server = createServer((q, a) => {
  const file = join(resolve(dir), decodeURIComponent(new URL(q.url, 'http://x').pathname).replace(/\/$/, '/index.html'));
  if (!existsSync(file)) return a.writeHead(404).end();
  a.writeHead(200, { 'content-type': kinds[extname(file)] ?? 'application/octet-stream', 'content-length': statSync(file).size });
  createReadStream(file).pipe(a);
});
await new Promise((go) => server.listen(0, '127.0.0.1', go));
mkdirSync(out, { recursive: true });
const chrome = process.env.CHROME ?? ['C:/Program Files/Google/Chrome/Application/chrome.exe', '/usr/bin/google-chrome'].find(existsSync);
const [width, height] = (process.env.SIZE ?? '1280x720').split('x').map(Number);
const slow = Number(process.env.SLOW ?? 1);
const soft = process.env.SOFT ? ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--no-sandbox'] : [];
const browser = await puppeteer.launch({ executablePath: chrome, headless: true, timeout: 240e3, protocolTimeout: 240e3, args: ['--mute-audio', `--window-size=${width},${height}`, '--ignore-gpu-blocklist', ...soft], defaultViewport: { width, height, deviceScaleFactor: Number(process.env.POINTS ?? 1) } });
let bad = 0;
try {
  const page = await browser.newPage();
  page.on('console', (m) => { if (['error', 'warn'].includes(m.type())) console.log(m.type(), m.text().slice(0, 300)); });
  page.on('pageerror', (e) => { bad += !String(e).includes('control flow'); console.log('pageerror', String(e).slice(0, 300)); });
  page.on('response', (r) => { if (r.status() >= 400) { bad++; console.log(r.status(), r.url()); } });
  const start = Date.now();
  const see = async (name) => { await page.screenshot({ path: join(out, `${name}.png`) }); console.log(((Date.now() - start) / 1000).toFixed(1), name); };
  const wait = (s) => new Promise((go) => setTimeout(go, s * 1000 * slow));
  const fps = () => page.evaluate(() => new Promise((go) => { let n = 0; const t = performance.now(); const f = () => { n++; const d = performance.now() - t; d < 3000 ? requestAnimationFrame(f) : go((n * 1000 / d).toFixed(1)); }; requestAnimationFrame(f); }));
  await page.goto(/^https?:/.test(dir) ? dir : `http://127.0.0.1:${server.address().port}/`);
  await page.waitForSelector('#go:not([hidden])', { timeout: 240e3 });
  console.log(await page.evaluate(() => { const g = document.createElement('canvas').getContext('webgl2'); return g.getParameter(g.getExtension('WEBGL_debug_renderer_info').UNMASKED_RENDERER_WEBGL); }));
  await see('1-page');
  await page.click('#go');
  const pressed = Date.now();
  await new Promise((go) => setTimeout(go, 1500)); await see('1b-waiting');
  await page.waitForSelector('#page.gone', { timeout: 300e3 });
  console.log('first picture after', ((Date.now() - pressed) / 1000).toFixed(1), 's; drawn at', await page.evaluate(() => { const c = document.getElementById('game'); return `${c.width}x${c.height}`; }));
  await wait(6); await see('2-title'); console.log('title fps', await fps());
  await page.keyboard.press('Enter');
  await wait(14); await see('3-film'); console.log('film fps', await fps());
  await page.keyboard.press('Escape');
  await wait(12); await see('4-maze'); console.log('maze fps', await fps());
  await page.mouse.click(width * 0.5, height * 0.5);
  await page.keyboard.down('KeyW'); await wait(2); console.log('mouse held', await page.evaluate(() => !!document.pointerLockElement)); await see('5-walk'); await page.keyboard.up('KeyW');
  await page.mouse.move(width * 0.7, height * 0.5, { steps: 8 }); await wait(1); await page.mouse.click(width * 0.7, height * 0.5); await wait(0.3); await see('6-swing');
  await page.keyboard.press('Tab'); await wait(1); await see('7-map'); await page.keyboard.press('Tab');
  await page.keyboard.press('Escape'); await wait(1); await see('8-pause');
  console.log('drawn at', await page.evaluate(() => { const c = document.getElementById('game'); return `${c.width}x${c.height}`; }));
} catch (e) { bad++; console.log(String(e)); } finally { await browser.close(); server.close(); }
process.exitCode = bad ? 1 : 0;
