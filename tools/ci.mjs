#!/usr/bin/env node
// What GitHub built: node tools/ci.mjs            the newest run, its jobs, and the errors of failed ones
//                    node tools/ci.mjs wait <job>          the same, as soon as that job has ended (at most 40 minutes)
//                    node tools/ci.mjs get <name> <dir>    fetches and unpacks an artifact of the newest run, waits two minutes for it
// WORKFLOW=site looks at the check of the public page instead.
import { execFileSync, spawnSync } from 'node:child_process';
import { existsSync, mkdirSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
const env = { ...process.env, GCM_INTERACTIVE: 'never', GIT_TERMINAL_PROMPT: '0' };
const token = /^password=(.*)$/m.exec(execFileSync('git', ['credential', 'fill'], { input: 'protocol=https\nhost=github.com\n\n', env }).toString())?.[1];
const api = (path) => fetch(path.startsWith('http') ? path : `https://api.github.com/repos/kblood/PyramidBevy/${path}`, { headers: { authorization: `Bearer ${token}`, 'user-agent': 'ci' } });
const json = async (path) => (await api(path)).json();
const unpack = (zip) => spawnSync('python', ['-I', '-m', 'zipfile', '-e', zip, dir]).status === 0;
const [what, name, dir] = process.argv.slice(2);
if (what === 'get') {
  // It shows up some seconds after its job has ended. An older one would be the wrong program.
  const { workflow_runs: [r] } = await json(`actions/workflows/${process.env.WORKFLOW ?? 'build'}.yml/runs?per_page=1`);
  let a;
  for (let i = 0; i < 12 && !a; i++) {
    if (i) await new Promise((go) => setTimeout(go, 10e3));
    a = (await json(`actions/runs/${r.id}/artifacts?name=${name}`)).artifacts?.[0];
  }
  if (!a) { console.log(`not there: ${name} of ${r.head_sha.slice(0, 7)}`); process.exit(1); }
  mkdirSync(dir, { recursive: true });
  const zip = join(dir, 'artifact.zip'); // It may hold a file called <name>.zip.
  writeFileSync(zip, Buffer.from(await (await api(a.archive_download_url)).arrayBuffer()));
  console.log(a.created_at, a.workflow_run.head_sha.slice(0, 7), (a.size_in_bytes / 1e6).toFixed(1), 'MB', unpack(zip) && (!existsSync(join(dir, `${name}.zip`)) || unpack(join(dir, `${name}.zip`))) ? 'unpacked' : 'NOT unpacked');
} else {
  if (what === 'wait') {
    const { workflow_runs: [r] } = await json(`actions/workflows/${process.env.WORKFLOW ?? 'build'}.yml/runs?per_page=1`);
    for (const end = Date.now() + 40 * 60e3; Date.now() < end; await new Promise((go) => setTimeout(go, 20e3))) {
      const { jobs } = await json(`actions/runs/${r.id}/jobs`);
      if (jobs.some((j) => j.status === 'completed' && (j.name === name || j.conclusion === 'failure'))) break;
    }
  }
  const { workflow_runs: runs } = await json(`actions/workflows/${process.env.WORKFLOW ?? 'build'}.yml/runs?per_page=1`);
  const r = runs[0];
  console.log(r.head_sha.slice(0, 7), r.display_title, r.status, r.conclusion ?? '');
  for (const j of (await json(`actions/runs/${r.id}/jobs`)).jobs) {
    console.log(`  ${j.name}: ${j.status} ${j.conclusion ?? ''} ${j.steps.find((s) => s.status === 'in_progress')?.name ?? ''}`);
    if (j.conclusion === 'failure') {
      const log = await (await api(`actions/jobs/${j.id}/logs`)).text();
      const lines = log.split('\n').map((l) => l.replace(/^\S+Z /, ''));
      const end = lines.findIndex((l) => l.startsWith('##[error]'));
      const bad = lines.flatMap((l, i) => (/^error|panicked|FAILED|ERROR/.test(l) ? lines.slice(i, i + 9) : []));
      console.log((bad.length ? bad : lines.slice(Math.max(0, end - 60), end + 1)).slice(0, 90).map((l) => `    ${l.slice(0, 220)}`).join('\n'));
    }
  }
}
