// Fetches the program, waits for a click (a browser plays no sound before one), and starts it.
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

// The picture is drawn smaller than the window and stretched when the window has more points than the machine can fill.
// The game sees only a smaller window: the stage shrinks, and is scaled up again.
const pen = (() => {
  const g = document.createElement('canvas').getContext('webgl2');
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
    $('words').textContent = far === '100' ? 'Painting the walls... The first time this can take a minute.' : 'Carrying in the stones...';
  };
  new MutationObserver(look).observe(document.documentElement, { attributes: true, attributeFilter: ['data-game'] });
});

async function program() {
  const answer = await fetch('game_bg.wasm.gz');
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
  if (!pen) throw new Error('this browser has no WebGL 2');
  const [{ default: init }, bytes] = await Promise.all([import('./game.js'), program()]);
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
