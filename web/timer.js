// Rest and general timer (ADR 0019). It runs from a saved end time, not a counter, so a reload,
// a tab switch or a locked phone loses no time. A web page can't alert while it is hidden, so the
// screen is kept on while a timer runs, where the browser allows it.
const KEY = 'klift.timer';
const STALE_MS = 10 * 60 * 1000;  // a "Rest over" older than this is cleared on load

const read = () => { try { return JSON.parse(localStorage.getItem(KEY)); } catch { return null; } };
const write = v => { try { v ? localStorage.setItem(KEY, JSON.stringify(v)) : localStorage.removeItem(KEY); } catch { /* private mode */ } };
export const fmt = s => `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}`;

let st = null;        // { end, left, total, label, doneTxt, over, endedAt }: end is set while running, left while paused
let el = {}, onEnd = () => {}, tick = null, ctx = null, lock = null, lastBeep = null;

const now = () => Date.now();
const leftMs = () => (!st ? 0 : st.over ? 0 : st.end != null ? Math.max(0, st.end - now()) : st.left);

// ---- sound: short ticks at 3, 2, 1 and a longer double beep at 0 -----------------------------
export function prime() {  // call from a tap: browsers only start audio after a user gesture
  try {
    ctx ||= new (window.AudioContext || window.webkitAudioContext)();
    if (ctx.state === 'suspended') ctx.resume();
  } catch { ctx = null; }
}
function tone(freq, ms, at = 0, gain = 0.2) {
  if (!ctx) return;
  const t = ctx.currentTime + at, o = ctx.createOscillator(), g = ctx.createGain();
  o.type = 'sine'; o.frequency.value = freq;
  g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(gain, t + 0.01);
  g.gain.exponentialRampToValueAtTime(0.0001, t + ms / 1000);
  o.connect(g).connect(ctx.destination); o.start(t); o.stop(t + ms / 1000 + 0.02);
}
const countdownTick = () => tone(660, 90, 0, 0.12);
const finalBeep = () => { tone(880, 220); tone(880, 220, 0.3); tone(1175, 420, 0.6); };

// ---- keep the screen on while a timer runs ----------------------------------------------------
async function holdScreen(on) {
  if (!('wakeLock' in navigator)) return;
  try {
    if (on && !lock) { lock = await navigator.wakeLock.request('screen'); lock.addEventListener('release', () => { lock = null; }); }
    if (!on && lock) { await lock.release(); lock = null; }
  } catch { lock = null; }  // denied, or the page is hidden
}

// ---- state ------------------------------------------------------------------------------------
function save() { write(st); render(); }
function run(on) {
  clearInterval(tick); tick = null;
  if (on) tick = setInterval(step, 250);
  holdScreen(on);
}
function step() {
  if (!st || st.over || st.end == null) return;
  const s = Math.ceil(leftMs() / 1000);
  if (s <= 3 && s >= 1 && lastBeep !== s && !document.hidden) { lastBeep = s; countdownTick(); }
  if (s <= 0) finish(true); else render();
}
function finish(live) {
  st = { ...st, over: true, end: null, left: 0, endedAt: now() };
  run(false); save();
  if (live && !document.hidden) { finalBeep(); navigator.vibrate?.([200, 100, 200]); }
  onEnd(st);
}

/** Start a countdown of `seconds` (replaces any running timer). `doneTxt` shows when it ends. */
export function start(seconds, label, doneTxt = 'Rest over') {
  if (!(seconds > 0)) return;
  prime();
  st = { end: now() + seconds * 1000, left: null, total: seconds * 1000, label, doneTxt, over: false, endedAt: null };
  lastBeep = null; save(); run(true);
}
export function add(seconds) {
  if (!st) return;
  if (st.over) { start(seconds, st.label, st.doneTxt); return; }
  const left = Math.max(0, leftMs() + seconds * 1000);
  if (st.end != null) st.end = now() + left; else st.left = left;
  st.total = Math.max(st.total, left);
  if (seconds > 0) lastBeep = null;
  if (left === 0) { finish(true); return; }
  save();
}
export function toggle() {
  if (!st || st.over) return;
  prime();
  if (st.end != null) { st.left = leftMs(); st.end = null; run(false); }
  else { st.end = now() + st.left; st.left = null; run(true); }
  save();
}
export function stop() { st = null; lastBeep = null; run(false); save(); }
export const running = () => !!st && !st.over;

// ---- view -------------------------------------------------------------------------------------
function render() {
  const on = !!st;
  el.bar.hidden = !on;
  document.documentElement.classList.toggle('timing', on);
  if (!on) return;
  const ms = leftMs(), paused = !st.over && st.end == null;
  el.bar.classList.toggle('over', !!st.over);
  el.bar.classList.toggle('paused', paused);
  el.time.textContent = st.over ? st.doneTxt || 'Rest over' : fmt(Math.ceil(ms / 1000));
  el.label.textContent = st.over ? st.label : paused ? `${st.label} · paused` : st.label;
  el.fill.style.transform = `scaleX(${st.total ? ms / st.total : 0})`;  // CSSOM: allowed by the CSP
  el.pause.textContent = paused ? 'Resume' : 'Pause';
  el.minus.hidden = el.pause.hidden = !!st.over;
  el.skip.textContent = st.over ? 'Dismiss' : 'Skip';
  el.skip.setAttribute('aria-label', st.over ? 'Dismiss the timer' : 'Skip the rest of this timer');
}

export function initTimer(elements, handlers = {}) {
  el = elements; onEnd = handlers.onEnd || onEnd;
  st = read();
  if (st && st.over && now() - (st.endedAt || 0) > STALE_MS) st = null;
  if (st && !st.over && st.end != null && st.end <= now()) finish(false);  // it ended while the app was closed
  el.minus.onclick = () => add(-15);
  el.plus.onclick = () => add(15);
  el.pause.onclick = toggle;
  el.skip.onclick = stop;
  document.addEventListener('visibilitychange', () => {
    if (document.hidden || !st) return;
    if (!st.over && st.end != null) { if (st.end <= now()) finish(false); else { run(true); render(); } }
  });
  addEventListener('storage', e => { if (e.key === KEY) { st = read(); run(running() && st.end != null); render(); } });  // another tab
  if (running() && st.end != null) run(true);
  render();
}
