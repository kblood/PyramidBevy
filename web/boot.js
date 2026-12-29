// Fetches the program, waits for a click (a browser plays no sound before one), and starts it.
const $ = (id) => document.getElementById(id);
const stop = (words) => {
  $('page').classList.remove('gone');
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
  if (!document.createElement('canvas').getContext('webgl2')) throw new Error('this browser has no WebGL 2');
  const [{ default: init }, bytes] = await Promise.all([import('./game.js'), program()]);
  $('words').textContent = 'The torch burns.';
  $('bar').hidden = true;
  $('go').hidden = false;
  $('go').focus();
  if (!new URLSearchParams(location.search).has('auto')) await new Promise((go) => ($('go').onclick = go));
  $('page').classList.add('gone');
  $('game').focus();
  await init({ module_or_path: bytes }).catch((e) => {
    // winit leaves its first call by an exception that means nothing.
    if (!String(e).includes('Using exceptions for control flow')) throw e;
  });
} catch (e) {
  console.error(e);
  stop(`The game could not start: ${e.message ?? e}`);
}
