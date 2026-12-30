#!/usr/bin/env node
// Makes a folder of static files that runs the game in a browser: node tools/build-web.mjs --out <dir> [--program <file.wasm>]
// Needs the target wasm32-unknown-unknown and wasm-bindgen in the version of Cargo.lock; uses wasm-opt if it is there.
import { spawnSync } from 'node:child_process';
import { createHash } from 'node:crypto';
import { cpSync, mkdirSync, readFileSync, rmSync, statSync, writeFileSync } from 'node:fs';
import { homedir } from 'node:os';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { gzipSync } from 'node:zlib';

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const value = (name) => { const i = process.argv.indexOf(name); return i > 0 ? process.argv[i + 1] : undefined; };
const fail = (words) => { console.error(`build-web: ${words}`); process.exit(2); };
const run = (command, args) => { const r = spawnSync(command, args, { cwd: ROOT, stdio: 'inherit', windowsHide: true }); if (r.status !== 0) fail(`${command}: ${r.error?.message ?? `exit ${r.status}`}`); };
const has = (command) => spawnSync(command, ['--version'], { encoding: 'utf8', windowsHide: true }).stdout?.trim();
if (!value('--out')) fail('--out <dir> is needed');
const out = resolve(value('--out'));

const wanted = /name = "wasm-bindgen"\r?\nversion = "([^"]+)"/.exec(readFileSync(join(ROOT, 'Cargo.lock'), 'utf8'))[1];
if (has('wasm-bindgen')?.split(' ')[1] !== wanted) fail(`cargo install wasm-bindgen-cli --version ${wanted} --locked`);
let program = value('--program');
if (!program) {
  // Panic messages carry paths; the names of this machine's folders do not go into them.
  const names = [[homedir(), 'home'], [ROOT, 'pyramid']];
  const flags = names.map(([from, to]) => `--remap-path-prefix=${from}=${to}`);
  run('cargo', ['build', '--locked', '--profile', 'web', '--target', 'wasm32-unknown-unknown', '--bin', 'HollowPyramid', '--config', `target.wasm32-unknown-unknown.rustflags=${JSON.stringify(flags)}`]);
  program = join(process.env.CARGO_TARGET_DIR ?? join(ROOT, 'target'), 'wasm32-unknown-unknown/web/HollowPyramid.wasm');
}
mkdirSync(out, { recursive: true });
run('wasm-bindgen', ['--target', 'web', '--no-typescript', '--out-dir', out, '--out-name', 'game', program]);
const raw = join(out, 'game_bg.wasm');
if (has('wasm-opt')) {
  const features = ['bulk-memory', 'bulk-memory-opt', 'call-indirect-overlong', 'multivalue', 'mutable-globals', 'nontrapping-float-to-int', 'reference-types', 'sign-ext'];
  run('wasm-opt', ['-Oz', '--mvp-features', ...features.map((f) => `--enable-${f}`), '--strip-debug', '--strip-producers', raw, '-o', raw]);
} else console.warn('build-web: without wasm-opt the program is larger');
writeFileSync(`${raw}.gz`, gzipSync(readFileSync(raw), { level: 9 }));
rmSync(raw);
for (const f of ['index.html', 'boot.js', 'project.md']) cpSync(join(ROOT, 'web', f), join(out, f));
// A browser may still hold some files of an older version, and they do not fit together. So the page asks for its own ones.
const mark = createHash('sha256');
for (const f of ['boot.js', 'game.js', 'game_bg.wasm.gz']) mark.update(readFileSync(join(out, f)));
const page = readFileSync(join(out, 'index.html'), 'utf8');
if (!page.includes('src="boot.js"')) fail('index.html has no boot.js');
writeFileSync(join(out, 'index.html'), page.replace('src="boot.js"', `src="boot.js?${mark.digest('hex').slice(0, 10)}"`));
rmSync(join(out, 'assets'), { recursive: true, force: true });
cpSync(join(ROOT, 'assets'), join(out, 'assets'), { recursive: true });
cpSync(join(ROOT, 'CREDITS.md'), join(out, 'CREDITS.md'));
console.log(`${out}: program ${(statSync(`${raw}.gz`).size / 1e6).toFixed(1)} MB packed`);
