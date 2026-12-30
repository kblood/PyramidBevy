// Fetches the program, waits for a click (a browser plays no sound before one), and starts it.
// Which build this is; tools/build-web.mjs puts it into the page.
const BUILD = new URL(import.meta.url).search;
const $ = (id) => document.getElementById(id);
const stop = (words) => {
  $('page').classList.remove('gone', 'busy');
  $('words').textContent = words;
  $('bar').hidden = $('go').hidden = true;
};
window.addEventListener('error', (e) => stop(`The game has stopped: ${e.message}`));

// The game's sound begins with the first click or key, also when a tab was away.
const Context = window.AudioContext;
if (Context) {
  const all = [];
  window.AudioContext = class extends Context {
    constructor(...a) {
      super(...a);
      all.push(this);
    }
  };
  for (const kind of ['pointerdown', 'keydown']) window.addEventListener(kind, () => all.forEach((c) => c.state === 'suspended' && c.resume()), true);
}
// Esc gives the mouse back and the browser keeps that key for itself. The game hears of it here, unless it let go of the mouse itself.
let own = false;
// A browser hands the mouse over only just after a click or a key. A film can end long after the last one: then the game
// gets the mouse with the next click.
let wanted = false;
const ask = $('game').requestPointerLock.bind($('game'));
const take = () => {
  if (wanted && !document.pointerLockElement) Promise.resolve(ask()).catch(() => {});
};
$('game').requestPointerLock = () => {
  wanted = true;
  take();
};
$('game').addEventListener('pointerdown', take);
const exit = document.exitPointerLock.bind(document);
document.exitPointerLock = () => {
  wanted = false;
  own = !!document.pointerLockElement;
  exit();
};
document.addEventListener('pointerlockchange', () => {
  if (!document.pointerLockElement && !own) {
    for (const kind of ['keydown', 'keyup']) $('game').dispatchEvent(new KeyboardEvent(kind, { key: 'Escape', code: 'Escape', bubbles: true }));
  }
  own = false;
});
$('game').addEventListener('contextmenu', (e) => e.preventDefault());

// Bevy's shaders carry shadows that this game has none of, and Windows spends most of its time on them.
const lean = (text) => {
  for (const name of ['sample_shadow_cubemap_pcss', 'sample_shadow_map_pcss', 'fetch_spot_shadow']) {
    const at = text.search(new RegExp(`^float \\w*${name}\\(`, 'm'));
    const from = at < 0 ? -1 : text.indexOf('{\n', at);
    const to = from < 0 ? -1 : text.indexOf('\n}\n', from);
    if (to > 0) text = `${text.slice(0, from)}{\nreturn 1.0;${text.slice(to)}`;
  }
  // The sun's shadow, worked out four times over. In WebGL it has a single cascade, so there is no next one to fade into; and the
  // haze begins farther out than the shadow reaches.
  return text
    .replace(/= \w*sample_directional_cascade\(\w+, next_cascade_index,[^;]*\);/, '= 1.0;')
    .replace(/= \w*fetch_directional_shadow\(\w+, fragment_world_position_vec4_,[^;]*\);/, '= 1.0;');
};
// The first time, the browser translates every shader for the graphics card. The game asks for one at a time and stands still
// meanwhile. So they are all made beforehand, several at once, and handed to the game when it asks for the same;
// tools/web-shaders.mjs has written them down. (Browsers have a store for this, but it does not see that they are the same.)
// `soon` is done when the first stages can be drawn, the others follow while one plays.
const kept = new Map(); // By what a program is made of: the program, or null when the game was quicker.
const gl2 = WebGL2RenderingContext.prototype;
const { shaderSource, attachShader, bindAttribLocation, linkProgram, deleteProgram } = gl2;
const key = (vertex, fragment, names) => JSON.stringify([vertex, fragment, names]);
{
  const text = new WeakMap();
  const made = new WeakMap(); // What the game has put into a program.
  const real = new WeakMap(); // The game's program -> the one that takes its place.
  gl2.shaderSource = function (shader, words) {
    words = lean(words);
    text.set(shader, words);
    shaderSource.call(this, shader, words);
  };
  const parts = (program) => made.get(program) ?? made.set(program, { names: [] }).get(program);
  gl2.attachShader = function (program, shader) {
    parts(program)[this.getShaderParameter(shader, this.SHADER_TYPE)] = text.get(shader);
    attachShader.call(this, program, shader);
  };
  gl2.bindAttribLocation = function (program, place, name) {
    parts(program).names.push([place, name]);
    bindAttribLocation.call(this, program, place, name);
  };
  gl2.linkProgram = function (program) {
    const of = parts(program);
    const what = key(of[this.VERTEX_SHADER], of[this.FRAGMENT_SHADER], of.names);
    const early = kept.get(what);
    kept.set(what, null);
    if (early) real.set(program, early);
    else linkProgram.call(this, program);
  };
  gl2.deleteProgram = function (program) {
    if (real.has(program)) deleteProgram.call(this, real.get(program));
    deleteProgram.call(this, program);
  };
  for (const name of ['useProgram', 'validateProgram', 'getProgramParameter', 'getProgramInfoLog', 'getUniform', 'getUniformLocation', 'getUniformIndices', 'getUniformBlockIndex', 'uniformBlockBinding', 'getActiveUniform', 'getActiveUniforms', 'getActiveUniformBlockName', 'getActiveUniformBlockParameter', 'getActiveAttrib', 'getAttribLocation', 'getFragDataLocation']) {
    const was = gl2[name];
    gl2[name] = function (program, ...more) {
      return was.call(this, real.get(program) ?? program, ...more);
    };
  }
}
async function warm(show) {
  const answer = await fetch(`shaders.json.gz${BUILD}`).catch(() => null);
  if (!answer?.ok) return;
  let body = answer.body;
  if (answer.headers.get('content-encoding') !== 'gzip') body = body.pipeThrough(new DecompressionStream('gzip'));
  const { sources, programs, soon } = await new Response(body).json();
  // The game gets this same context when it asks, so it has to be made the way wgpu makes it.
  const gl = $('game').getContext('webgl2', { antialias: false });
  const x = gl?.getExtension('KHR_parallel_shader_compile');
  if (!x) return;
  const shaders = new Map();
  const shader = (kind, n) => {
    if (!shaders.has(n)) {
      const s = gl.createShader(kind);
      shaderSource.call(gl, s, sources[n]);
      gl.compileShader(s);
      shaders.set(n, s);
    }
    return shaders.get(n);
  };
  // Not more at once than leaves the machine some air.
  const many = Math.max(2, Math.min(6, (navigator.hardwareConcurrency ?? 4) >> 1));
  let next = 0;
  let left = soon;
  await new Promise((go) => {
    const doing = new Set();
    const step = () => {
      if (gl.isContextLost()) return go();
      for (const one of doing) {
        // Null: it was deleted, the game is done with it.
        if (gl.getProgramParameter(one.program, x.COMPLETION_STATUS_KHR) === false) continue;
        doing.delete(one);
        if (one.n < soon) left--;
      }
      while (doing.size < many && next < programs.length) {
        const n = next++;
        const [vertex, fragment, names] = programs[n];
        const what = key(sources[vertex], sources[fragment], names);
        if (kept.has(what)) {
          if (n < soon) left--;
          continue;
        }
        const program = gl.createProgram();
        program.early = true;
        attachShader.call(gl, program, shader(gl.VERTEX_SHADER, vertex));
        attachShader.call(gl, program, shader(gl.FRAGMENT_SHADER, fragment));
        for (const [place, name] of names) bindAttribLocation.call(gl, program, place, name);
        linkProgram.call(gl, program);
        kept.set(what, program);
        doing.add({ program, n });
      }
      show(soon - left, soon);
      if (left <= 0) go();
      if (doing.size || next < programs.length) setTimeout(step, 30);
      else shaders.forEach((s) => gl.deleteShader(s));
    };
    step();
  });
}

// The picture is drawn smaller than the window and stretched when the window has more points than the machine can fill.
// The game sees only a smaller window: the stage shrinks, and is scaled up again.
let refused = ''; // Why the browser gives no WebGL 2, in its own words.
const pen = (() => {
  const c = document.createElement('canvas');
  c.addEventListener('webglcontextcreationerror', (e) => (refused = e.statusMessage));
  const g = c.getContext('webgl2');
  if (!g) return null;
  const more = g.getExtension('WEBGL_debug_renderer_info');
  const name = String(g.getParameter(more ? more.UNMASKED_RENDERER_WEBGL : g.RENDERER));
  g.getExtension('WEBGL_lose_context')?.loseContext();
  return name;
})();
const soft = /swiftshader|llvmpipe|softpipe|basic render|software/i.test(pen ?? '');
const LEAST = 640 * 360;
let most = soft ? LEAST : 1920 * 1080;
const fit = () => {
  const k = Math.max(1, Math.sqrt((innerWidth * innerHeight * devicePixelRatio ** 2) / most));
  Object.assign($('stage').style, { width: `${innerWidth / k}px`, height: `${innerHeight / k}px`, transform: k > 1 ? `scale(${k})` : '' });
};
fit();
window.addEventListener('resize', fit);
if (soft) {
  $('slow').hidden = false;
  // The lightest picture, unless the player has chosen one.
  try {
    if (!localStorage.getItem('HollowPyramid')) localStorage.setItem('HollowPyramid', '0 0.8 0.7 1 0 0');
  } catch {}
}
// Half of the pictures of some seconds took longer than this many milliseconds; nothing while the page is not seen.
const pace = () => new Promise((go) => {
  const took = [];
  let last = 0;
  let all = 0;
  const step = (now) => {
    if (document.hidden) return go(null);
    if (last) {
      took.push(now - last);
      all += now - last;
    }
    last = now;
    if (all > 4000 && took.length > 5) go(took.sort((a, b) => a - b)[took.length >> 1]);
    else requestAnimationFrame(step);
  };
  requestAnimationFrame(step);
});
// Slower than 28 pictures a second: fewer points, as long as that helps.
async function ease() {
  for (;;) {
    const was = await pace();
    if (was === null) await new Promise((go) => document.addEventListener('visibilitychange', go, { once: true }));
    if (was === null || was < 36) {
      await new Promise((go) => setTimeout(go, 6000));
      continue;
    }
    const before = most;
    const now = Math.min(most, innerWidth * innerHeight * devicePixelRatio ** 2);
    if (now <= LEAST) return;
    most = Math.max(LEAST, now * 0.55);
    fit();
    await new Promise((go) => setTimeout(go, 1500));
    const is = await pace();
    if (is !== null && is > was * 0.9) {
      // It was not the points. Then rather a sharp picture.
      most = before;
      fit();
      return;
    }
  }
}
// The page stays until the game has a picture. While shaders are made the browser stands still for seconds at a time.
const ready = new Promise((go) => {
  const look = () => {
    const far = document.documentElement.dataset.game;
    if (far === undefined) return;
    if (far === 'on') return go();
    $('bar').firstElementChild.style.width = `${far}%`;
    $('words').textContent = far === '100' ? 'Lighting the torch...' : 'Carrying in the stones...';
  };
  new MutationObserver(look).observe(document.documentElement, { attributes: true, attributeFilter: ['data-game'] });
});

async function program() {
  const answer = await fetch(`game_bg.wasm.gz${BUILD}`);
  if (!answer.ok) throw new Error(`the server says ${answer.status}`);
  const all = Number(answer.headers.get('content-length')) || 14e6;
  let came = 0;
  const count = new TransformStream({
    transform(part, on) {
      came += part.byteLength;
      $('bar').firstElementChild.style.width = `${Math.min(100, (came / all) * 100)}%`;
      on.enqueue(part);
    },
  });
  // Some servers unpack it on the way.
  const packed = answer.headers.get('content-encoding') !== 'gzip';
  let body = answer.body.pipeThrough(count);
  if (packed) body = body.pipeThrough(new DecompressionStream('gzip'));
  return new Response(body, { headers: { 'content-type': 'application/wasm' } }).arrayBuffer();
}

try {
  if (pen === null) {
    await new Promise((go) => setTimeout(go, 100)); // The browser's reason may come a moment later.
    // Often after a graphics program has stood still or crashed: the browser then shuts WebGL off until it is started again.
    throw new Error(`the browser gives no WebGL 2 just now. Close the whole browser and open it again. If that does not help, turn on graphics acceleration in its settings.${refused && ` (The browser says: ${refused})`}`);
  }
  const [{ default: init }, bytes] = await Promise.all([import(`./game.js${BUILD}`), program()]);
  if (!new URLSearchParams(location.search).has('cold')) {
    $('words').textContent = 'Painting the walls... Only the first time.';
    await warm((n, all) => ($('bar').firstElementChild.style.width = `${(n / all) * 100}%`));
  }
  $('words').textContent = 'The torch burns.';
  $('bar').hidden = true;
  $('go').hidden = false;
  $('go').focus();
  if (!new URLSearchParams(location.search).has('auto')) await new Promise((go) => ($('go').onclick = go));
  $('go').hidden = true;
  $('bar').hidden = false;
  $('bar').firstElementChild.style.width = '0';
  $('words').textContent = 'Opening the pyramid...';
  $('page').classList.add('busy');
  $('game').focus();
  ready.then(() => {
    $('page').classList.add('gone');
    ease();
  });
  // Let the page be drawn once before the browser is kept busy.
  await new Promise((go) => setTimeout(go, 60));
  await init({ module_or_path: bytes }).catch((e) => {
    // winit leaves its first call by an exception that means nothing.
    if (!String(e).includes('Using exceptions for control flow')) throw e;
  });
} catch (e) {
  console.error(e);
  stop(`The game could not start: ${e.message ?? e}`);
}
