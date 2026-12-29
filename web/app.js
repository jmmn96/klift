import { claims, createAuth, withApple } from './auth.js';
import { drawBody, MUSCLES, LABEL } from './body.js';
import { initTimer, start as startTimer, fmt } from './timer.js';
import { pcls, plates, barHtml, samePlates, stack } from './plates.js';
import { rmBest, newRecord, addToBests, showRecord, recordImage } from './record.js';
import { readLog, saveLog, clearLog } from './cache.js';
import { planSets, linesOf, lineTxt } from './routine.js';
import { CHOICES, muscleIn, byMuscle } from './find.js';
import { moveOf, drawMove } from './moves.js';

// ---------- helpers ------------------------------------------------------------
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const pad = n => String(n).padStart(2, '0');
const iso = d => d.getFullYear() + '-' + pad(d.getMonth() + 1) + '-' + pad(d.getDate());
const today = () => iso(new Date());
const daysAgo = n => { const d = new Date(); d.setDate(d.getDate() - n); return d; };
const toD = s => { const [y, m, d] = s.split('-').map(Number); return new Date(y, m - 1, d); };
const fd = s => {
  if (s === today()) return 'Today';
  if (s === iso(daysAgo(1))) return 'Yesterday';
  const d = toD(s);
  return d.toLocaleDateString('en-GB', { weekday: 'short', day: 'numeric', month: 'short', ...(d.getFullYear() !== new Date().getFullYear() && { year: 'numeric' }) });
};
const fullDay = s => toD(s).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' });
const fds = s => toD(s).toLocaleDateString('en-GB', { day: 'numeric', month: 'short' });
const num = v => { if (v == null || v === '') return null; const n = parseFloat(String(v).replace(',', '.')); return Number.isFinite(n) ? n : null; };
const int = v => { const n = num(v); return n == null ? null : Math.round(n); };
const kg = n => String(Math.round(n * 100) / 100);
const norm = s => String(s).toLowerCase().replace(/&/g, ' and ').replace(/[^\p{L}\p{M}\p{N}]+/gu, ' ').trim();  // letters and digits of any script
const LS = {
  get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch { return d; } },
  set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* private mode */ } },
  del(k) { try { localStorage.removeItem(k); } catch { /* private mode */ } },
};
const upsert = (arr, o) => { const i = arr.findIndex(x => x.id === o.id); i < 0 ? arr.push(o) : (arr[i] = o); };
const SCALE = { rx: 'Rx', scaled: 'Scaled', rx_plus: 'Rx+' };
const short = s => { const t = String(s || '').split('\n').map(x => x.trim()).filter(Boolean).slice(0, 3).join(' · ').replace(/:\s*·/g, ':'); return t.length > 90 ? t.slice(0, 89) + '…' : t; };

let tt;
function toast(msg, undo) {
  const t = $('#toast');
  t.replaceChildren();
  const s = document.createElement('span'); s.textContent = msg; t.append(s);
  if (undo) {
    const b = document.createElement('button'); b.textContent = 'Undo';
    b.onclick = () => { t.hidden = true; undo().catch(e => toast(e.message)); };
    t.append(b);
  }
  t.hidden = false;
  clearTimeout(tt); tt = setTimeout(() => { t.hidden = true; }, undo ? 7000 : 2600);
}
const busy = (sel, on) => { const b = $(sel); if (b) b.disabled = on; };

// ---------- state ---------------------------------------------------------------
let auth;
const S = { ex: [], exId: new Map(), use: new Map(), sessions: [], cur: LS.get('klift.cur', null), entries: [], results: [], wods: [],
  bw: [], bests: {}, routines: [], runs: [], me: {}, settings: { body_type: null }, set: LS.get('klift.settings', { bar: '20', round: '1' }) };
// pre: a suggestion from last time (ADR 0021). It is saved only once it is ticked (done) or typed in (pre goes off).
const blankSet = () => ({ w: '', r: '', rpe: '', side: null, wu: false, done: false, pre: false });
let L = { id: null, sid: null, ex: null, sets: [blankSet()], notes: '' }, act = 0;
let W = { id: null, sid: null, wodId: '', scale: 'rx', score: {}, back: 'session', mus: { p: [], s: [] } };
let MM = { mode: LS.get('klift.bodymode', 'weight'), days: 7, view: 'front', sel: null, edit: null };
let recEx = null, recMode = 'lifts', baseAuto = true, chartR = [], chartB = { pts: [], avg: [] };

// While the copy on this device is on screen, everything else waits for the fresh log (ADR 0023), so
// nothing saved in the meantime can be overwritten by it.
let ready = Promise.resolve(), uid = null, saving = null, stale = false;  // stale: showing the saved copy
// The copy is written a moment after a change. Until then klift.behind says that the copy misses something, so a
// start in between waits for the fresh log instead of showing a log without the lift you just saved.
let sending = 0;  // changes on their way to the server
const keepCopy = () => { clearTimeout(saving); saving = setTimeout(writeCopy, 800); };
async function writeCopy() {
  const mine = saving; clearTimeout(mine);
  if (uid && await saveLog(uid, snapshot()) && saving === mine && !sending) { saving = null; LS.del('klift.behind'); }
}
const dropCopy = () => { clearTimeout(saving); saving = uid = null; LS.del('klift.behind'); return clearLog(); };  // signed out: nothing stays here (ADR 0023)
const snapshot = () => ({ me: S.me, consent: S.consent, settings: S.settings, exercises: S.ex, wods: S.wods, sessions: S.sessions, entries: S.entries, results: S.results, bodyweight: S.bw, bests: S.bests, routines: S.routines, runs: S.runs });

async function api(path, { method = 'GET', body, type } = {}) {
  if (path !== '/bootstrap') await ready;
  const h = { Accept: 'application/json' };
  const t = await auth.token();
  if (t) h.Authorization = 'Bearer ' + t;
  if (body !== undefined) h['Content-Type'] = type || 'application/json';
  const init = { method, headers: h, body: body === undefined ? undefined : type ? body : JSON.stringify(body) };
  if (method === 'GET') return answer(await read(path, init));
  sending++; LS.set('klift.behind', true);
  try { return await answer(await fetch('/api/v1' + path, init)); } finally { sending--; if (uid) keepCopy(); }
}
/** Tries again while the database wakes, for about two minutes. Only for reading: a save may have arrived. */
async function read(path, init) {
  for (let n = 1; ; n++) {
    const r = await fetch('/api/v1' + path, init);
    if ((r.status !== 503 && r.status !== 504) || n === 5) return r;
    $('#boot').textContent = 'The database is still waking. Trying again…';
    await new Promise(ok => setTimeout(ok, 1000 * (+r.headers.get('Retry-After') || 3)));
  }
}
async function answer(r) {
  if (r.status === 401 && auth.mode === 'oidc') { showGate(); throw new Error('Please sign in again'); }
  if (!r.ok) {
    let m = `${r.status} ${r.statusText}`;
    try { const j = await r.json(); m = typeof j.detail === 'string' ? j.detail : (j.detail?.[0]?.msg || m); } catch { /* not json */ }
    throw new Error(m);
  }
  return r.status === 204 ? null : r.json();
}

// ---------- the loaded bar -----------------------------------------------------------
const isBarbell = e => e && e.equipment === 'barbell';
const STEP = { barbell: 2.5, dumbbell: 2, kettlebell: 4 };
const RACK = [25, 20, 15, 10, 5, 2.5];
const stk = (ex, w) => (isBarbell(ex) && w > 0 ? stack(w, +S.set.bar) : '');
let onBar = null;  // plates drawn last, so only new ones slide on
let asMove = false;  // barbell lifts: the movement instead of the loaded bar. Each lift opens on the bar

function drawBar() {
  const e = L.ex, s = L.sets[act] || L.sets[L.sets.length - 1], w = num(s?.w), bar = +S.set.bar, box = $('#barbox');
  if (!e) return;
  $('#bigw').innerHTML = (w != null ? kg(w) : '–') + '<small>kg</small>';
  let html = barHtml(), cap = '', empty = true, out = null;
  if (isBarbell(e)) {
    if (w == null) cap = 'Tap a plate, or type a weight';
    else {
      const r = plates(w, bar);
      if (!r) cap = `Lighter than the ${bar} kg bar`;
      else {
        out = r.out; empty = false;
        html = barHtml(out, onBar ? samePlates(onBar, out) : 0);
        cap = out.length ? `${bar} kg bar + ${out.join(' · ')} each side` : `Empty ${bar} kg bar`;
        if (r.left) cap += ` (${kg(r.left)} kg won't load)`;
      }
    }
  } else cap = { dumbbell: 'Weight per hand', kettlebell: 'Weight per bell', bodyweight: 'Bodyweight: add kg only if you load it' }[e.equipment] || '';
  const same = onBar && out && onBar.join() === out.join() && box.querySelector('.pl, .sl');
  if (!same) box.innerHTML = html;
  onBar = out;
  box.classList.toggle('empty', empty);
  const id = moveOf(e), move = id && (!isBarbell(e) || asMove);
  box.hidden = !isBarbell(e) || !!move;
  $('#movebox').hidden = !move;
  if (move) drawMove($('#movebox'), id, e.name, drawBar);
  $('#l-pic').hidden = !id || !isBarbell(e);
  $$('#l-pic button').forEach(b => b.setAttribute('aria-pressed', (b.dataset.pic === 'move') === asMove));
  $('#barcap').textContent = cap;
}
function renderRack() {
  const e = L.ex, st = STEP[e?.equipment] || 2.5;
  $('#l-rack').innerHTML = `<button class="st" data-step="${-st}" aria-label="${st} kg less">−${st}</button>` +
    (isBarbell(e) ? RACK.map(p => `<button class="pt ${pcls(p)}" data-add="${p}" aria-label="Add a pair of ${p} kg plates"><span>${p}</span></button>`).join('') : '') +
    `<button class="st" data-step="${st}" aria-label="${st} kg more">+${st}</button>`;
  $('#l-bar-l').hidden = !isBarbell(e);
}
/** Change the weight of the set in hand. Suggested sets after it that had the same weight follow. */
function setWeight(v) {
  const s = L.sets[act], old = s.w, min = isBarbell(L.ex) ? +S.set.bar : 0;
  s.w = kg(Math.max(min, v)); if (!isBarbell(L.ex) && !num(s.w)) s.w = '';
  L.sets.forEach((x, i) => { if (i > act && x.pre && !x.done && x.w === old && x.wu === s.wu) x.w = s.w; });
  $$('#l-sets [data-k=w]').forEach((el, i) => { el.value = L.sets[i].w; });  // in place: keeps the keyboard open
  drawBar(); saveDraft();
}
const nudge = kgs => { const w = num(L.sets[act].w); setWeight(w == null ? (isBarbell(L.ex) ? +S.set.bar : 0) + Math.max(0, kgs) : w + kgs); };

// ---------- summaries & list items ------------------------------------------------
// "8 reps", or "45 s" for an exercise that is counted in seconds (ADR 0052). The number is in `reps` either way
const cnt = (n, ex) => `${n} ${ex?.timed ? 's' : 'reps'}`, sec = ex => (ex?.timed ? ' s' : '');
const setTxt = (s, ex) => (s.weight_kg > 0 ? `${kg(s.weight_kg)}×${s.reps}${sec(ex)}` : cnt(s.reps, ex)) + (s.side ? ` ${s.side}` : '') + (s.rpe != null ? ` @${s.rpe}` : '');
function summ(sets, ex) {
  const work = sets.filter(s => !s.is_warmup), wu = sets.length - work.length, use = work.length ? work : sets;
  const parts = [];
  for (const s of use) {
    const t = setTxt(s, ex), last = parts[parts.length - 1];
    if (last && last.t === t) last.n++; else parts.push({ t, n: 1 });
  }
  return parts.map(p => p.n > 1 ? `${p.t} ×${p.n}` : p.t).join(', ') + (wu && work.length ? ` · +${wu} warm-up` : '');
}
const topW = e => Math.max(0, ...e.sets.filter(s => !s.is_warmup).map(s => s.weight_kg));
const wTxt = (ex, w) => (w > 0 ? stk(ex, w) + kg(w) + ' kg' : '');
const entryItem = e => `<button class="entry" data-det="${esc(e.id)}" aria-expanded="false"><b>${esc(e.exercise.name)}</b><span class="r">${wTxt(e.exercise, topW(e))}</span><span class="s">${esc(summ(e.sets, e.exercise))}${e.notes ? ' · ' + esc(e.notes) : ''}</span></button>`;
const resultItem = r => `<button class="entry" data-result="${esc(r.id)}"><b>${esc(r.title)}<span class="tag">${SCALE[r.scale]}</span></b><span class="r">${esc(r.score)}</span><span class="s">${esc(short(r.description))}${r.notes ? ' · ' + esc(r.notes) : ''}</span></button>`;

// WOD ranking (mirror of app/scoring.py): smaller key = better
const rank = r => {
  switch (r.score_type) {
    case 'time': return r.capped ? [1, -(r.reps || 0)] : [0, r.time_s];
    case 'rounds_reps': return [-(r.rounds || 0), -(r.reps || 0)];
    case 'reps': return [-(r.reps || 0)];
    case 'load': return [-(r.load_kg || 0)];
    default: return [-(r.amount || 0)];
  }
};
const better = (a, b) => { const x = rank(a), y = rank(b); for (let i = 0; i < x.length; i++) if (x[i] !== y[i]) return x[i] < y[i]; return false; };
function bests(wodId) {
  const rs = S.results.filter(r => r.wod_id === wodId), b = {};
  for (const r of rs) if (!b[r.scale] || better(r, b[r.scale])) b[r.scale] = r;
  return { b, n: rs.length };
}
const bestTxt = ({ b }) => ['rx_plus', 'rx', 'scaled'].filter(k => b[k]).map(k => `${SCALE[k]} ${b[k].score} (${fds(b[k].performed_on)})`).join(' · ');

// ---------- SESSION view (ADR 0016) --------------------------------------------------
const ses = id => S.sessions.find(s => s.id === id);
const curS = () => (S.cur ? ses(S.cur) : null);
const byCreated = (a, b) => a.created_at.localeCompare(b.created_at);
const sesOrder = (a, b) => b.performed_on.localeCompare(a.performed_on) || b.created_at.localeCompare(a.created_at);
const hm = t => new Date(t).toLocaleTimeString('en-GB', { hour: '2-digit', minute: '2-digit' });
const dur = ms => { const m = Math.max(0, Math.round(ms / 60000)); return m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60} min` : ''}`; };
const sesTitle = s => s?.title || 'Session';
const sesDur = s => !s?.started_at ? '' : s.ended_at ? dur(new Date(s.ended_at) - new Date(s.started_at))
  : s.performed_on === today() ? dur(Date.now() - new Date(s.started_at)) + ' so far' : 'not finished';
const sesItems = id => ({ es: S.entries.filter(e => e.session_id === id).sort(byCreated), rs: S.results.filter(r => r.session_id === id).sort(byCreated) });
const sesBody = (s, o = {}) => ({ performed_on: s.performed_on, title: s.title, notes: s.notes, started_at: s.started_at, ended_at: s.ended_at, ...o });
function sesWhen(s) {
  const t = s.started_at ? (s.ended_at ? `${hm(s.started_at)}–${hm(s.ended_at)}` : `Started ${hm(s.started_at)}`) : '';
  return [fd(s.performed_on), t, sesDur(s)].filter(Boolean).join(' · ');
}
function sesCard(s) {
  const { es, rs } = sesItems(s.id);
  const what = [es.length && plural(es.length, 'lift'), rs.length && plural(rs.length, 'WOD')].filter(Boolean).join(', ') || 'Nothing logged yet';
  return `<button class="entry" data-ses="${esc(s.id)}"><b>${esc(sesTitle(s))}</b><span class="s">${esc([fd(s.performed_on), what, sesDur(s)].filter(Boolean).join(' · '))}</span></button>`;
}
const liftRow = e => `<div class="sitem">${entryItem(e)}<div class="card det" hidden></div></div>`;
function renderSession() {
  const s = curS(), home = !s || current() === 'train';  // #train is the first screen, also while a session is open (ADR 0028)
  $('#s-start').hidden = !home; $('#s-open').hidden = home;
  if (home) { renderStart(); return; }
  $('#s-name').textContent = sesTitle(s);
  $('#s-when').textContent = sesWhen(s);
  $('#s-finish').hidden = !s.started_at || !!s.ended_at;
  $('#s-again').hidden = !s.ended_at || !S.entries.some(e => e.session_id === s.id);
  const { es, rs } = sesItems(s.id);
  $('#s-items').innerHTML = [...es.map(e => ({ t: e.created_at, h: liftRow(e) })), ...rs.map(r => ({ t: r.created_at, h: resultItem(r) }))]
    .sort((a, b) => a.t.localeCompare(b.t)).map(x => x.h).join('') || (planned().length ? '' : '<p class="mute">Nothing logged yet. Add your first lift.</p>');
  renderPlan(); $('#s-to-routine').hidden = !es.length && !rs.some(x => x.wod_id);
  $('#s-main').hidden = E.open; $('#l-editor').hidden = !E.open;
}

// ---- first screen: this week, start, repeat, latest record
const WD = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
function renderStart() {
  if (!$('#s-date').value) $('#s-date').value = today();
  const now = new Date(), mon = daysAgo((now.getDay() + 6) % 7);
  $('#s-day').textContent = now.toLocaleDateString('en-GB', { weekday: 'long', day: 'numeric', month: 'long' });
  const days = WD.map((n, i) => { const d = new Date(mon); d.setDate(d.getDate() + i); return { n, d: iso(d), dd: d.getDate() }; });
  const on = new Set(S.sessions.filter(x => x.performed_on >= days[0].d && x.performed_on <= days[6].d).map(x => x.performed_on));
  $('#s-week').innerHTML = `<div class="week" aria-hidden="true">${days.map(x => `<span class="${on.has(x.d) ? 'on' : ''}${x.d === today() ? ' now' : ''}">${x.n}<i>${x.dd}</i></span>`).join('')}</div>` +
    `<p class="mute wsum">${on.size ? `Trained ${plural(on.size, 'day')} this week` : 'No sessions this week yet'}</p>`;
  renderContinue(); renderRoutines();
  const again = repeatable();
  $('#s-repeat').innerHTML = again.map(x => `<div class="rep"><span><b>${esc(sesTitle(x))}</b><span class="mute">${esc(liftsOf(x.id).map(e => e.exercise.name).join(', '))}</span></span><button data-again="${esc(x.id)}" aria-label="Repeat ${esc(sesTitle(x))}">Repeat</button></div>`).join('');
  const rec = latestRecord();
  $('#s-rec').innerHTML = rec ? `<button class="best" data-lift="${rec.e.exercise.id}"><span class="mute">Latest record · ${esc(fd(rec.e.performed_on))}</span><span></span><b>${esc(rec.e.exercise.name)}</b><span class="r">${stk(rec.e.exercise, rec.set.weight_kg)}${kg(rec.set.weight_kg)} kg × ${rec.set.reps}${sec(rec.e.exercise)}</span></button>` : '';
  $('#s-recent').innerHTML = [...S.sessions].sort(sesOrder).slice(0, 6).map(sesCard).join('') || '<p class="mute">No sessions yet. Start your first one.</p>';
}
/** The session to go back to: the open one while it runs or has a lift open, else today's unfinished one. */
const unfinished = () => S.sessions.filter(s => s.performed_on === today() && s.started_at && !s.ended_at).sort(sesOrder)[0] || null;
const toContinue = () => { const s = curS(); return s && (E.open || (s.started_at && !s.ended_at)) ? s : unfinished(); };
function renderContinue() {
  const s = toContinue(), go = $('#s-go'), box = $('#s-cont');
  box.hidden = !s; go.classList.toggle('go', !s); go.classList.toggle('xl', !s);
  go.textContent = s ? 'Start another session' : 'Start session';
  if (!s) return;
  const lift = E.open && s.id === S.cur && L.ex?.name;
  box.innerHTML = `<button class="go xl" data-ses="${esc(s.id)}">Continue ${esc(s.title || 'session')}</button>` +
    `<p class="mute">${esc([s.performed_on !== today() && fd(s.performed_on), s.started_at && `Started ${hm(s.started_at)}`, lift && `${lift} is open`].filter(Boolean).join(' · '))}</p>`;
}
const liftsOf = id => { const seen = new Set(); return S.entries.filter(e => e.session_id === id).sort(byCreated).filter(e => !seen.has(e.exercise.id) && seen.add(e.exercise.id)); };
/** Titled sessions of the last six weeks, the one you did longest ago first: the likely next one. */
function repeatable() {
  const from = iso(daysAgo(42)), seen = new Set(S.routines.map(r => norm(r.name))), out = [];  // a routine has its own Start
  for (const s of [...S.sessions].sort(sesOrder)) {
    const k = norm(s.title);
    if (s.performed_on < from || !k || seen.has(k) || !liftsOf(s.id).length) continue;
    seen.add(k); out.push(s);
  }
  return out.reverse().slice(0, 2);
}
/** The newest lift that was a record when it was logged, and still is. */
function latestRecord() {
  const by = {}; let last = null;
  for (const e of [...S.entries].sort((a, b) => a.performed_on.localeCompare(b.performed_on) || byCreated(a, b))) {
    const r = newRecord(e.sets, by[e.exercise.id]);
    if (r?.set && rmBest(S.bests[e.exercise.id]?.rep_maxes || [], r.set.reps)?.weight_kg === r.set.weight_kg) last = { e, set: r.set };
    by[e.exercise.id] = addToBests(by[e.exercise.id], e.sets, e.performed_on);
  }
  return last;
}
// ---- the plan of a session started from a routine or by Repeat: a list on this device, never saved as
// training (ADR 0021). Items: { ex, lines? } or { wod }.
const plan = () => { const p = LS.get('klift.plan', null); return p && p.sid === S.cur && p.items ? p : null; };
/** What is still to do. An item is done when the session has its lift or WOD; twice in the plan needs it twice. */
function planned() {
  const p = plan(); if (!p) return [];
  const { es, rs } = sesItems(p.sid), done = {}, key = x => (x.wod ? 'w' + x.wod : 'e' + x.ex);
  for (const k of [...es.map(e => 'e' + e.exercise.id), ...rs.map(x => 'w' + x.wod_id)]) done[k] = (done[k] || 0) + 1;
  return p.items.map((x, i) => ({ ...x, i })).filter(x => {
    if (done[key(x)]) { done[key(x)]--; return false; }
    return x.wod ? S.wods.some(w => w.id === x.wod) : S.exId.has(x.ex);
  });
}
function renderPlan() {
  $('#s-plan').innerHTML = planned().map(x => {
    const last = x.ex && lastBefore(x.ex, curS()), name = x.wod ? S.wods.find(w => w.id === x.wod).name : S.exId.get(x.ex).name;
    const sub = x.wod ? 'WOD' : x.lines?.length ? x.lines.map(l => lineTxt(l, S.exId.get(x.ex))).join(', ') : last ? 'Last time: ' + summ(last.sets, last.exercise) : 'Planned';
    return `<div class="rep"><span><b>${esc(name)}</b><span class="mute">${esc(sub)}</span></span><span class="btns"><button data-plan="${x.i}" aria-label="Log ${esc(name)}">Log</button><button class="ghost" data-skip="${x.i}" aria-label="Skip ${esc(name)}">Skip</button></span></div>`;
  }).join('');
}
/** From the first screen, the session you are in opens as you left it, with the lift you were typing. */
function resume(id) { if (id === S.cur && current() === 'train') location.hash = 'session'; else openSession(id); }
async function openSession(id) {
  if (!(await settleLift())) return false;
  S.cur = id; LS.set('klift.cur', id); E.open = false; $('#s-edit').hidden = true; $('#s-edit-open').setAttribute('aria-expanded', 'false');
  saveDraft(); renderSession();
  if (location.hash !== '#session') location.hash = 'session'; else scrollTo(0, 0);
  return true;
}
function closeSession() { S.cur = null; LS.set('klift.cur', null); E.open = false; saveDraft(); renderSession(); scrollTo(0, 0); }
async function startSession({ d = today(), title = '', items = null } = {}) {
  const btns = ['#s-go', '#s-go-past', '#s-again']; btns.forEach(b => busy(b, true));
  try {
    if (!(await settleLift())) return;  // before the new session exists
    // times come from this device's clock, so start and finish are always in order
    const s = await api('/sessions', { method: 'POST', body: { performed_on: d, title, started_at: d === today() ? new Date().toISOString() : null } });
    S.sessions.push(s); $('#s-title').value = ''; $('#s-date').value = today(); $('#s-form').hidden = true;
    LS.set('klift.plan', items ? { sid: s.id, items } : null);
    openSession(s.id);
  } catch (e) { toast(e.message); } finally { btns.forEach(b => busy(b, false)); }
}
async function repeatSession(id) {
  const from = ses(id); if (!from || !(await settleLift())) return;
  await startPlan(from.title, liftsOf(id).map(e => ({ ex: e.exercise.id })), id);
}
/** Start a session with a plan. One already started today with this name and nothing in it is used again. */
async function startPlan(title, items, notId) {
  if (!(await settleLift())) return;  // before its plan is replaced
  const open = S.sessions.find(x => x.id !== notId && x.performed_on === today() && x.started_at && !x.ended_at && x.title === title &&
    ![...S.entries, ...S.results].some(e => e.session_id === x.id));
  if (open) { LS.set('klift.plan', { sid: open.id, items }); openSession(open.id); return; }
  await startSession({ title, items });
}
async function finishSession() {
  const s = curS(); if (!s) return;
  busy('#s-finish', true);
  try {
    if (!(await settleLift())) return;
    const saved = await api('/sessions/' + s.id, { method: 'PUT', body: sesBody(s, { ended_at: new Date().toISOString() }) });
    upsert(S.sessions, saved); closeSession(); refresh();
    toast(`${sesTitle(saved)} finished · ${sesDur(saved)}`);
  } catch (e) { toast(e.message); } finally { busy('#s-finish', false); }
}
function openSesEdit(on) {
  const s = curS(); $('#s-edit').hidden = !on; $('#s-edit-open').setAttribute('aria-expanded', String(on)); disarm('#se-del');
  if (!on || !s) return;
  $('#se-date').value = s.performed_on; $('#se-title').value = s.title; $('#se-notes').value = s.notes;
  $('#se-start').value = s.started_at ? hm(s.started_at) : ''; $('#se-end').value = s.ended_at ? hm(s.ended_at) : '';
}
async function saveSesEdit() {
  const s = curS(), d = $('#se-date').value || s.performed_on;
  const at = t => (t ? new Date(`${d}T${t}`).toISOString() : null);
  let st = at($('#se-start').value), en = at($('#se-end').value);
  if (st && en && en < st) en = new Date(new Date(en).getTime() + 864e5).toISOString();  // finished after midnight
  busy('#se-save', true);
  try {
    const saved = await api('/sessions/' + s.id, { method: 'PUT', body: { performed_on: d, title: $('#se-title').value.trim(),
      notes: $('#se-notes').value.trim(), started_at: st, ended_at: en } });
    upsert(S.sessions, saved);
    for (const x of [...S.entries, ...S.results]) if (x.session_id === s.id) x.performed_on = saved.performed_on;  // the server moved them too
    openSesEdit(false); refresh(); toast('Session saved');
  } catch (e) { toast(e.message); } finally { busy('#se-save', false); }
}
// Deleting takes everything in the session with it and can't be undone: first tap asks, second does it.
const armed = new Map();
function disarm(sel) { clearTimeout(armed.get(sel)); armed.delete(sel); const b = $(sel); if (b) { b.textContent = b.dataset.label || b.textContent; b.classList.remove('armed'); } }
function twoTap(sel, ask) {
  const b = $(sel); if (armed.has(sel)) { disarm(sel); return true; }
  b.dataset.label = b.dataset.label || b.textContent; b.textContent = ask; b.classList.add('armed');
  armed.set(sel, setTimeout(() => disarm(sel), 5000)); return false;
}
async function deleteSession() {
  const s = curS(); if (!s) return;
  const { es, rs } = sesItems(s.id), n = es.length + rs.length;
  if (!twoTap('#se-del', n ? `Tap again to delete it and ${plural(n, 'item')}` : 'Tap again to delete')) return;
  busy('#se-del', true);
  try {
    await api('/sessions/' + s.id, { method: 'DELETE' });
    S.sessions = S.sessions.filter(x => x.id !== s.id);
    S.entries = S.entries.filter(x => x.session_id !== s.id); S.results = S.results.filter(x => x.session_id !== s.id);
    closeSession(); refresh(); toast('Session deleted');
    for (const id of new Set(es.map(e => e.exercise.id))) refreshBests(id);
  } catch (e) { toast(e.message); } finally { busy('#se-del', false); }
}

// ---------- Details: last sets, real 1RM and 3RM (ADR 0016: heaviest working set with N or more reps) ----------
const recCache = new Map();
function recordsOf(exId) {
  if (!recCache.has(exId)) recCache.set(exId, api(`/exercises/${exId}/records`).catch(e => { recCache.delete(exId); throw e; }));
  return recCache.get(exId);
}
const lastBefore = (exId, s, notId) => S.entries
  .filter(e => e.exercise.id === exId && e.id !== notId && e.session_id !== s?.id && (!s || e.performed_on <= s.performed_on))
  .sort((a, b) => b.performed_on.localeCompare(a.performed_on) || b.created_at.localeCompare(a.created_at))[0];
const setLine = (x, ex) => `<li>${x.weight_kg > 0 ? `${kg(x.weight_kg)} kg × ${x.reps}${sec(ex)}` : cnt(x.reps, ex)}${x.side ? ` ${x.side}` : ''}${x.rpe != null ? ` @${x.rpe}` : ''}${x.is_warmup ? ' <span class="tag w">Warm-up</span>' : ''}</li>`;
async function showDetails(box, exId, s, notId, editable) {
  const last = lastBefore(exId, s, notId), ls = last && ses(last.session_id);
  box.innerHTML = '<h4>Last time</h4>' + (last
    ? `<p class="mute">${esc(fd(last.performed_on))}${ls?.title ? ' · ' + esc(ls.title) : ''}</p><ol class="lsets">${last.sets.map(x => setLine(x, last.exercise)).join('')}</ol>${last.notes ? `<p class="mute">${esc(last.notes)}</p>` : ''}`
    : '<p class="mute">Nothing logged before this</p>') +
    '<div class="kpis rm"><div><span class="mute">1RM</span><b>…</b></div><div><span class="mute">3RM</span><b>…</b></div></div>';
  if (editable) box.insertAdjacentHTML('afterbegin', `<div class="btns"><button data-entry="${esc(notId)}">Edit lift</button><a class="btn" href="#records/${exId}">Records</a></div>`);
  box.hidden = false;
  const rm = box.querySelector('.rm');  // this lift's own: the box may show another one when the answer comes
  try {
    const rec = await recordsOf(exId);
    const cell = n => {
      const m = rmBest(rec.rep_maxes, n);
      return `<div><span class="mute">${n}RM</span>` + (m ? `<b>${kg(m.weight_kg)} kg</b><span class="mute">${m.reps > n ? `${m.reps} reps · ` : ''}${esc(fd(m.performed_on))}</span>`
        : `<b>—</b><span class="mute">${rec.best_reps_bodyweight ? `Bodyweight: best ${rec.best_reps_bodyweight} reps` : 'No working set yet'}</span>`) + '</div>';
    };
    if (exOf(exId)?.timed) {  // no 1RM in seconds: the longest hold, and the heaviest one
      const long = Math.max(rec.best_reps_bodyweight || 0, ...rec.rep_maxes.map(m => m.reps)), top = heaviest(rec.rep_maxes);
      rm.innerHTML = `<div><span class="mute">Longest</span><b>${long ? `${long} s` : '—'}</b></div>` + (top ? `<div><span class="mute">Heaviest</span><b>${kg(top.weight_kg)} kg</b><span class="mute">${top.reps} s</span></div>` : '');
    } else rm.innerHTML = cell(1) + cell(3);
  } catch (e) { rm.innerHTML = `<p class="err">${esc(e.message)}</p>`; }
}
function toggleDetails(btn, box, exId, s, notId) {
  const on = box.hidden;
  btn.setAttribute('aria-expanded', String(on));
  if (on) showDetails(box, exId, s, notId, true); else box.hidden = true;
}

// ---------- lift editor (inside a session) ------------------------------------------
let E = { open: false, pick: false };
function saveDraft() {
  LS.set('klift.draft', { id: L.id, sid: L.sid, exId: L.ex?.id ?? null, sets: L.sets, notes: L.notes, open: E.open, src: L.src });
}
function restoreDraft() {
  const d = LS.get('klift.draft', null);
  if (!d || !d.open || !d.sid || d.sid !== S.cur || (d.id && !S.entries.some(e => e.id === d.id))) return;
  L = { id: d.id || null, sid: d.sid, ex: S.exId.get(d.exId) || null, sets: d.sets?.length ? d.sets : [blankSet()], notes: d.notes || '', src: d.src };
  E.open = true; E.pick = !L.ex;
}
/** Will this set be saved? Suggestions count only when they are ticked. */
const counts = s => int(s.r) > 0 && (!s.pre || s.done);
function renderSaveBtn() {
  const n = L.sets.filter(counts).length;
  $('#l-save').textContent = L.id ? 'Update lift' : n ? `Save ${plural(n, 'set')}` : 'Save lift';
}
/** The sets to fill in: what the plan says for this lift, else the last time. */
function suggest(ex, item) {
  const it = item || planned().find(x => x.ex === ex.id && x.lines?.length);
  L.src = it?.lines?.length ? 'plan' : null;
  if (L.src) return planSets(it.lines, ex, lastBefore(ex.id, curS())?.sets).map(s => ({ ...blankSet(), ...s, w: s.w ? kg(s.w) : '', r: String(s.r), pre: true }));
  const last = lastBefore(ex.id, curS(), L.id);
  return last ? setsIn(last.sets).map(s => ({ ...s, rpe: '', done: false, pre: true })) : [blankSet()];
}
/** Keep the set in hand between the pinned bar and the keyboard (or the tabs). */
function showRow() {
  const row = $('#l-sets .act'); if (!row || $('#l-main').hidden) return;
  const vv = window.visualViewport, b = row.getBoundingClientRect(), top = $('#l-plat').getBoundingClientRect().bottom + 8;
  const end = Math.min(vv ? vv.offsetTop + vv.height : innerHeight, $('nav.tabs .wrap').getBoundingClientRect().top) - 8;
  if (b.top < top) scrollBy(0, b.top - top); else if (b.bottom > end) scrollBy(0, Math.min(b.bottom - end, b.top - top));
}
function renderSets() {
  const uni = !!L.ex?.unilateral, cls = 'set' + (uni ? ' uni' : '');
  $('#l-sets').innerHTML = `<div class="${cls} head"><span>Done</span><span>kg</span><span>${L.ex?.timed ? 'Sec' : 'Reps'}</span><span>RPE</span>${uni ? '<span>Side</span>' : ''}<span>Warm</span><span></span></div>` +
    L.sets.map((s, i) => `<div class="${cls}${s.pre && !s.done ? ' pre' : ''}${i === act ? ' act' : ''}" data-row="${i}"><button class="done" data-done="${i}" aria-pressed="${!!s.done}" aria-label="Set ${i + 1} done">${s.done ? CHECK : i + 1}</button>` +
      `<input data-i="${i}" data-k="w" inputmode="decimal" value="${esc(s.w)}" placeholder="kg" aria-label="Set ${i + 1} weight in kg">` +
      `<input data-i="${i}" data-k="r" inputmode="numeric" value="${esc(s.r)}" placeholder="${L.ex?.timed ? 'sec' : 'reps'}" aria-label="Set ${i + 1} ${L.ex?.timed ? 'seconds' : 'reps'}">` +
      `<input data-i="${i}" data-k="rpe" inputmode="decimal" value="${esc(s.rpe)}" placeholder="RPE" aria-label="Set ${i + 1} RPE">` +
      (uni ? `<button class="tog" data-side="${i}" aria-pressed="${!!s.side}" aria-label="Set ${i + 1} side">${s.side || '–'}</button>` : '') +
      `<button class="tog" data-wu="${i}" aria-pressed="${!!s.wu}" aria-label="Set ${i + 1} is a warm-up">W</button>` +
      `<button class="x" data-del="${i}" aria-label="Remove set ${i + 1}">×</button></div>`).join('');
  renderSaveBtn();
}
function setAct(i) {
  act = i; $$('#l-sets [data-row]').forEach(x => x.classList.toggle('act', +x.dataset.row === act)); drawBar();
}
function renderLast() {
  const e = L.ex && lastBefore(L.ex.id, curS(), L.id), sug = L.sets.some(s => s.pre && !s.done);
  $('#l-last').textContent = sug && L.src === 'plan' ? 'Faded sets are from your plan. Tick the ones you do.' : e ? (sug ? `Faded sets are from ${fd(e.performed_on)}. Tick the ones you do.` : `Last time (${fd(e.performed_on)}): ${summ(e.sets, e.exercise)}`)
    : L.ex ? `First time logging ${L.ex.name}` : '';
}
function renderMore(on) {
  $('#l-more').hidden = !on; $('#l-name').setAttribute('aria-expanded', String(on));
  if (on) showDetails($('#l-det'), L.ex.id, curS(), L.id);
}
function renderRecent() {
  const seen = new Set(), rows = [];
  for (const e of [...S.entries].sort((a, b) => b.performed_on.localeCompare(a.performed_on) || byCreated(b, a))) {
    if (!seen.has(e.exercise.id) && S.exId.has(e.exercise.id)) { seen.add(e.exercise.id); rows.push({ ex: S.exId.get(e.exercise.id), e }); }
    if (rows.length >= 12) break;
  }
  if (!rows.length) ['Snatch', 'Clean & jerk', 'Power clean', 'Front squat', 'Back squat'].forEach(n => { const ex = S.ex.find(x => x.name === n && !x.custom); if (ex) rows.push({ ex }); });
  $('#l-recent').innerHTML = `<h3>${rows[0]?.e ? 'Recent lifts' : 'Common lifts'}</h3>` + rows.map(({ ex, e }) => `<button class="entry" data-pick="${ex.id}"><b>${esc(ex.name)}</b><span class="r">${e ? wTxt(ex, topW(e)) : ''}</span>${e ? `<span class="s">${esc(fd(e.performed_on))}</span>` : ''}</button>`).join('');
}
function renderLiftForm() {
  $('#l-pickbox').hidden = !E.pick; $('#l-main').hidden = E.pick || !L.ex;
  $('#l-edh').textContent = L.ex ? 'Change exercise' : 'Add lift';
  $('#l-q').value = $('#l-qm').value = ''; $('#l-new').hidden = true; hideList();
  if (!L.ex) return;
  $('#l-ex').textContent = L.ex.name;
  $('#l-notes').value = L.notes;
  $('#l-del').hidden = !L.id;
  renderMore(false); renderMusLine(); renderRest(); renderRack();
  act = Math.min(act, L.sets.length - 1);
  renderSets(); renderLast(); drawBar();
}
function openEditor(entry, ex, item) {
  const s = curS(); if (!s) return;
  L = entry
    ? { id: entry.id, sid: s.id, ex: S.exId.get(entry.exercise.id) || entry.exercise, notes: entry.notes || '',
      sets: setsIn(entry.sets) }
    : { id: null, sid: s.id, ex: null, sets: [blankSet()], notes: '' };
  E.open = true; E.pick = !L.ex; act = 0; onBar = null; asMove = false; saveDraft(); renderLiftForm(); renderSession(); scrollTo(0, 0);
  if (ex) selectEx(ex, item);
}
function closeEditor() {
  E.open = E.pick = false; L = { id: null, sid: S.cur, ex: null, sets: [blankSet()], notes: '' }; act = 0;
  saveDraft(); renderSession(); scrollTo(0, 0);
}
function selectEx(e, item) {
  // the planned sets, or those of the last time, come along unless something was already typed for this lift
  const fresh = !L.id && !L.sets.some(s => (s.pre ? s.done : s.w || s.r || s.rpe));
  L.ex = e; E.pick = false; onBar = null; asMove = false;
  recordsOf(e.id).catch(() => {});  // ready for Details
  if (fresh) { L.sets = suggest(e, item); act = 0; }
  renderLiftForm(); saveDraft(); scrollTo(0, 0);
}
function search(q, max = 12) {
  const n = norm(q); if (!n) return [];
  const words = n.split(' '), out = [];
  for (const e of S.ex) {
    let score = null;
    for (const h of [e.name, ...(e.aliases || [])].map(norm)) {
      const s = h === n ? 0 : h.startsWith(n) ? 1 : words.every(w => h.includes(w)) ? 2 : null;
      if (s != null && (score == null || s < score)) score = s;
    }
    if (score != null) out.push([score, e]);
  }
  return out.sort((a, b) => a[0] - b[0] || (S.use.get(b[1].id) || 0) - (S.use.get(a[1].id) || 0) || a[1].name.length - b[1].name.length)
    .slice(0, max).map(x => x[1]);
}
const choice = sel => CHOICES[$(sel).value] || null;  // the muscle chosen in a select; none for "Any muscle"
/** Exercises by name, then by the muscle in the text (#123). With a chosen muscle: only its exercises. */
function exOptions(q, chosen = null) {
  const m = chosen && !q ? [] : search(q, chosen ? Infinity : 12), c = chosen || muscleIn(q);
  const opt = e => `<button role="option" data-ex="${e.id}">${esc(e.name)}<span>${esc(e.category)}</span></button>`;
  const by = c && byMuscle(chosen && q ? m : S.ex, c, S.use, new Set(chosen ? [] : m.map(e => e.id)));
  const part = (t, l) => (l.length ? `<div role="group" aria-label="${esc(t)}"><p class="lh" aria-hidden="true">${esc(t)}</p>${l.map(opt).join('')}</div>` : '');
  return (chosen ? '' : m.map(opt).join('')) + (by ? part(`Mainly ${c.name.toLowerCase()}`, by.main) + part(`Also works ${c.name.toLowerCase()}`, by.also) : '') +
    (q && !m.some(e => norm(e.name) === norm(q)) ? `<button class="new" data-new="1">+ Create “${esc(q)}”</button>` : '');
}
let newEx = { name: '', then: null };
function askNewEx(name, box, then) {
  newEx = { name, then }; newMus = { p: [], s: [] };
  box.append($('#l-new')); musPicker($('#l-new-mus'), newMus); $('#l-new-timed').checked = false; $('#l-new').hidden = false;
}
function showList() {
  const h = exOptions($('#l-q').value.trim(), choice('#l-qm')), list = $('#l-list'); list.innerHTML = h; list.hidden = !h;
  $('#l-q').setAttribute('aria-expanded', String(!!h));
}
function hideList() { $('#l-list').hidden = true; $('#l-q').setAttribute('aria-expanded', 'false'); }

const setsOut = sets => sets.map(s => ({ weight_kg: num(s.w) ?? 0, reps: int(s.r) ?? 0, rpe: num(s.rpe), side: s.side || null, is_warmup: !!s.wu }));
const setsIn = sets => sets.map(x => ({ w: x.weight_kg ? String(x.weight_kg) : '', r: String(x.reps), rpe: x.rpe != null ? String(x.rpe) : '', side: x.side, wu: x.is_warmup }));
/** Is there anything in the open editor that would be lost by leaving it? */
function liftDirty() {
  if (!E.open) return false;
  const was = L.id && S.entries.find(e => e.id === L.id);
  if (!was) return !!L.notes.trim() || L.sets.some(s => (s.pre ? s.done : s.w || s.r || s.rpe));
  const key = (ex, notes, sets) => JSON.stringify([ex, notes.trim(), setsOut(sets)]);
  return key(L.ex?.id, L.notes, L.sets) !== key(was.exercise.id, was.notes || '', setsIn(was.sets));
}
/** Leaving the editor (Finish, Close, opening something else) saves the open lift first: only Cancel
 *  throws it away. False when it can't be saved: the caller stops and the editor stays on screen. */
async function settleLift() {
  if (!liftDirty() || await saveLift()) return true;
  if (location.hash !== '#session') location.hash = 'session';
  return false;
}
async function saveLift() {
  if (!L.ex) { toast('Pick an exercise from the list'); $('#l-q').focus(); return false; }
  // a planned set of a lift never logged before has no weight yet: 0 kg would be wrong in the log
  const bare = L.sets.findIndex(s => counts(s) && s.pre && s.w === '');
  if (bare >= 0 && STEP[L.ex.equipment]) { toast(`Add the weight for set ${bare + 1}`); $(`#l-sets [data-i="${bare}"][data-k="w"]`)?.focus(); return false; }
  const sets = setsOut(L.sets.filter(counts));
  if (!sets.length) { toast(L.sets.some(s => !s.pre && s.w) || !L.sets.some(s => s.pre) ? `Add ${L.ex.timed ? 'the seconds' : 'reps'} to at least one set` : 'Tick the sets you did first'); return false; }
  if (sets.some(s => s.rpe != null && (s.rpe < 1 || s.rpe > 10))) { toast('RPE runs from 1 to 10'); return false; }
  const body = { session_id: L.sid, exercise_id: L.ex.id, notes: L.notes.trim(), sets };
  busy('#l-save', true);
  try {
    const was = !!L.id;
    const saved = was ? await api('/entries/' + L.id, { method: 'PUT', body }) : await api('/entries', { method: 'POST', body });
    const ex = saved.exercise, rec = newRecord(saved.sets, S.bests[ex.id]);  // against everything logged before this save
    upsert(S.entries, saved);
    if (was) refreshBests(ex.id); else { recCache.delete(ex.id); S.bests[ex.id] = addToBests(S.bests[ex.id], saved.sets, saved.performed_on); }
    closeEditor(); refresh();
    if (rec) celebrateLift(ex, rec, saved.performed_on); else toast(was ? 'Lift updated' : `Saved ${ex.name}`);
    return true;
  } catch (e) { toast(e.message); return false; } finally { busy('#l-save', false); }
}
/** After an edit or a delete a best can go down, so ask the server. */
async function refreshBests(id) {
  recCache.delete(id);
  try {
    const { rep_maxes, best_reps_bodyweight } = await recordsOf(id);
    if (rep_maxes.length || best_reps_bodyweight) S.bests[id] = { rep_maxes, best_reps_bodyweight }; else delete S.bests[id];
    refresh(); keepCopy();
  } catch { /* the next start loads them again */ }
}
async function shareRecord(c) {
  busy('#rec-share', true);
  try {
    const f = new File([await recordImage(c)], `klift-${norm(c.title).replace(/ /g, '-')}.png`, { type: 'image/png' });
    if (navigator.canShare?.({ files: [f] })) await navigator.share({ files: [f] }); else saveFile(f, f.name);
  } catch (e) { if (e.name !== 'AbortError') toast(e.message); } finally { busy('#rec-share', false); }
}
function celebrateLift(ex, { set, old, reps, oldReps }, day) {
  $('#toast').hidden = true;
  showRecord(set
    ? { title: ex.name, day: fullDay(day), big: kg(set.weight_kg), unit: `kg × ${set.reps}${sec(ex)}`, gain: `+${kg(set.weight_kg - old.weight_kg)} kg`, when: fd(day),
      old: `Old best: ${kg(old.weight_kg)} kg × ${old.reps}${sec(ex)}, ${fd(old.performed_on)}`, plates: isBarbell(ex) ? plates(set.weight_kg, +S.set.bar)?.out ?? null : null }
    : { title: ex.name, day: fullDay(day), big: String(reps), unit: ex.timed ? 's' : 'reps', gain: `+${reps - oldReps}${sec(ex)}`, when: fd(day), old: `Old best: ${cnt(oldReps, ex)}`, plates: null }, { onShare: shareRecord });
}
const entryBody = e => ({ session_id: e.session_id, performed_on: e.performed_on, exercise_id: e.exercise.id, notes: e.notes,
  sets: e.sets.map(({ weight_kg, reps, rpe, side, is_warmup }) => ({ weight_kg, reps, rpe, side, is_warmup })) });
async function deleteLift() {
  const e = S.entries.find(x => x.id === L.id); if (!e) return;
  try {
    await api('/entries/' + e.id, { method: 'DELETE' });
    S.entries = S.entries.filter(x => x.id !== e.id);
    closeEditor(); refresh(); refreshBests(e.exercise.id);
    toast('Lift deleted', async () => { upsert(S.entries, await api('/entries', { method: 'POST', body: entryBody(e) })); refresh(); refreshBests(e.exercise.id); toast('Restored'); });
  } catch (err) { toast(err.message); }
}
async function editLift(e) {
  if (E.open && L.id === e.id) { location.hash = 'session'; return; }  // already open: keep what was typed
  if (!(await settleLift())) return;
  if (!ses(e.session_id)) {  // saved by the previous app version during a deploy: re-saving puts it in that day's session
    try {
      e = await api('/entries/' + e.id, { method: 'PUT', body: { ...entryBody(e), session_id: null } });
      upsert(S.entries, e);
      if (!ses(e.session_id)) S.sessions.push(await api('/sessions/' + e.session_id));
    } catch (err) { toast(err.message); return; }
  }
  if (S.cur !== e.session_id && !(await openSession(e.session_id))) return;
  if (location.hash !== '#session') location.hash = 'session';
  openEditor(e);
}

function initLift() {
  $('#barkg').value = S.set.bar;
  $('#barkg').onchange = e => { S.set.bar = e.target.value; LS.set('klift.settings', S.set); drawBar(); renderPct(); };
  $('#s-go').onclick = () => startSession();
  $('#s-past').onclick = () => { const on = $('#s-form').hidden; $('#s-form').hidden = !on; $('#s-past').setAttribute('aria-expanded', String(on)); };
  $('#s-go-past').onclick = () => startSession({ d: $('#s-date').value || today(), title: $('#s-title').value.trim() });
  $('#s-wod').onclick = () => startWodIn(null);
  $('#s-again').onclick = () => repeatSession(S.cur);
  $('#s-repeat').onclick = e => { const b = e.target.closest('[data-again]'); if (b) repeatSession(b.dataset.again); };
  $('#s-rec').onclick = e => { const b = e.target.closest('[data-lift]'); if (b) location.hash = 'records/' + b.dataset.lift; };
  $('#s-plan').onclick = e => {
    const a = e.target.closest('[data-plan]'), b = e.target.closest('[data-skip]');
    const p = plan(), x = a && p?.items[+a.dataset.plan];
    if (x) x.wod ? startWodIn(curS(), x.wod) : openEditor(null, S.exId.get(x.ex), x);
    if (b && p) { LS.set('klift.plan', { ...p, items: p.items.filter((_, i) => i !== +b.dataset.skip) }); renderSession(); }
  };
  $('#s-finish').onclick = finishSession;
  $('#s-close').onclick = async () => { if (await settleLift()) closeSession(); };
  $('#s-edit-open').onclick = () => openSesEdit($('#s-edit').hidden);
  $('#se-cancel').onclick = () => openSesEdit(false);
  $('#se-save').onclick = saveSesEdit;
  $('#se-del').onclick = deleteSession;
  $('#s-add-lift').onclick = () => openEditor(null);
  $('#s-add-wod').onclick = () => startWodIn(curS());
  $('#l-name').onclick = () => renderMore($('#l-more').hidden);
  $('#l-change').onclick = () => { E.pick = true; renderLiftForm(); scrollTo(0, 0); };
  $('#l-pick-x').onclick = () => { if (L.ex) { E.pick = false; renderLiftForm(); } else closeEditor(); };
  $('#l-rack').onclick = e => { const b = e.target.closest('button'); if (b) nudge(b.dataset.add ? +b.dataset.add * 2 : +b.dataset.step); };
  $('#l-pic').onclick = e => { const b = e.target.closest('button'); if (b) { asMove = b.dataset.pic === 'move'; drawBar(); } };
  $('#movebox').onclick = e => e.currentTarget.classList.toggle('still');
  $('#barbox').onclick = e => { const b = e.target.closest('[data-p]'); if (b) nudge(-2 * b.dataset.p); };  // take a pair off
  $('#l-notes').oninput = e => { L.notes = e.target.value; saveDraft(); };
  const q = $('#l-q');
  q.oninput = showList;
  q.onfocus = showList;
  q.onblur = () => setTimeout(() => { if (document.activeElement !== $('#l-qm')) hideList(); }, 150);
  $('#l-qm').onchange = showList;
  $('#l-qm').onblur = () => setTimeout(() => { if (document.activeElement !== q) hideList(); }, 150);
  q.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); $('#l-list [data-ex]')?.click(); } if (e.key === 'Escape') hideList(); };
  $('#l-list').addEventListener('mousedown', e => e.preventDefault());
  $('#l-list').onclick = e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.ex) selectEx(S.exId.get(+b.dataset.ex));
    else if (b.dataset.new) { hideList(); askNewEx(q.value.trim(), $('#l-new-at'), selectEx); }
  };
  $('#l-recent').onclick = e => { const b = e.target.closest('[data-pick]'); if (b) selectEx(S.exId.get(+b.dataset.pick)); };
  $('#l-new-go').onclick = async () => {
    const { name, then } = newEx; if (!name) return;
    busy('#l-new-go', true);
    try {
      const ex = await api('/exercises', { method: 'POST', body: { name, category: 'Custom', equipment: $('#l-new-eq').value, unilateral: $('#l-new-uni').checked, timed: $('#l-new-timed').checked,
        primary_muscles: newMus.p, secondary_muscles: newMus.s } });
      newMus = { p: [], s: [] };
      S.ex.push(ex); S.exId.set(ex.id, ex); $('#l-new').hidden = true; then(ex); toast(`Created ${ex.name}`);
    } catch (err) { toast(err.message); } finally { busy('#l-new-go', false); }
  };
  const sets = $('#l-sets');
  sets.addEventListener('input', e => {
    const t = e.target; if (!t.dataset.k) return;
    const s = L.sets[+t.dataset.i]; s[t.dataset.k] = t.value; act = +t.dataset.i;
    if (s.pre) { s.pre = false; t.closest('.set').classList.remove('pre'); }  // typed: yours now
    renderSaveBtn(); saveDraft();
    if (t.dataset.k === 'w') drawBar();
  });
  sets.addEventListener('focusin', e => { if (e.target.dataset.i) { setAct(+e.target.dataset.i); requestAnimationFrame(showRow); } });
  sets.addEventListener('click', e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.del) {
      const i = +b.dataset.del, was = L.sets, lift = L, draw = () => { act = Math.min(act, L.sets.length - 1); renderSets(); renderLast(); drawBar(); saveDraft(); };
      L.sets = was.filter((_, k) => k !== i); if (!L.sets.length) L.sets.push(blankSet());
      draw();
      const gone = was[i];
      if (gone.w || gone.r) toast(`Set ${i + 1} removed`, async () => { if (L !== lift || !E.open) return; L.sets.splice(Math.min(i, L.sets.length), 0, gone); L.sets = L.sets.filter(x => x === gone || x.w || x.r || x.rpe); draw(); });
    } else if (b.dataset.wu) {
      const s = L.sets[+b.dataset.wu]; s.wu = !s.wu; b.setAttribute('aria-pressed', String(s.wu)); setAct(+b.dataset.wu); saveDraft();
    } else if (b.dataset.done) {  // ADR 0019: marking a set done starts its rest
      const i = +b.dataset.done, s = L.sets[i]; s.done = !s.done;
      const next = L.sets.findIndex((x, k) => k > i && !x.done);
      act = s.done && next > 0 && int(s.r) ? next : i;  // the bar now shows what to load for the next set
      saveDraft(); renderSets(); renderLast(); drawBar();
      const r = s.done ? restFor(L.ex, s.wu) : 0;
      if (r) startTimer(r, `${s.wu ? 'Warm-up' : 'Set ' + (i + 1)} · ${L.ex?.name || 'Rest'}`);
      if (s.done && !int(s.r)) { $(`#l-sets [data-i="${i}"][data-k="r"]`)?.focus(); toast(`Add the ${L.ex?.timed ? 'seconds' : 'reps'} for this set`); }
      else $(`#l-sets [data-done="${i}"]`)?.focus();
    } else if (b.dataset.side) {
      const s = L.sets[+b.dataset.side]; s.side = s.side === null ? 'L' : s.side === 'L' ? 'R' : null;
      b.textContent = s.side || '–'; b.setAttribute('aria-pressed', String(!!s.side)); saveDraft();
    }
  });
  $('#l-add').onclick = () => {
    const l = L.sets[L.sets.length - 1] || blankSet();
    L.sets.push({ w: l.w, r: l.r, rpe: '', side: l.side === 'L' ? 'R' : l.side === 'R' ? 'L' : null, wu: false, done: false, pre: false });
    act = L.sets.length - 1; renderSets(); drawBar(); saveDraft();
    if (!int(l.r)) $(`#l-sets [data-i="${act}"][data-k="w"]`)?.focus();  // a copied set needs no keyboard
  };
  $('#l-save').onclick = saveLift;
  $('#l-mus-open').onclick = () => { MM.edit = { p: [...L.ex.primary_muscles], s: [...L.ex.secondary_muscles] }; musPicker($('#l-mus-pick'), MM.edit); $('#l-mus').hidden = false; $('#l-mus-open').hidden = true; };
  $('#l-mus-close').onclick = () => { $('#l-mus').hidden = true; renderMusLine(); };
  $('#l-mus-save').onclick = async () => {
    busy('#l-mus-save', true);
    try {
      const ex = await api(`/exercises/${L.ex.id}/muscles`, { method: 'PUT', body: { primary_muscles: MM.edit.p, secondary_muscles: MM.edit.s } });
      upsert(S.ex, ex); S.exId.set(ex.id, ex); L.ex = ex; $('#l-mus').hidden = true; renderMusLine(); toast('Muscles saved');
    } catch (err) { toast(err.message); } finally { busy('#l-mus-save', false); }
  };
  $('#l-rest').onchange = saveExRest;
  $('#l-cancel').onclick = closeEditor;
  $('#l-del').onclick = deleteLift;
  // the elapsed time of an open session ticks while you look at it
  setInterval(() => { const s = curS(); if (s && s.started_at && !s.ended_at && current() === 'session') $('#s-when').textContent = sesWhen(s); }, 30000);
}

// ---------- REST TIMER (ADR 0019) -------------------------------------------------------
const WARMUP_REST_S = 60;  // fixed rest after a warm-up set
const REST_STEPS = [30, 45, 60, 75, 90, 120, 150, 180, 210, 240, 300, 360, 480, 600, 900];
const CHECK = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 12.5l4.5 4.5L19 7.5"/></svg>';
const defRest = () => S.settings.rest_s ?? 120;
const exRest = ex => (ex ? S.settings.exercise_rest?.[ex.id] ?? null : null);
const restFor = (ex, wu) => (wu ? WARMUP_REST_S : exRest(ex) ?? defRest());
const restTxt = s => (s ? fmt(s) : 'off');
function restOptions(sel, value, withDefault) {
  const steps = [...new Set([...REST_STEPS, ...(value > 0 ? [value] : [])])].sort((a, b) => a - b);
  sel.innerHTML = (withDefault ? `<option value="">Default (${restTxt(defRest())})</option>` : '') +
    '<option value="0">Off</option>' + steps.map(s => `<option value="${s}">${fmt(s)}</option>`).join('');
  sel.value = value == null ? '' : String(value);
}
function renderRest() {
  const e = L.ex;
  if (e) restOptions($('#l-rest'), exRest(e), true);
}
async function saveExRest(ev) {
  const e = L.ex; if (!e) return;
  const v = ev.target.value === '' ? null : +ev.target.value;
  try {
    await api(`/exercises/${e.id}/rest`, { method: 'PUT', body: { rest_s: v } });
    const m = { ...(S.settings.exercise_rest || {}) };
    if (v == null) delete m[e.id]; else m[e.id] = v;
    S.settings.exercise_rest = m;
    toast(v == null ? `${e.name} uses the default rest (${restTxt(defRest())})` : v ? `Rest for ${e.name}: ${fmt(v)}` : `No rest timer for ${e.name}`);
  } catch (err) { toast(err.message); renderRest(); }
}
function openTimer(on) {
  $('#t-panel').hidden = !on; $('#t-open').setAttribute('aria-expanded', String(on));
  if (on) restOptions($('#t-rest'), defRest(), false);
}
function initRest() {
  initTimer({ bar: $('#t-bar'), time: $('#t-time'), label: $('#t-lbl'), fill: $('#t-fill'),
    minus: $('#t-minus'), plus: $('#t-plus'), pause: $('#t-pause'), skip: $('#t-skip') },
  { onEnd: st => toast(st.doneTxt || 'Rest over') });
  $('#t-open').hidden = false;
  $('#t-open').onclick = () => openTimer($('#t-panel').hidden);
  $('#t-close').onclick = () => openTimer(false);
  const go = s => { startTimer(s, 'Timer', "Time's up"); openTimer(false); };
  $('#t-pre').onclick = e => { const b = e.target.closest('[data-s]'); if (b) go(+b.dataset.s); };
  $('#t-go').onclick = () => {
    const s = (int($('#t-min').value) || 0) * 60 + (int($('#t-sec').value) || 0);
    if (s < 1 || s > 5999) { toast('Enter a time from 0:01 to 99:59'); return; }
    go(s);
  };
  $('#t-rest').onchange = async e => {
    const v = +e.target.value;
    try {
      S.settings = await api('/settings', { method: 'PUT', body: { rest_s: v } });
      toast(v ? `Default rest: ${fmt(v)}` : 'No rest timer unless an exercise has its own');
      renderRest();
    } catch (err) { toast(err.message); openTimer(true); }
  };
  addEventListener('keydown', e => { if (e.key === 'Escape' && !$('#t-panel').hidden) { openTimer(false); $('#t-open').focus(); } });
}

// ---------- ROUTINES (ADR 0024) -----------------------------------------------------------
const routineItems = r => r.items.map(i => (i.wod_id ? { wod: i.wod_id } : { ex: i.exercise_id, lines: i.sets }));
const itemName = x => (x.wod ? S.wods.find(w => w.id === x.wod)?.name : S.exId.get(x.ex)?.name) || 'Unknown';
const byName = (a, b) => a.name.localeCompare(b.name, 'en', { numeric: true });
function renderRoutines() {
  const d = drafts(), made = Object.values(d).filter(x => x.key.startsWith('from-'));
  const last = r => S.sessions.filter(x => norm(x.title) === norm(r.name)).sort(sesOrder)[0];
  $('#s-routines').innerHTML = '<h3>Routines</h3>' + ([...S.routines].sort(byName).map(r => {
    const l = last(r);
    return `<div class="rep"><a href="#routine/${esc(r.id)}" aria-label="Edit ${esc(r.name)}"><b>${esc(r.name)}</b><span class="mute">${esc(routineItems(r).map(itemName).join(', '))}${l ? ` · ${esc(fd(l.performed_on))}` : ''}${d[r.id] ? ' · unsaved changes' : ''}</span></a><button data-routine="${esc(r.id)}" aria-label="Start ${esc(r.name)}">Start</button></div>`;
  }).join('') || '<p class="mute">Plan a session now and start it at the gym</p>') +
    `<div class="btns"><a class="btn" href="#routine/new">${d.new ? 'Continue new routine' : '+ New routine'}</a>${made.map(x => `<a class="btn" href="#routine/${esc(x.key)}">Continue ${esc(x.name || 'routine')}</a>`).join('')}</div>`;
}
async function startRoutine(id) {
  const r = S.routines.find(x => x.id === id); if (r) await startPlan(r.name, routineItems(r));
}
// Drafts live in the browser until they are saved or cancelled, one per routine and for one user, so a reload loses nothing.
const drafts = () => { const d = LS.get('klift.routines', null); return d && d.user === uid ? d.all : {}; };
const lineIn = l => ({ n: String(l.sets), r: String(l.reps), w: l.weight_kg ? kg(l.weight_kg) : '', wu: !!l.is_warmup });
const rtBack = () => { location.hash = R.key.startsWith('from-') ? 'session' : 'train'; };  // to where it was opened from
let R = null;  // { key, id, name, items: [{ ex, lines } | { wod }] }
function keepDraft(on = true) {
  const d = drafts(); if (on) d[R.key] = R; else delete d[R.key];
  LS.set('klift.routines', { user: uid, all: d });
}
function openRoutine() {
  const key = location.hash.split('/')[1] || 'new', saved = S.routines.find(r => r.id === key);
  const draft = drafts()[key];
  if (!draft && !saved && key !== 'new') {
    if (stale) { R = null; $('#v-routine').hidden = true; return; }  // boot() opens it when the fresh log is in
    toast('That routine no longer exists'); location.hash = 'train'; return;
  }
  $('#v-routine').hidden = false;
  R = draft || { key, id: saved?.id || null, name: saved?.name || '', items: saved ? routineItems(saved).map(x => (x.wod ? x : { ex: x.ex, lines: x.lines.map(lineIn) })) : [] };
  $('#rt-h').textContent = R.id ? 'Edit routine' : 'New routine'; $('#rt-del').hidden = !R.id;
  $('#rt-name').value = R.name; $('#rt-q').value = $('#rt-qm').value = ''; $('#rt-list').hidden = true; $('#l-new').hidden = true;
  renderRtItems();
}
function renderRtItems() {
  const many = R.items.length > 1;
  $('#rt-items').innerHTML = R.items.map((x, i) => {
    const name = esc(itemName(x)), move = many ? `<button class="ghost" data-up="${i}" aria-label="Move ${name} up"${i ? '' : ' disabled'}>↑</button><button class="ghost" data-down="${i}" aria-label="Move ${name} down"${i < R.items.length - 1 ? '' : ' disabled'}>↓</button>` : '';
    const f = (k, j, l, ph, mode, lab) => `<input data-n="${i}" data-j="${j}" data-f="${k}" inputmode="${mode}" value="${esc(l[k])}" placeholder="${ph}" aria-label="${name}, line ${j + 1}, ${lab}">`;
    const lines = x.wod ? `<p class="mute">${esc(short(S.wods.find(w => w.id === x.wod)?.description))}</p>` :
      (x.lines.length ? `<div class="rset head"><span>Sets</span><span>${S.exId.get(x.ex)?.timed ? 'Sec' : 'Reps'}</span><span>kg</span><span>Warm</span><span></span></div>` : '<p class="mute">The sets from last time</p>') +
      x.lines.map((l, j) => `<div class="rset">${f('n', j, l, '3', 'numeric', 'sets')}${f('r', j, l, S.exId.get(x.ex)?.timed ? '30' : '5', 'numeric', S.exId.get(x.ex)?.timed ? 'seconds' : 'reps')}${f('w', j, l, 'last', 'decimal', 'weight in kg')}` +
        `<button class="tog" data-rwu="${i}.${j}" aria-pressed="${l.wu}" aria-label="${name}, line ${j + 1} is a warm-up">W</button><button class="x" data-rdel="${i}.${j}" aria-label="Remove line ${j + 1} of ${name}">×</button></div>`).join('') +
      `<div class="btns"><button data-more="${i}">+ Add sets</button></div>`;
    return `<div class="card ritem"><div class="rhead"><b>${name}${S.exId.get(x.ex)?.unilateral ? '<span class="tag">each side</span>' : ''}${x.wod ? '<span class="tag">WOD</span>' : ''}</b>${move}<button class="ghost" data-out="${i}" aria-label="Remove ${name}">×</button></div>${lines}</div>`;
  }).join('') || '<p class="mute">Add the lifts and WODs in the order you do them</p>';
}
function addToRoutine(x) {
  if (x.ex) { const last = lastBefore(x.ex); x.lines = last ? linesOf(last.sets).map(lineIn) : [{ n: '3', r: S.exId.get(x.ex)?.timed ? '30' : '5', w: '', wu: false }]; }
  R.items.push(x); keepDraft(); renderRtItems();
  $('#rt-q').value = $('#rt-qm').value = ''; $('#rt-list').hidden = true; $('#rt-q').setAttribute('aria-expanded', 'false');
}
function showRtList() {
  const q = $('#rt-q').value.trim(), n = norm(q), ws = n ? S.wods.filter(w => norm(w.name).includes(n)).slice(0, 4) : [];
  const chosen = choice('#rt-qm');
  const h = chosen ? [] : ws.map(w => `<button role="option" data-wodid="${w.id}">${esc(w.name)}<span>WOD</span></button>`), ex = exOptions(q, chosen);
  const list = $('#rt-list'); list.innerHTML = ws.some(w => norm(w.name).startsWith(n)) ? h.join('') + ex : ex + h.join('');
  list.hidden = !list.innerHTML; $('#rt-q').setAttribute('aria-expanded', String(!list.hidden));
}
/** The routine as the API wants it, or null after saying what is wrong. */
function routineBody() {
  const bad = (msg, sel) => { toast(msg); $(sel)?.focus(); return null; };
  if (!R.name.trim()) return bad('Give the routine a name', '#rt-name');
  if (!R.items.length) return bad('Add at least one lift or WOD', '#rt-q');
  const items = [];
  for (const [i, x] of R.items.entries()) {
    if (x.wod) { items.push({ wod_id: x.wod }); continue; }
    const sets = [];
    for (const [j, l] of x.lines.entries()) {
      const at = f => `#rt-items [data-n="${i}"][data-j="${j}"][data-f="${f}"]`, n = int(l.n), reps = int(l.r), w = num(l.w);
      if (!(n >= 1 && n <= 20)) return bad(`${itemName(x)}: sets run from 1 to 20`, at('n'));
      if (!(reps >= 1 && reps <= 1000)) return bad(`${itemName(x)}: add the ${S.exId.get(x.ex)?.timed ? 'seconds' : 'reps'}`, at('r'));
      if (l.w.trim() && (w == null || w < 0 || w > 1000)) return bad(`${itemName(x)}: check the weight`, at('w'));
      sets.push({ sets: n, reps, weight_kg: w || null, is_warmup: l.wu });
    }
    items.push({ exercise_id: x.ex, sets });
  }
  return { name: R.name.trim(), items };
}
async function saveRoutine() {
  const body = routineBody(); if (!body) return;
  busy('#rt-save', true);
  try {
    const saved = await api(R.id ? '/routines/' + R.id : '/routines', { method: R.id ? 'PUT' : 'POST', body });
    upsert(S.routines, saved); keepDraft(false); rtBack(); toast(`Saved ${saved.name}`);
  } catch (e) { toast(e.message); } finally { busy('#rt-save', false); }
}
async function deleteRoutine() {
  const r = S.routines.find(x => x.id === R.id); if (!r) return;
  busy('#rt-del', true);
  try {
    await api('/routines/' + r.id, { method: 'DELETE' });
    S.routines = S.routines.filter(x => x !== r); keepDraft(false); rtBack();
    toast('Routine deleted', async () => { upsert(S.routines, await api('/routines', { method: 'POST', body: { name: r.name, items: r.items } })); refresh(); toast('Restored'); });
  } catch (e) { toast(e.message); } finally { busy('#rt-del', false); }
}
/** A new routine from what was done in a session: its lifts and named WODs in order, weights left to follow. */
function sessionToRoutine() {
  const s = curS(), { es, rs } = sesItems(s.id), key = 'from-' + s.id;
  if (drafts()[key]) { location.hash = 'routine/' + key; return; }  // already started: keep what was typed
  const items = [...es.map(e => ({ t: e.created_at, x: { ex: e.exercise.id, lines: linesOf(e.sets).map(lineIn) } })), ...rs.filter(x => x.wod_id).map(x => ({ t: x.created_at, x: { wod: x.wod_id } }))]
    .sort((a, b) => a.t.localeCompare(b.t)).map(a => a.x);
  R = { key, id: null, name: s.title, items }; keepDraft(); location.hash = 'routine/' + key;
}
function initRoutines() {
  $('#s-routines').onclick = e => { const b = e.target.closest('[data-routine]'); if (b) { b.disabled = true; startRoutine(b.dataset.routine).finally(() => { b.disabled = false; }); } };
  $('#s-to-routine').onclick = sessionToRoutine;
  $('#rt-name').oninput = e => { R.name = e.target.value; keepDraft(); };
  const q = $('#rt-q'), list = $('#rt-list');
  q.oninput = q.onfocus = showRtList;
  const away = other => () => setTimeout(() => { if (document.activeElement !== other) { list.hidden = true; q.setAttribute('aria-expanded', 'false'); } }, 150);
  q.onblur = away($('#rt-qm')); $('#rt-qm').onblur = away(q); $('#rt-qm').onchange = showRtList;
  q.onkeydown = e => { if (e.key === 'Enter') { e.preventDefault(); list.querySelector('[data-ex],[data-wodid]')?.click(); } if (e.key === 'Escape') list.hidden = true; };
  list.addEventListener('mousedown', e => e.preventDefault());
  list.onclick = e => {
    const b = e.target.closest('button'); if (!b) return;
    if (b.dataset.ex) addToRoutine({ ex: +b.dataset.ex });
    else if (b.dataset.wodid) addToRoutine({ wod: +b.dataset.wodid });
    else if (b.dataset.new) { list.hidden = true; askNewEx(q.value.trim(), $('#rt-new'), ex => addToRoutine({ ex: ex.id })); }
  };
  const box = $('#rt-items');
  box.oninput = e => { const d = e.target.dataset; if (d.f) { R.items[+d.n].lines[+d.j][d.f] = e.target.value; keepDraft(); } };
  box.onclick = e => {
    const d = e.target.closest('button')?.dataset; if (!d) return;
    const swap = (a, b) => { [R.items[a], R.items[b]] = [R.items[b], R.items[a]]; };
    const gone = (what, arr, i) => { const [x] = arr.splice(i, 1), r = R; toast(`${what} removed`, async () => { if (R !== r) return; arr.splice(i, 0, x); keepDraft(); renderRtItems(); }); };
    const [i, j] = (d.rwu || d.rdel || '').split('.').map(Number);
    if (d.up) swap(+d.up, d.up - 1); else if (d.down) swap(+d.down, +d.down + 1);
    else if (d.out) gone(itemName(R.items[d.out]), R.items, +d.out);
    else if (d.rdel) gone('Line', R.items[i].lines, j);
    else if (d.rwu) R.items[i].lines[j].wu = !R.items[i].lines[j].wu;
    else if (d.more) { const ls = R.items[d.more].lines, l = ls[ls.length - 1]; ls.push(l ? { ...l, wu: false } : { n: '3', r: '5', w: '', wu: false }); }
    keepDraft(); renderRtItems();
  };
  $('#rt-save').onclick = saveRoutine; $('#rt-del').onclick = deleteRoutine;
  $('#rt-cancel').onclick = () => { keepDraft(false); rtBack(); };
}

// ---------- WOD view ------------------------------------------------------------------
const curWod = () => S.wods.find(x => String(x.id) === String(W.wodId));
function renderWodPicker() {
  const g = { girl: 'The Girls', hero: 'Hero WODs', benchmark: 'Benchmarks', custom: 'My WODs' };
  let h = '<option value="">Class WOD: type it in</option>';
  for (const c of Object.keys(g)) {
    const ws = S.wods.filter(w => w.category === c);
    if (ws.length) h += `<optgroup label="${g[c]}">${ws.map(w => `<option value="${w.id}">${esc(w.name)}</option>`).join('')}</optgroup>`;
  }
  $('#w-pick').innerHTML = h; $('#w-pick').value = W.wodId;
}
function renderScore() {
  const w = curWod(), type = w ? w.score_type : $('#w-type').value, s = W.score;
  const f = (k, l, ph, mode = 'numeric') => `<label>${l}<input data-s="${k}" inputmode="${mode}" value="${esc(s[k] ?? '')}" placeholder="${ph}"></label>`;
  let h;
  if (type === 'time') h = (s.capped ? f('reps', 'Reps finished', '180') : f('min', 'Minutes', '4') + f('sec', 'Seconds', '32')) +
    `<label class="chk"><input type="checkbox" data-s="capped"${s.capped ? ' checked' : ''}>Hit the time cap</label>`;
  else if (type === 'rounds_reps') h = f('rounds', 'Rounds', '12') + f('reps', 'Extra reps', '7');
  else if (type === 'reps') h = f('reps', 'Total reps', '250');
  else if (type === 'load') h = f('load', 'Load kg', '95', 'decimal');
  else if (type === 'calories') h = f('amount', 'Calories', '60', 'decimal');
  else h = f('amount', 'Metres', '5000', 'decimal');
  $('#w-score').innerHTML = h;
}
function renderWodForm() {
  const w = curWod(), s = W.sid && ses(W.sid);
  $('#w-ctx').hidden = !s;
  if (s) $('#w-ctx').textContent = `In ${sesTitle(s)} · ${fd(s.performed_on)}. A new date moves it to that day's session.`;
  $('#w-pick').value = W.wodId;
  $('#w-bench').hidden = !w; $('#w-class').hidden = !!w;
  if (w) {
    $('#w-desc').textContent = w.description + (w.time_cap_s ? `\nTime cap: ${Math.round(w.time_cap_s / 60)} min` : '');
    const b = bests(w.id);
    $('#w-best').textContent = b.n ? `Your best: ${bestTxt(b)}. ${b.n} result${b.n > 1 ? 's' : ''} logged.` : 'First time logging this one.';
    $('#w-mus-line').textContent = [['Primary', w.primary_muscles], ['Secondary', w.secondary_muscles]].filter(x => x[1]?.length).map(([k, l]) => `${k}: ${musNames(l)}`).join(' · ') || 'No muscles set, so it does not count on the muscle map.';
    $('#w-mus-open').hidden = !w.custom; $('#w-mus').hidden = true;
  } else musPicker($('#w-new-mus'), W.mus);
  $$('#w-scale button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === W.scale)));
  $('#w-del').hidden = !W.id; $('#w-h').textContent = W.id ? 'Edit result' : 'Log a WOD';
  $('#w-save').textContent = W.id ? 'Update result' : 'Save result';
  $('#w-keep').closest('label').hidden = !!W.id;
  renderScore();
}
function renderWodRecent() {
  const rs = [...S.results].sort((a, b) => b.performed_on.localeCompare(a.performed_on) || b.created_at.localeCompare(a.created_at)).slice(0, 8);
  const g = new Map();
  for (const r of rs) { if (!g.has(r.performed_on)) g.set(r.performed_on, []); g.get(r.performed_on).push(resultItem(r)); }
  $('#w-recent').innerHTML = [...g].map(([d, hs]) => `<div class="day"><h3>${esc(fd(d))}</h3>${hs.join('')}</div>`).join('') || '<p class="mute">No WODs logged yet</p>';
}
function resetWod() {
  W = { id: null, sid: null, wodId: W.wodId, scale: 'rx', score: {}, back: 'session', mus: { p: [], s: [] } };
  $('#w-new-mus-box').open = false; $('#w-date').value = today(); $('#w-rpe').value = ''; $('#w-notes').value = '';
  if (!W.wodId) { $('#w-title').value = ''; $('#w-text').value = ''; $('#w-keep').checked = false; }
  renderWodForm();
}
async function saveWod() {
  const w = curWod(), type = w ? w.score_type : $('#w-type').value, s = W.score;
  const body = { performed_on: $('#w-date').value || today(), scale: W.scale, rpe: num($('#w-rpe').value), notes: $('#w-notes').value.trim() };
  const inSes = W.sid && ses(W.sid);  // keep its session unless the date was changed
  if (inSes && inSes.performed_on === body.performed_on) body.session_id = inSes.id;
  if (w) body.wod_id = w.id;
  else {
    Object.assign(body, { title: $('#w-title').value.trim(), description: $('#w-text').value.trim(), score_type: type, primary_muscles: W.mus.p, secondary_muscles: W.mus.s });
    if (!body.title) { toast('Give the WOD a title'); $('#w-title').focus(); return; }
  }
  if (type === 'time') {
    if (s.capped) Object.assign(body, { capped: true, reps: int(s.reps) });
    else { body.time_s = Math.round((num(s.min) || 0) * 60 + (num(s.sec) || 0)); if (!body.time_s) { toast('Enter your time'); return; } }
  } else if (type === 'rounds_reps') Object.assign(body, { rounds: int(s.rounds), reps: int(s.reps) ?? 0 });
  else if (type === 'reps') body.reps = int(s.reps);
  else if (type === 'load') body.load_kg = num(s.load);
  else body.amount = num(s.amount);
  busy('#w-save', true);
  try {
    if (!w && !W.id && $('#w-keep').checked) {
      const nw = await api('/wods', { method: 'POST', body: { name: body.title, score_type: type, description: body.description, primary_muscles: W.mus.p, secondary_muscles: W.mus.s } });
      S.wods.push(nw); body.wod_id = nw.id; W.wodId = String(nw.id); renderWodPicker();
    }
    const was = !!W.id, best = body.wod_id && !was ? bests(body.wod_id).b[body.scale] : null, from = W.back;
    const saved = was ? await api('/wod-results/' + W.id, { method: 'PUT', body }) : await api('/wod-results', { method: 'POST', body });
    upsert(S.results, saved);
    if (!S.sessions.some(x => x.id === saved.session_id)) S.sessions.push(await api('/sessions/' + saved.session_id));
    const back = !!inSes;
    resetWod(); refresh();
    if (back && from === 'session') openSession(saved.session_id); else location.hash = from;
    if (best && better(saved, best)) {
      $('#toast').hidden = true;
      showRecord({ title: `${saved.title} (${SCALE[saved.scale]})`, day: fullDay(saved.performed_on), big: saved.score, unit: '', gain: wodGain(saved, best), when: fd(saved.performed_on),
        old: `Old best: ${best.score}, ${fd(best.performed_on)}`, plates: null }, { onShare: shareRecord });
    } else toast(was ? 'Result updated' : `Saved ${saved.title}: ${saved.score}`);
  } catch (e) { toast(e.message); } finally { busy('#w-save', false); }
}
/** How much better, where one number says it. */
function wodGain(n, o) {
  if (n.score_type === 'time' && !n.capped && !o.capped) return `${fmt(o.time_s - n.time_s)} faster`;
  const k = { reps: 'reps', load: 'load_kg', calories: 'amount', distance: 'amount' }[n.score_type];
  return k ? `+${kg(n[k] - o[k])}${n.score_type === 'load' ? ' kg' : ''}` : '';
}
const resultBody = r => ({ session_id: ses(r.session_id) ? r.session_id : null, performed_on: r.performed_on, wod_id: r.wod_id, title: r.title, description: r.description, score_type: r.score_type,
  time_s: r.time_s, rounds: r.rounds, reps: r.reps, load_kg: r.load_kg, amount: r.amount, capped: r.capped, scale: r.scale, rpe: r.rpe, notes: r.notes, primary_muscles: r.primary_muscles, secondary_muscles: r.secondary_muscles });
async function deleteWod() {
  const r = S.results.find(x => x.id === W.id); if (!r) return;
  try {
    await api('/wod-results/' + r.id, { method: 'DELETE' });
    const to = W.back;
    S.results = S.results.filter(x => x.id !== r.id); resetWod(); refresh(); location.hash = to;
    toast('Result deleted', async () => { upsert(S.results, await api('/wod-results', { method: 'POST', body: resultBody(r) })); refresh(); toast('Restored'); });
  } catch (err) { toast(err.message); }
}
function startWodIn(s, wodId) {  // no session: the API puts it in that day's session (ADR 0016)
  if (wodId) W.wodId = String(wodId);
  resetWod(); if (s) { W.sid = s.id; $('#w-date').value = s.performed_on; } else W.back = 'train'; renderWodForm();
  if (location.hash !== '#wod') location.hash = 'wod'; else scrollTo(0, 0);
}
function editResult(r) {
  W = { id: r.id, sid: r.session_id, wodId: r.wod_id ? String(r.wod_id) : '', scale: r.scale,
    score: { min: r.time_s ? String(Math.floor(r.time_s / 60)) : '', sec: r.time_s ? String(r.time_s % 60) : '', capped: r.capped,
      reps: r.reps ?? '', rounds: r.rounds ?? '', load: r.load_kg ?? '', amount: r.amount ?? '' }, back: current() === 'wod' ? 'session' : current(),
    mus: { p: [...(r.primary_muscles || [])], s: [...(r.secondary_muscles || [])] } };
  $('#w-new-mus-box').open = W.mus.p.length + W.mus.s.length > 0;
  $('#w-date').value = r.performed_on; $('#w-rpe').value = r.rpe ?? ''; $('#w-notes').value = r.notes || '';
  if (!r.wod_id) { $('#w-title').value = r.title; $('#w-text').value = r.description; $('#w-type').value = r.score_type; }
  renderWodForm();
  if (location.hash !== '#wod') location.hash = 'wod'; else scrollTo(0, 0);
}
function initWod() {
  $('#w-date').value = today();
  renderWodPicker();
  $('#w-pick').onchange = e => { W.wodId = e.target.value; W.score = {}; renderWodForm(); };
  $('#w-type').onchange = () => { W.score = {}; renderScore(); };
  $('#w-score').addEventListener('input', e => { const k = e.target.dataset.s; if (k && k !== 'capped') W.score[k] = e.target.value; });
  $('#w-score').addEventListener('change', e => { if (e.target.dataset.s === 'capped') { W.score.capped = e.target.checked; renderScore(); } });
  $('#w-scale').onclick = e => { const b = e.target.closest('button'); if (b) { W.scale = b.dataset.v; renderWodForm(); } };
  $('#w-save').onclick = saveWod;
  $('#w-cancel').onclick = () => { const to = W.back; resetWod(); location.hash = to; };
  $('#w-del').onclick = deleteWod;
  let mus;
  $('#w-mus-open').onclick = () => { const w = curWod(); mus = { p: [...w.primary_muscles], s: [...w.secondary_muscles] }; musPicker($('#w-mus-pick'), mus); $('#w-mus').hidden = false; $('#w-mus-open').hidden = true; };
  $('#w-mus-x').onclick = () => { $('#w-mus').hidden = true; $('#w-mus-open').hidden = false; };
  $('#w-mus-save').onclick = async () => {
    busy('#w-mus-save', true);
    try {
      upsert(S.wods, await api(`/wods/${curWod().id}/muscles`, { method: 'PUT', body: { primary_muscles: mus.p, secondary_muscles: mus.s } }));
      renderWodForm(); toast('Muscles saved');
    } catch (e) { toast(e.message); } finally { busy('#w-mus-save', false); }
  };
  renderWodForm();
}

// ---------- HISTORY -------------------------------------------------------------------
// Grouped by session (ADR 0016): date · title · duration, then its lifts and WODs in order.
function renderHistory() {
  const q = norm($('#h-q').value), g = new Map();
  for (const s of S.sessions) g.set(s.id, { s, d: s.performed_on, t: s.created_at, items: [] });
  const put = (sid, d, x) => {  // a row the server has not put in a session yet gets one per day
    const k = sid && g.has(sid) ? sid : 'day:' + d;
    if (!g.has(k)) g.set(k, { s: null, d, t: '', items: [] });
    g.get(k).items.push(x);
  };
  for (const e of S.entries) put(e.session_id, e.performed_on, { t: e.created_at, n: e.exercise.name, h: () => liftRow(e) });
  for (const r of S.results) put(r.session_id, r.performed_on, { t: r.created_at, n: r.title, h: () => resultItem(r) });
  const groups = [...g.values()].map(x => {
    const whole = !q || (x.s && norm(x.s.title).includes(q));
    return { ...x, items: (whole ? x.items : x.items.filter(i => norm(i.n).includes(q))).sort((a, b) => a.t.localeCompare(b.t)) };
  }).filter(x => x.items.length || (!q && x.s)).sort((a, b) => b.d.localeCompare(a.d) || b.t.localeCompare(a.t));
  let n = 0, cut = groups.length;
  for (let i = 0; i < groups.length; i++) { n += Math.max(1, groups[i].items.length); if (n > 400) { cut = Math.max(1, i); break; } }
  const head = x => x.s
    ? `<button class="shd" data-ses="${esc(x.s.id)}"><b>${esc(sesTitle(x.s))}</b><span class="mute">${esc(sesWhen(x.s))}</span></button>`
    : `<h3>${esc(fd(x.d))}</h3>`;
  $('#h-list').innerHTML = groups.slice(0, cut).map(x => `<div class="day">${head(x)}${x.items.map(i => i.h()).join('') ||
    '<p class="mute">Nothing logged in this session</p>'}</div>`).join('') +
    (cut < groups.length ? `<p class="mute">Showing the latest ${cut} of ${groups.length} sessions. Filter to find older ones.</p>` : '') ||
    `<p class="mute">${S.entries.length + S.results.length ? 'Nothing matches that filter' : 'Nothing logged yet. Start a session on the Train tab.'}</p>`;
}
function saveFile(blob, name) {
  const url = URL.createObjectURL(blob), a = document.createElement('a');
  a.href = url; a.download = name; document.body.append(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 5000);
}
async function exportFile(btn, path, name) {
  busy(btn, true);
  try {
    const t = await auth.token(), r = await read('/export/' + path, { headers: t ? { Authorization: 'Bearer ' + t } : {} });
    if (!r.ok) throw new Error('Export failed: ' + r.status);
    saveFile(await r.blob(), name);
  } catch (e) { toast(e.message); } finally { busy(btn, false); }
}

// ---------- YOUR DATA (ADR 0041) ----------
function openDelete(on) {
  $('#d-del').hidden = !on; $('#d-open').setAttribute('aria-expanded', String(on));
  $('#d-word').value = ''; $('#d-go').disabled = true;
  if (on) $('#d-word').focus();
}
/** The whole account (ADR 0061). Typed DELETE, then a new sign-in, and only then anything is deleted: `finishLeaving`. */
function openLeave(on) {
  $('#x-del').hidden = !on; $('#x-open').setAttribute('aria-expanded', String(on));
  $('#x-word').value = ''; $('#x-go').disabled = true;
  if (on) $('#x-word').focus();
}
async function startLeaving() {
  busy('#x-go', true);
  try { await auth.startLeaving(); } catch (e) { toast(e.message); busy('#x-go', false); }
}
/** The rows first, then the sign-in. If the second fails the sign-in is still there, so it can be tried again. */
async function finishLeaving() {
  const box = $('#leaving'), err = $('#lv-err'), go = $('#lv-go');
  $('#boot').hidden = true; box.hidden = false;
  err.hidden = go.hidden = true;
  try {
    await api('/me', { method: 'DELETE' });
    try { await auth.deleteSignIn(); } catch { throw new Error("Your data is deleted, but your sign-in and email address aren't yet."); }
  } catch (e) {
    err.textContent = e.message; err.hidden = go.hidden = false;
    go.onclick = finishLeaving; go.focus();
    return;
  }
  await dropCopy();
  try { for (const k of Object.keys(localStorage)) if (k.startsWith('klift.') && k !== 'klift.tokens') localStorage.removeItem(k); } catch { /* private mode */ }
  try { sessionStorage.setItem('klift.gone', auth.withApple ? 'apple' : 'email'); } catch { /* private mode */ }
  auth.logout();  // forgets the tokens, and Cognito's cookie
}
async function deleteAll() {
  busy('#d-go', true);
  try { await api('/me/data', { method: 'DELETE' }); } catch (e) { toast(e.message); busy('#d-go', false); return; }
  await dropCopy();
  // the sign-in stays; everything else on this device goes: the open session, plans, half-typed lifts
  try { for (const k of Object.keys(localStorage)) if (k.startsWith('klift.') && k !== 'klift.tokens') localStorage.removeItem(k); } catch { /* private mode */ }
  location.replace('/');
}
function initData() {
  $('#h-csv').onclick = () => exportFile('#h-csv', 'lifts.csv', `lifts-${today()}.csv`);
  $('#d-all').onclick = () => exportFile('#d-all', 'all.json', `klift-${today()}.json`);
  $('#d-open').onclick = () => openDelete($('#d-del').hidden);
  $('#d-cancel').onclick = () => openDelete(false);
  $('#d-word').oninput = e => { $('#d-go').disabled = e.target.value.trim().toUpperCase() !== 'DELETE'; };
  $('#d-go').onclick = deleteAll;
  $('#x-open').hidden = !auth.canLeave;
  $('#x-open').onclick = () => openLeave($('#x-del').hidden);
  $('#x-cancel').onclick = () => openLeave(false);
  $('#x-word').oninput = e => { $('#x-go').disabled = e.target.value.trim().toUpperCase() !== 'DELETE'; };
  $('#x-go').onclick = startLeaving;
}

// ---------- IMPORT (ADR 0015): preview first, then all or nothing, undo by import id ----------
const EXAMPLE_CSV = 'date,exercise,set,weight_kg,reps,unit,rpe,side,warmup,notes\n' +
  '2025-03-04,Snatch,1,40,3,,,,y,"Felt fast, good turnover"\n2025-03-04,Snatch,2,60,2,,7,,,\n2025-03-04,Snatch,3,70,1,,8.5,,,\n' +
  '2025-03-04,Back squat,1,120,5,,8,,,\n2025-03-06,DB curl,1,12,10,,,L,,\n2025-03-06,DB curl,2,12,10,,,R,,\n2025-03-06,Pull-up,1,0,8,,,,,\n2025-03-06,Plank,1,0,45,s,,,,\n';
let IMP = { text: null, rep: null, err: '' };
const plural = (n, w) => `${n.toLocaleString('en-GB')} ${w}${n === 1 ? '' : 's'}`;
function openImport(on) {
  $('#imp').hidden = !on; $('#h-imp').setAttribute('aria-expanded', String(on));
  if (!on) { IMP = { text: null, rep: null, err: '' }; $('#imp-file').value = ''; $('#imp-create').checked = false; }
  renderImport();
}
async function previewImport() {
  const f = $('#imp-file').files[0];
  IMP = { text: null, rep: null, err: '' };
  if (f && f.size > 2e6) IMP.err = 'The file is larger than 2 MB: split it into smaller files.';
  else if (f) {
    $('#imp-out').innerHTML = '<p class="mute">Checking the file…</p>';
    try {
      IMP.text = await f.text();
      IMP.rep = await api('/import/lifts.csv?dry_run=true', { method: 'POST', body: IMP.text, type: 'text/csv' });
    } catch (e) { IMP.err = e.message; }
  }
  renderImport();
}
function renderImport() {
  const r = IMP.rep, miss = r ? r.missing_exercises : [];
  let h = IMP.err ? `<p class="err">${esc(IMP.err)}</p>` : '';
  if (r) {
    h += r.entries
      ? `<p><b>${plural(r.entries, 'lift')}, ${plural(r.sets, 'set')}</b> from ${esc(fd(r.first_date))} to ${esc(fd(r.last_date))}, ${plural(r.exercises, 'exercise')}, ${plural(r.sessions, 'session')}.</p>`
      : '<p><b>Nothing new to import.</b></p>';
    if (r.duplicates) h += `<p class="mute">${plural(r.duplicates, 'lift')} already in your log will be skipped.</p>`;
    if (r.errors.length) {
      h += `<p class="err">Fix ${r.errors.length + r.more_errors === 1 ? 'this row' : 'these rows'} in the file, then choose it again. Nothing is imported until every row is right.</p><ul class="errs">` +
        r.errors.map(e => `<li>Row ${e.row}${e.column ? ', ' + esc(e.column) : ''}: ${esc(e.message)}</li>`).join('') + '</ul>' +
        (r.more_errors ? `<p class="mute">…and ${plural(r.more_errors, 'more error')}.</p>` : '');
    }
    if (miss.length) h += `<p>Klift doesn't know ${miss.length === 1 ? 'this exercise' : 'these exercises'}: <b>${miss.map(esc).join(', ')}</b>. Rename ${miss.length === 1 ? 'it' : 'them'} in the file to Klift's names (search when you add a lift), or create ${miss.length === 1 ? 'it as a custom exercise' : 'them as custom exercises'}.</p>`;
  }
  $('#imp-out').innerHTML = h;
  $('#imp-create-l').hidden = !miss.length;
  $('#imp-go').disabled = !r || !!r.errors.length || !r.entries || (!!miss.length && !$('#imp-create').checked);
  const last = LS.get('klift.lastImport', null);
  $('#imp-last').hidden = !last;
  if (last) $('#imp-last-t').textContent = `Last import: ${plural(last.entries, 'lift')}, ${fd(last.on)}.`;
  disarmUndo();
}
async function reloadLifts() {  // after an import or its undo: lifts, exercises, sessions and bests all change
  takeLog(await api('/bootstrap'));
  if (S.cur && !ses(S.cur)) { S.cur = null; E.open = false; LS.set('klift.cur', null); saveDraft(); }
  refresh(); keepCopy();
}
async function runImport() {
  busy('#imp-go', true);
  try {
    const q = $('#imp-create').checked ? '?create_missing=true' : '';
    const r = await api('/import/lifts.csv' + q, { method: 'POST', body: IMP.text, type: 'text/csv' });
    if (r.import_id) LS.set('klift.lastImport', { id: r.import_id, entries: r.entries, on: today() });
    await reloadLifts();
    IMP = { text: null, rep: null, err: '' }; $('#imp-file').value = ''; $('#imp-create').checked = false;
    renderImport();
    toast(r.entries ? `Imported ${plural(r.entries, 'lift')}` + (r.created_exercises.length ? ` and ${plural(r.created_exercises.length, 'new exercise')}` : '') : 'Nothing new to import');
  } catch (e) { IMP.err = e.message; renderImport(); }  // renderImport sets the button again: no finally here
}
// Undo deletes many lifts and can't itself be undone: the first tap asks, the second does it (no modal dialogs).
let undoArmed = null;
function disarmUndo() { clearTimeout(undoArmed); undoArmed = null; $('#imp-undo').textContent = 'Undo this import'; }
async function undoImport() {
  const last = LS.get('klift.lastImport', null);
  if (!last) return;
  if (!undoArmed) {
    $('#imp-undo').textContent = `Tap again to delete ${plural(last.entries, 'lift')}`;
    undoArmed = setTimeout(disarmUndo, 5000);
    return;
  }
  disarmUndo(); busy('#imp-undo', true);
  try {
    await api('/imports/' + last.id, { method: 'DELETE' });
    toast('Import undone');
  } catch (e) { if (!/not found/i.test(e.message)) { toast(e.message); return; } toast('That import was already removed'); }
  finally { busy('#imp-undo', false); }
  try { localStorage.removeItem('klift.lastImport'); } catch { /* private mode */ }
  renderImport();
  await reloadLifts().catch(e => toast(e.message));
}
function initImport() {
  $('#h-imp').onclick = () => openImport($('#imp').hidden);
  $('#imp-close').onclick = () => openImport(false);
  $('#imp-example').onclick = () => saveFile(new Blob([EXAMPLE_CSV], { type: 'text/csv' }), 'klift-lifts-example.csv');
  $('#imp-file').onclick = e => { e.target.value = ''; };  // choosing the same file again re-checks it
  $('#imp-file').onchange = previewImport;
  $('#imp-create').onchange = renderImport;
  $('#imp-go').onclick = runImport;
  $('#imp-undo').onclick = undoImport;
}

// ---------- EXERCISES (ADR 0028) ------------------------------------------------------
let X = { cat: '', y: 0 };  // y: how far the list was scrolled, to come back to the same place
const GROUPS = ['Snatch', 'Clean', 'Jerk', 'Clean & jerk', 'Pull', 'Squat', 'Deadlift & hinge', 'Press', 'Pull-up & back', 'Single leg'];  // first in the list; other groups follow by name
const groupAt = c => (GROUPS.indexOf(c) + 1) || GROUPS.length + 1;
const musNames = l => (l || []).map(m => LABEL[m]).join(', ');
function renderExercises() {
  const id = +location.hash.split('/')[1] || null, ex = id && S.exId.get(id);
  if (id && !ex && !stale) { toast('That exercise no longer exists'); history.replaceState(null, '', '#exercises'); }
  $('#x-board').hidden = !!ex; $('#x-one').hidden = !ex;
  if (ex) renderExercise(ex); else renderExList();
}
function renderExList() {
  const cats = [...new Set(S.ex.map(e => e.category))].sort((a, b) => groupAt(a) - groupAt(b) || a.localeCompare(b)), q = $('#x-q').value.trim();
  if (!cats.includes(X.cat)) X.cat = '';
  const only = choice('#x-mus'), c = only || muscleIn(q);
  $('#x-cats').hidden = !!q || !!only;  // a search looks in every group
  $('#x-cats').innerHTML = ['', ...cats].map(c => `<button data-cat="${esc(c)}" aria-pressed="${c === X.cat}">${esc(c || 'All')}</button>`).join('');
  const row = e => {
    const m = heaviest(S.bests[e.id]?.rep_maxes || []);
    return `<a class="entry" href="#exercises/${e.id}"><b>${esc(e.name)}</b><span class="r">${m ? `${kg(m.weight_kg)} kg × ${m.reps}${sec(e)}` : ''}</span><span class="s">${esc(musNames(e.primary_muscles) || 'No muscles set')}</span></a>`;
  };
  const found = q ? search(q, Infinity) : [], named = only ? [] : found;
  const by = c ? byMuscle(only && q ? found : S.ex, c, S.use, new Set(named.map(e => e.id))) : { main: [], also: [] };
  const part = (t, l) => (l.length ? `<h3>${esc(t)}</h3>` + l.map(row).join('') : '');
  const hits = named.map(row).join('') + (c ? part(`Mainly ${c.name.toLowerCase()}`, by.main) + part(`Also works ${c.name.toLowerCase()}`, by.also) : '');
  $('#x-list').innerHTML = q || only ? hits || '<p class="mute">No exercise matches. You can create one when you add a lift.</p>'
    : cats.filter(c => !X.cat || c === X.cat).map(c => `<h3>${esc(c)}</h3>` + S.ex.filter(e => e.category === c).sort(byName).map(row).join('')).join('');
}
function renderExercise(e) {
  const id = moveOf(e), kit = e.equipment.replace(/_/g, ' ');
  $('#x-name').textContent = e.name;
  $('#x-sub').textContent = [e.category, kit[0].toUpperCase() + kit.slice(1), e.unilateral && 'One side at a time'].filter(Boolean).join(' · ');
  $('#x-pic').hidden = !id;
  if (id) drawMove($('#x-move'), id, e.name, () => { $('#x-pic').hidden = true; });
  $('#x-mus').innerHTML = [['Primary', e.primary_muscles], ['Secondary', e.secondary_muscles]].filter(x => x[1]?.length).map(([k, l]) => `<dt>${k}</dt><dd>${esc(musNames(l))}</dd>`).join('') || '<dt>No muscles set</dt>';
  showDetails($('#x-det'), e.id, null);
  $('#x-rec').hidden = !S.bests[e.id]; $('#x-rec').href = '#records/' + e.id;
}
function initExercises() {
  $('#x-q').oninput = $('#x-mus').onchange = renderExList;
  for (const sel of ['#x-mus', '#l-qm', '#rt-qm']) $(sel).innerHTML = '<option value="">Any muscle</option>' + CHOICES.map((m, i) => `<option value="${i}">${esc(m.name)}</option>`).join('');
  $('#x-cats').onclick = e => { const b = e.target.closest('button'); if (b) { X.cat = b.dataset.cat; renderExList(); } };
  $('#x-list').onclick = e => { if (e.target.closest('a')) X.y = scrollY; };
  $('#x-move').onclick = e => e.currentTarget.classList.toggle('still');
}

// ---------- RECORDS -----------------------------------------------------------------
let lastRec = null;
const heaviest = rms => rms.reduce((b, m) => (!b || m.weight_kg > b.weight_kg || (m.weight_kg === b.weight_kg && m.reps > b.reps) ? m : b), null);
const exOf = id => S.exId.get(id) || S.entries.find(e => e.exercise.id === id)?.exercise;
async function renderRecords() {
  const id = +location.hash.split('/')[1] || null;
  if (id) recMode = 'lifts';
  $('#r-mode').hidden = !!id; $('#r-board').hidden = recMode !== 'lifts' || !!id; $('#r-wods').hidden = recMode !== 'wods'; $('#r-lifts').hidden = !id;
  $('#r-empty').hidden = true;
  $$('#r-mode button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === recMode)));
  if (recMode === 'wods') return renderWodBests();
  if (!id) { recEx = null; return renderBoard(); }
  if (recEx !== id) { recEx = id; baseAuto = true; $('#r-title').textContent = exOf(id)?.name || 'Records'; for (const x of ['#r-kpis', '#r-rm', '#r-chart', '#p-table']) $(x).innerHTML = ''; }
  let rec;
  try { rec = await recordsOf(id); } catch (e) { toast(e.message); return; }
  if (rec.exercise.id !== recEx) return; // a newer selection is loading
  lastRec = rec;
  const rm = rec.rep_maxes, timed = rec.exercise.timed, one = timed ? null : rm.find(m => m.reps === 1), top = heaviest(rm);
  $('#r-title').textContent = one ? `${rec.exercise.name}: best single ${kg(one.weight_kg)} kg`
    : top ? `${rec.exercise.name}: best ${kg(top.weight_kg)} kg × ${top.reps}${sec(rec.exercise)}`
    : rec.best_reps_bodyweight ? `${rec.exercise.name}: best ${timed ? '' : 'set '}${cnt(rec.best_reps_bodyweight, rec.exercise)}` : rec.exercise.name;
  $('#r-rm-h').textContent = timed ? 'Best weight by seconds' : 'Best weight by reps'; $('#r-pct').hidden = timed;  // a percentage of a hold says nothing
  const last = rec.sessions[rec.sessions.length - 1];
  $('#r-kpis').innerHTML = [['Sessions', rec.sessions.length], ['Last session', last ? fds(last.performed_on) : '—'],
    ['Last top set', last && last.top_weight_kg ? kg(last.top_weight_kg) + ' kg' : '—']]
    .map(([k, v]) => `<div><span class="mute">${k}</span><b>${esc(v)}</b></div>`).join('');
  $('#r-rm').innerHTML = rm.length
    ? `<thead><tr><th>${timed ? 'Seconds' : 'Reps'}</th><th>Best kg</th><th>Date</th><th>RPE</th></tr></thead><tbody>${rm.map(m => `<tr><td>${m.reps}</td><td><b>${stk(rec.exercise, m.weight_kg)}${kg(m.weight_kg)}</b></td><td>${esc(fds(m.performed_on))}</td><td>${m.rpe ?? '—'}</td></tr>`).join('')}</tbody>`
    : '<tbody><tr><td class="mute">No weighted working sets yet</td></tr></tbody>';
  chartR = rec.sessions.filter(s => s.top_weight_kg > 0).map(s => ({ d: s.performed_on, v: s.top_weight_kg }));
  for (const el of [$('#r-chart-h'), $('#r-chart')]) el.toggleAttribute('hidden', !chartR.length);  // no weighted sets: no empty chart
  drawLine($('#r-chart'), chartR, []);
  if (baseAuto) $('#p-base').value = one ? kg(one.weight_kg) : '';
  renderPct();
}
/** Snatch, clean & jerk and their total (ADR 0022: real lifts only), then every other lift with its trend. */
function renderBoard() {
  const ids = Object.keys(S.bests).map(Number).filter(exOf);
  $('#r-empty').hidden = !!ids.length; $('#r-board').hidden = !ids.length;
  if (!ids.length) return;
  const main = ['Snatch', 'Clean & jerk'].map(n => S.ex.find(e => e.name === n && !e.custom));
  const best = main.map(e => (e && S.bests[e.id] ? rmBest(S.bests[e.id].rep_maxes, 1) : null));
  const cell = (e, m) => `<a href="#records/${e.id}"><span>${esc(e.name)}</span><b>${kg(m.weight_kg)}</b>${stk(e, m.weight_kg)}</a>`;
  $('#r-tot').innerHTML = best[0] || best[1] ? `<div class="tot">${main.map((e, i) => (best[i] ? cell(e, best[i]) : `<a href="#session"><span>${esc(e.name)}</span><b>–</b></a>`)).join('')}` +
    (best[0] && best[1] ? `<a href="#records" aria-label="Total ${kg(best[0].weight_kg + best[1].weight_kg)} kg"><span>Total</span><b>${kg(best[0].weight_kg + best[1].weight_kg)}</b><span>kg</span></a>` : '<a href="#records"><span>Total</span><b>–</b><span>Log both lifts</span></a>') + '</div>' : '';
  const tops = {};
  for (const e of S.entries) { const w = topW(e); if (w > 0) { const t = (tops[e.exercise.id] ||= {}); t[e.performed_on] = Math.max(t[e.performed_on] || 0, w); } }
  const rows = ids.filter(id => !main.some((e, i) => e && best[i] && e.id === id)).sort((a, b) => (S.use.get(b) || 0) - (S.use.get(a) || 0) || exOf(a).name.localeCompare(exOf(b).name));
  $('#r-list').innerHTML = rows.map(id => {
    const ex = exOf(id), b = S.bests[id], m = heaviest(b.rep_maxes);
    return `<a class="lrow" href="#records/${id}"><b>${esc(ex.name)}</b><span class="s">${m ? `${m.reps === 1 && !ex.timed ? 'Single' : cnt(m.reps, ex)}, ${esc(fd(m.performed_on))}` : 'Bodyweight'}</span>${spark(Object.entries(tops[id] || {}).sort().slice(-12).map(x => x[1]))}<span class="r">${m ? stk(ex, m.weight_kg) + kg(m.weight_kg) + ' kg' : cnt(b.best_reps_bodyweight, ex)}</span></a>`;
  }).join('');
}
function spark(v) {
  if (v.length < 2) return '<svg aria-hidden="true"></svg>';
  const lo = Math.min(...v), hi = Math.max(...v), X = i => (2 + i / (v.length - 1) * 58).toFixed(1), Y = x => (hi === lo ? 14 : 25 - (x - lo) / (hi - lo) * 22).toFixed(1);
  return `<svg viewBox="0 0 64 28" aria-hidden="true"><polyline points="${v.map((x, i) => X(i) + ',' + Y(x)).join(' ')}"/><circle cx="${X(v.length - 1)}" cy="${Y(v[v.length - 1])}" r="3"/></svg>`;
}
function renderPct() {
  const b = num($('#p-base').value), rd = +S.set.round, bar = +S.set.bar, t = $('#p-table'), ex = lastRec?.exercise;
  if (!b) { t.innerHTML = '<tbody><tr><td class="mute">Log a single, or type a base weight, to fill this table</td></tr></tbody>'; return; }
  const showPl = isBarbell(ex);
  t.innerHTML = `<thead><tr><th>%</th><th>kg</th>${showPl ? '<th>Plates each side</th>' : ''}</tr></thead><tbody>` +
    [50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 100, 105].map(p => {
      const w = Math.round(b * p / 100 / rd) * rd, r = showPl ? plates(w, bar) : null;
      const pl = r ? (r.out.map(x => `<span class="dot ${pcls(x)}"></span>${x}`).join(' ') || 'empty bar') + (r.left ? ` +${kg(r.left)}` : '') : 'under the bar';
      return `<tr><td>${p}%</td><td><b>${kg(w)}</b></td>${showPl ? `<td>${pl}</td>` : ''}</tr>`;
    }).join('') + '</tbody>';
}
function renderWodBests() {
  const ids = [...new Set(S.results.filter(r => r.wod_id).map(r => r.wod_id))];
  $('#r-wlist').innerHTML = ids.map(id => {
    const w = S.wods.find(x => x.id === id), b = bests(id);
    return w ? `<button class="entry" data-wod="${id}"><b>${esc(w.name)}</b><span class="r">${esc((b.b.rx_plus || b.b.rx || b.b.scaled).score)}</span><span class="s">${esc(bestTxt(b))} · ${b.n} logged</span></button>` : '';
  }).join('') || '<p class="mute">Log a benchmark or a saved WOD to see your bests here</p>';
}
function initRecords() {
  $('#r-mode').onclick = e => { const b = e.target.closest('button'); if (b) { recMode = b.dataset.v; renderRecords(); } };
  $('#p-base').oninput = () => { baseAuto = false; renderPct(); };
  $('#p-round').value = S.set.round;
  $('#p-round').onchange = e => { S.set.round = e.target.value; LS.set('klift.settings', S.set); renderPct(); };
  $('#r-wlist').onclick = e => { const b = e.target.closest('[data-wod]'); if (b) { W.wodId = b.dataset.wod; resetWod(); W.back = 'records'; location.hash = 'wod'; } };
}

// ---------- BODY ------------------------------------------------------------------------
function renderBody() {
  $$('#b-mode button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === MM.mode)));
  $('#b-weight').hidden = MM.mode !== 'weight'; $('#b-muscles').hidden = MM.mode !== 'muscles';
  if (MM.mode === 'muscles') renderMuscles(); else renderWeight();
}
function renderWeight() {
  const A = [...S.bw].sort((a, b) => a.measured_on.localeCompare(b.measured_on));
  const avg = A.map(o => {
    const t = toD(o.measured_on).getTime(), win = A.filter(x => { const u = toD(x.measured_on).getTime(); return u <= t && u > t - 7 * 864e5; });
    return { d: o.measured_on, v: win.reduce((s, x) => s + x.weight_kg, 0) / win.length };
  });
  chartB = { pts: A.map(o => ({ d: o.measured_on, v: o.weight_kg })), avg };
  drawLine($('#b-chart'), chartB.pts, chartB.avg);
  if (!A.length) {
    $('#b-title').textContent = 'Bodyweight'; $('#b-kpis').innerHTML = '';
    $('#b-list').innerHTML = '<p class="mute">Weigh in at the same time each morning for a clean trend</p>'; return;
  }
  const last = avg[avg.length - 1], tl = toD(last.d).getTime();
  const prev = [...avg].reverse().find(q => toD(q.d).getTime() <= tl - 28 * 864e5);
  const ch = prev ? last.v - prev.v : null, sign = c => (c > 0 ? '+' : c < 0 ? '−' : '±') + kg(Math.abs(c)).replace(/(\.\d)\d+/, '$1');
  const r1 = v => (Math.round(v * 10) / 10).toFixed(1);
  $('#b-title').textContent = `7-day average ${r1(last.v)} kg` + (ch != null ? `, ${sign(ch)} kg in 4 weeks` : '');
  const latest = A[A.length - 1];
  $('#b-kpis').innerHTML = [['Latest', `${r1(latest.weight_kg)} kg`], ['7-day avg', `${r1(last.v)} kg`], ['4-week change', ch != null ? sign(ch) + ' kg' : 'Needs 4 wk']]
    .map(([k, v]) => `<div><span class="mute">${k}</span><b>${esc(v)}</b></div>`).join('');
  $('#b-list').innerHTML = '<h3>Recent weigh-ins</h3>' + [...A].reverse().slice(0, 14).map(o =>
    `<div class="entry"><b>${esc(fd(o.measured_on))}</b><span class="r">${r1(o.weight_kg)} kg <button class="ghost" data-bdel="${o.measured_on}" aria-label="Delete weigh-in for ${esc(fd(o.measured_on))}">×</button></span></div>`).join('');
}
function initBody() {
  $('#b-mode').onclick = e => { const b = e.target.closest('button'); if (b) { MM.mode = b.dataset.v; LS.set('klift.bodymode', MM.mode); renderBody(); } };
  $('#m-days').onclick = e => { const b = e.target.closest('button'); if (b) { MM.days = +b.dataset.v; renderMuscles(); } };
  $('#m-view').onclick = e => { const b = e.target.closest('button'); if (b) { MM.view = b.dataset.v; renderMuscles(); } };
  const setBody = async v => {
    try { S.settings = await api('/settings', { method: 'PUT', body: { body_type: v } }); renderMuscles(); }
    catch (err) { toast(err.message); }
  };
  $('#m-pick').onclick = e => { const b = e.target.closest('[data-bt]'); if (b) setBody(b.dataset.bt); };
  $('#m-bt').onclick = e => { const b = e.target.closest('button'); if (b && b.dataset.v !== S.settings.body_type) setBody(b.dataset.v); };
  const pick = e => { const t = e.target.closest('[data-m]'); if (t) { MM.sel = MM.sel === t.dataset.m ? null : t.dataset.m; renderMuscles(); } };
  $('#m-svg').onclick = pick; $('#m-list').onclick = pick;
  $('#m-svg').onkeydown = e => { if ((e.key === 'Enter' || e.key === ' ') && e.target.dataset.m) { e.preventDefault(); pick(e); $(`#m-svg [data-m="${MM.sel || e.target.dataset.m}"][tabindex]`)?.focus(); } };
  $('#b-date').value = today();
  $('#b-form').onsubmit = async e => {
    e.preventDefault();
    const v = num($('#b-kg').value), d = $('#b-date').value || today();
    if (!v || v < 20 || v > 400) { toast('Enter your weight in kg'); return; }
    try { upsertBw(await api('/bodyweight/' + d, { method: 'PUT', body: { weight_kg: v } })); $('#b-kg').value = ''; renderWeight(); toast('Weigh-in saved'); }
    catch (err) { toast(err.message); }
  };
  $('#b-list').onclick = async e => {
    const b = e.target.closest('[data-bdel]'); if (!b) return;
    const o = S.bw.find(x => x.measured_on === b.dataset.bdel);
    try {
      await api('/bodyweight/' + o.measured_on, { method: 'DELETE' });
      S.bw = S.bw.filter(x => x !== o); renderWeight();
      toast('Weigh-in deleted', async () => { upsertBw(await api('/bodyweight/' + o.measured_on, { method: 'PUT', body: { weight_kg: o.weight_kg } })); renderWeight(); });
    } catch (err) { toast(err.message); }
  };
}
// ---------- MUSCLES (ADR 0014, 0048, 0051) ----------------------------------------------------------------
const WEEK_TARGET = 15; // working sets per muscle per week that count as full red
/** The sets a WOD counts as (ADR 0048): 3, or 4 at RPE 8.5 or more; above that 3 for every 30 minutes, up to 6.
 *  The time is the one it took, else the time cap of the named WOD. */
const wodSets = (r, w) => Math.min(6, Math.max(r.rpe >= 8.5 ? 4 : 3, ((r.score_type === 'time' && !r.capped ? r.time_s : w?.time_cap_s) || 0) / 600));
/** The sets a run counts as (ADR 0051): 1 for every 30 minutes, up to 3. A hard one (tempo, intervals, a race, RPE 8.5 or more) 2, up to 4. */
const runSets = r => (['tempo', 'intervals', 'race'].includes(r.kind) || r.rpe >= 8.5 ? Math.min(4, r.duration_s / 900) : Math.min(3, r.duration_s / 1800));
const RUN = { primary_muscles: ['quads', 'calves'], secondary_muscles: ['glutes', 'hamstrings'] }; // as in app/wod_muscles.py
const RUN_NAME = { easy: 'Easy run', long: 'Long run', tempo: 'Tempo run', intervals: 'Intervals (run)', race: 'Race (run)' };
const n1 = v => String(Math.round(v * 10) / 10);
/** Working sets per muscle over the last `days` days: warm-ups skipped, L/R sets count half,
 *  primary muscles +1 per set, secondary +0.5. Also returns the exercises, WODs and runs behind each muscle. */
function muscleSets(days) {
  const from = iso(daysAgo(days - 1)), tot = {}, by = {}, unmapped = new Set();
  const add = (name, x, n, wod) => {
    if (!x.primary_muscles?.length && !x.secondary_muscles?.length) { unmapped.add(name); return; }
    for (const [list, w] of [[x.primary_muscles, 1], [x.secondary_muscles, 0.5]]) {
      for (const m of list || []) {
        tot[m] = (tot[m] || 0) + n * w;
        const k = (by[m] ||= {}), y = (k[wod ? `${name} (WOD)` : name] ||= { sets: 0, role: w === 1 ? 'primary' : 'secondary' });
        y.sets += n * w;
      }
    }
  };
  const inTime = x => x.performed_on >= from && x.performed_on <= today();
  for (const e of S.entries.filter(inTime)) {
    const ex = S.exId.get(e.exercise.id) || e.exercise, n = e.sets.reduce((a, s) => a + (s.is_warmup ? 0 : s.side ? 0.5 : 1), 0);
    if (n) add(ex.name, ex, n);
  }
  for (const r of S.results.filter(inTime)) { const w = S.wods.find(x => x.id === r.wod_id); add(r.title, w || r, wodSets(r, w), true); } // a named WOD as it is now
  for (const r of S.runs.filter(inTime)) add(RUN_NAME[r.kind] || 'Run', RUN, runSets(r));
  return { tot, by, unmapped: [...unmapped] };
}
const dark = matchMedia('(prefers-color-scheme: dark)');
const heat = t => { // light: white → #d7261e. Dark: a quiet grey → #d7261e, so what you trained stands out
  const [r, g, b] = dark.matches ? [51, 57, 66] : [255, 255, 255];
  const c = (a, z) => Math.round(a + (z - a) * Math.min(1, Math.max(0, t)));
  return `rgb(${c(r, 215)},${c(g, 38)},${c(b, 30)})`;
};
function renderMuscles() {
  const { tot, by, unmapped } = muscleSets(MM.days), target = WEEK_TARGET * MM.days / 7, bt = S.settings.body_type;
  const sets = m => tot[m] || 0, fill = m => heat(sets(m) / target);
  $$('#m-days button').forEach(b => b.setAttribute('aria-pressed', String(+b.dataset.v === MM.days)));
  $$('#m-view button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === MM.view)));
  $$('#m-bt button').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.v === bt)));
  $('#m-pick').hidden = !!bt; $('#m-wrap').hidden = !bt;
  $('#m-max').textContent = `${Math.round(target)}+ sets`;
  const worked = MUSCLES.filter(([m]) => sets(m) > 0).length;
  $('#m-title').textContent = worked ? `${worked} of ${MUSCLES.length} muscles worked` : 'Muscles worked';
  if (bt) {
    drawBody($('#m-svg'), { sex: bt, view: MM.view, fill, label: m => `${LABEL[m]}: ${n1(sets(m))} sets` });
    if (MM.sel) $$(`#m-svg [data-m="${MM.sel}"]`).forEach(p => p.classList.add('sel'));
  }
  const d = $('#m-detail');
  d.hidden = !MM.sel;
  if (MM.sel) {
    const ex = Object.entries(by[MM.sel] || {}).sort((a, b) => b[1].sets - a[1].sets);
    d.innerHTML = `<h3>${esc(LABEL[MM.sel])}: ${n1(sets(MM.sel))} of ${Math.round(target)} sets</h3>` + (ex.length
      ? ex.map(([n, x]) => `<div class="entry"><b>${esc(n)}</b><span class="r">${n1(x.sets)}</span><span class="s">${x.role}</span></div>`).join('')
      : `<p class="mute">No logged lift, WOD or run worked this muscle in the last ${MM.days} days</p>`);
  }
  $('#m-list').innerHTML = [...MUSCLES].sort((a, b) => sets(b[0]) - sets(a[0])).map(([m, l]) => {
    const v = sets(m), pct = Math.min(100, v / target * 100);
    return `<button class="mrow${v ? '' : ' zero'}" data-m="${m}" aria-pressed="${MM.sel === m}"><span>${esc(l)}</span>` +
      `<span class="bar2"><i data-w="${pct.toFixed(1)}" data-c="${fill(m)}"></i></span><b>${n1(v)}</b></button>`;
  }).join('') + (unmapped.length ? `<p class="mute">Not counted (no muscles set): ${esc(unmapped.join(', '))}. Pick the exercise or the WOD when you log it to set them.</p>` : '');
  $$('#m-list .bar2 i').forEach(i => { i.style.width = i.dataset.w + '%'; i.style.background = i.dataset.c; }); // CSSOM: allowed by the CSP
}

// Muscle picker for custom exercises: tap a chip in Primary or Secondary; a muscle sits in one list at most.
let newMus = { p: [], s: [] };
function musPicker(box, st) {
  const chips = (k, title) => `<label>${title}</label><div class="chips${k === 's' ? ' sec' : ''}" data-k="${k}">` +
    MUSCLES.map(([m, l]) => `<button type="button" data-mk="${m}" aria-pressed="${st[k].includes(m)}">${esc(l)}</button>`).join('') + '</div>';
  box.innerHTML = chips('p', 'Primary muscles (optional)') + chips('s', 'Secondary muscles (optional)');
  box.onclick = e => {
    const b = e.target.closest('[data-mk]'); if (!b) return;
    const k = b.parentElement.dataset.k, o = k === 'p' ? 's' : 'p', m = b.dataset.mk;
    if (st[k].includes(m)) st[k] = st[k].filter(x => x !== m);
    else { if (st[k].length >= 6) { toast('Up to 6 muscles in each list'); return; } st[k].push(m); st[o] = st[o].filter(x => x !== m); }
    musPicker(box, st);
  };
}
function renderMusLine() {
  const b = $('#l-mus-open'), e = L.ex;
  $('#l-mus').hidden = true;
  b.hidden = !(e && e.custom);
  if (b.hidden) return;
  const parts = [e.primary_muscles.length && `Primary: ${musNames(e.primary_muscles)}`, e.secondary_muscles.length && `Secondary: ${musNames(e.secondary_muscles)}`].filter(Boolean);
  b.textContent = parts.length ? `${parts.join(' · ')} · Edit` : 'No muscles set · Add them';
}

const upsertBw = o => { const i = S.bw.findIndex(x => x.measured_on === o.measured_on); i < 0 ? S.bw.push(o) : (S.bw[i] = o); };

// ---------- chart -------------------------------------------------------------------------
function drawLine(svg, pts, avg) {
  const W_ = svg.clientWidth || 320, H = 200, p = { l: 42, r: 12, t: 12, b: 28 };
  svg.setAttribute('viewBox', `0 0 ${W_} ${H}`);
  if (!pts.length) { svg.innerHTML = `<text x="${W_ / 2}" y="${H / 2}" text-anchor="middle" class="ax">No data yet</text>`; return; }
  const xs = pts.map(q => toD(q.d).getTime()), vs = pts.map(q => q.v).concat(avg.map(q => q.v));
  let x0 = Math.min(...xs), x1 = Math.max(...xs); if (x0 === x1) { x0 -= 3 * 864e5; x1 += 3 * 864e5; }
  let y0 = Math.min(...vs), y1 = Math.max(...vs); const py = Math.max((y1 - y0) * 0.15, 1); y0 -= py; y1 += py;
  const X = d => p.l + (toD(d).getTime() - x0) / (x1 - x0) * (W_ - p.l - p.r), Y = v => p.t + (1 - (v - y0) / (y1 - y0)) * (H - p.t - p.b);
  let g = '';
  for (let i = 0; i <= 3; i++) { const v = y0 + (y1 - y0) * i / 3; g += `<line x1="${p.l}" x2="${W_ - p.r}" y1="${Y(v)}" y2="${Y(v)}" class="gl"/><text x="${p.l - 6}" y="${Y(v) + 4}" text-anchor="end" class="ax">${Math.round(v * 10) / 10}</text>`; }
  g += `<text x="${p.l}" y="${H - 8}" class="ax">${esc(fds(pts[0].d))}</text>`;
  if (pts.length > 1) g += `<text x="${W_ - p.r}" y="${H - 8}" text-anchor="end" class="ax">${esc(fds(pts[pts.length - 1].d))}</text>`;
  const path = a => a.map((q, i) => (i ? 'L' : 'M') + X(q.d).toFixed(1) + ' ' + Y(q.v).toFixed(1)).join('');
  if (avg.length > 1) g += `<path d="${path(avg)}" class="avg"/>`; else if (!avg.length && pts.length > 1) g += `<path d="${path(pts)}" class="ln"/>`;
  g += pts.map(q => `<circle cx="${X(q.d).toFixed(1)}" cy="${Y(q.v).toFixed(1)}" r="${avg.length ? 3 : 4.5}" class="${avg.length ? 'dt2' : 'dt'}"/>`).join('');
  svg.innerHTML = g;
}
const ro = new ResizeObserver(() => { drawLine($('#r-chart'), chartR, []); drawLine($('#b-chart'), chartB.pts, chartB.avg); });

// ---------- routing & boot ------------------------------------------------------------------
// train is the first screen; session is the open session (or the first screen when none is open). Both live in #v-session.
const VIEWS = ['train', 'session', 'wod', 'exercises', 'history', 'records', 'body', 'settings', 'routine'];
const TAB = { session: 'train', wod: 'train', routine: 'train' };  // a WOD belongs to the session: its tab stays lit
function current() { const h = location.hash.slice(1).split('/')[0]; return VIEWS.includes(h) ? h : 'session'; }
function route() {
  if (location.hash === '#lift') history.replaceState(null, '', '#session');  // old bookmarks and home-screen links
  const v = current();
  $$('main > section').forEach(x => { x.hidden = x.id !== 'v-' + (v === 'train' ? 'session' : v); });
  $$('nav.tabs a').forEach(a => a.getAttribute('href') === '#' + (TAB[v] || v) ? a.setAttribute('aria-current', 'page') : a.removeAttribute('aria-current'));
  v === 'settings' ? $('#set-open').setAttribute('aria-current', 'page') : $('#set-open').removeAttribute('aria-current');
  if (v === 'session' || v === 'train') renderSession();
  if (v === 'exercises') renderExercises();
  if (v === 'routine') openRoutine();
  if (v === 'history') renderHistory();
  if (v === 'records') renderRecords();
  if (v === 'body') renderBody();
  scrollTo(0, location.hash === '#exercises' ? X.y : 0);
}
function refresh() {
  S.use = new Map(); for (const e of S.entries) S.use.set(e.exercise.id, (S.use.get(e.exercise.id) || 0) + 1);
  renderRecent(); renderSession(); renderLast(); renderWodRecent();
  if (curWod()) renderWodForm();
  const v = current();
  if (v === 'exercises') renderExercises();
  if (v === 'history') renderHistory();
  if (v === 'records') renderRecords();
  if (v === 'body' && MM.mode === 'muscles') renderMuscles();
}
function showGate(note = '') {
  dropCopy();
  $('#sync').hidden = $('#t-open').hidden = $('#set-open').hidden = true;
  $('#boot').hidden = true; $('#app').hidden = true; $('#agree').hidden = true; $('#gate').hidden = false;
  $('#signin').onclick = () => auth.login();
  $('#gate-note').textContent = note; $('#gate-note').hidden = !note;
  let gone = null;  // the account was deleted here a moment ago (ADR 0061)
  try { gone = sessionStorage.getItem('klift.gone'); sessionStorage.removeItem('klift.gone'); } catch { /* private mode */ }
  $('#gone').hidden = !gone; $('#gone-apple').hidden = gone !== 'apple';
}
/** Asks to agree to the privacy notice (ADR 0043). The API refuses to store anything for a new account before that. */
function showAgree(version) {
  const who = $('#ag-who'), health = $('#ag-health'), err = $('#ag-err');
  $('#sync').hidden = $('#t-open').hidden = $('#set-open').hidden = true;
  $('#boot').hidden = true; $('#app').hidden = true; $('#agree').hidden = false; scrollTo(0, 0);
  $('#ag-new').hidden = !(S.consent?.agreed == null && auth.withApple);
  $('#ag-leave').hidden = !(S.consent?.agreed == null && auth.canLeave);  // nothing is stored yet, so there is nothing to type DELETE for
  $('#ag-leave').onclick = () => auth.startLeaving().catch(x => { err.textContent = x.message; err.hidden = false; });
  $('#agree').oninput = () => { $('#ag-go').disabled = !(who.checked && health.checked); };
  $('#ag-no').onclick = async () => { await dropCopy(); auth.mode === 'oidc' ? auth.logout() : location.reload(); };
  $('#agree').onsubmit = async e => {
    e.preventDefault(); busy('#ag-go', true); err.hidden = true;
    try {
      await api('/consent', { method: 'PUT', body: { version, old_enough: who.checked, in_offered_country: who.checked, health_data: health.checked } });
      location.reload();
    } catch (x) { err.textContent = x.message; err.hidden = false; busy('#ag-go', false); }
  };
}

/** The copy is saved a moment after a change. If it misses the session or the lift that was open, wait for the
 *  fresh log: opening without them would close the session and drop the lift being typed. */
function knowsOpen(copy) {
  const d = LS.get('klift.draft', null);
  return (!S.cur || copy.sessions.some(s => s.id === S.cur)) && !(d?.open && d.id && !copy.entries.some(e => e.id === d.id));
}
async function boot() {
  let cfg;
  try { cfg = await (await fetch('/api/v1/config')).json(); } catch { $('#boot').textContent = 'Cannot reach the server. Check your connection and reload.'; return; }
  auth = await createAuth(cfg);
  let t;
  try { t = await auth.token(); } catch { $('#boot').textContent = 'Cannot reach the sign-in server. Check your connection and reload.'; return; }
  if (auth.mode === 'oidc' && !t) { showGate(auth.leaving ? 'You were signed out. Sign in and try again. Nothing was deleted.' : ''); return; }
  auth.withApple = !!t && withApple(t);
  if (auth.leaving) {
    const no = auth.whyNot(t);
    if (!no) { finishLeaving(); return; }
    toast(no);
  }
  uid = userOf(t);
  const copy = await readLog(uid), fresh = api('/bootstrap');
  if (copy && !copy.consent?.needed && !LS.get('klift.behind', false) && knowsOpen(copy)) {  // show the last saved log now; the fresh one replaces it when the database is awake
    ready = fresh.then(() => {}, () => { throw new Error("Your log isn't up to date, so nothing can be saved. Reload to try again."); });
    ready.catch(() => {});
    stale = true; takeLog(copy); start();
    const note = setTimeout(() => { $('#sync').textContent = 'Showing your saved log while it updates…'; $('#sync').hidden = false; }, 400);
    try { takeLog(await fresh); stale = false; $('#sync').hidden = true; if (S.consent?.needed) { showAgree(S.consent.version); return; } renderWodPicker(); if (E.open && L.ex) L.ex = S.exId.get(L.ex.id) || L.ex; refresh(); if (current() === 'body') renderBody(); if (current() === 'routine' && !drafts()[R?.key]) openRoutine(); keepCopy(); }
    catch (e) { if (uid) { $('#sync').textContent = `Couldn't update: ${e.message}. This is your last saved log. Reload to try again.`; $('#sync').hidden = false; if (current() === 'routine' && !R) location.hash = 'train'; } }
    finally { clearTimeout(note); }
    return;
  }
  // No copy yet. The database sleeps when idle and takes up to ~15 s to wake: say so instead of looking frozen.
  const slow = setTimeout(() => { $('#boot').textContent = 'Waking the database. The first load after a break takes up to 20 seconds…'; }, 2500);
  try { takeLog(await fresh); } catch (e) { $('#boot').textContent = 'Could not load your log: ' + e.message + '. Reload to try again.'; return; }
  finally { clearTimeout(slow); }
  if (S.consent?.needed) { showAgree(S.consent.version); return; }
  start(); keepCopy();
}
/** Whose log this is, from the access token (the API checks the token; this only labels the copy). */
function userOf(t) {
  return t ? claims(t).sub || null : 'dev';
}
function takeLog(b) {
  Object.assign(S, { consent: b.consent, ex: b.exercises, wods: b.wods, sessions: b.sessions, entries: b.entries, results: b.results, bw: b.bodyweight, runs: b.runs || [],
    bests: b.bests || {}, routines: b.routines || [], me: b.me, settings: b.settings, exId: new Map(b.exercises.map(e => [e.id, e])) });
  recCache.clear();
}
function start() {
  // reopen the session you had open, else today's unfinished one
  if (!ses(S.cur)) S.cur = unfinished()?.id ?? null;
  LS.set('klift.cur', S.cur);
  // Cognito's access tokens don't say the email address
  $('#who').textContent = S.me.email ? `Signed in as ${S.me.email}` : auth.mode !== 'oidc' ? 'No sign-in in this local copy' : auth.withApple ? 'Signed in with Apple' : 'Signed in with your email address';
  $('#signout').hidden = auth.mode !== 'oidc';
  $('#signout').onclick = async () => { await dropCopy(); auth.logout(); };
  $('#boot').hidden = true; $('#app').hidden = false; $('#set-open').hidden = false;
  restoreDraft();
  initLift(); initRoutines(); initWod(); initExercises(); initRecords(); initBody(); initRest();
  $('#h-q').oninput = renderHistory;
  initData();
  initImport();
  document.addEventListener('click', e => {
    const a = e.target.closest('[data-entry]'), b = e.target.closest('[data-result]'), c = e.target.closest('[data-ses]'), d = e.target.closest('[data-det]');
    if (a) { const x = S.entries.find(y => y.id === a.dataset.entry); if (x) editLift(x); return; }
    if (b) { const x = S.results.find(y => y.id === b.dataset.result); if (x) editResult(x); }
    if (c) resume(c.dataset.ses);
    if (d) { const x = S.entries.find(y => y.id === d.dataset.det), box = d.parentElement.querySelector('.det');
      if (x && box) toggleDetails(d, box, x.exercise.id, ses(x.session_id), x.id); }
  });
  renderLiftForm(); refresh();
  // "/" jumps to the search field on screen, as on most sites with a keyboard
  addEventListener('keydown', e => {
    if (e.key !== '/' || e.metaKey || e.ctrlKey || e.altKey || e.target.closest?.('input,textarea,select,[contenteditable]')) return;
    const f = [...$$('.search input')].find(x => x.offsetParent !== null);
    if (f) { e.preventDefault(); f.focus(); f.select(); }
  });
  // a tab always opens at its top, also when it is already open
  $('nav.tabs').onclick = e => { const a = e.target.closest('a'); if (a) { X.y = 0; if (a.getAttribute('href') === location.hash) scrollTo(0, 0); } };
  addEventListener('hashchange', route); route();
  document.addEventListener('visibilitychange', () => { if (document.hidden && saving) writeCopy(); });  // phone locked right after a save
  dark.addEventListener('change', () => { if (current() === 'body') renderBody(); });
  // iPhone moves the visible part of the page when the keyboard opens: keep the bar inside it
  const vv = window.visualViewport, root = document.documentElement;
  const pin = () => { root.style.setProperty('--vvt', Math.max(0, Math.round(vv.offsetTop)) + 'px'); root.classList.toggle('short', vv.height < 520); root.classList.toggle('cut', vv.pageTop > 0); };
  if (vv) {
    pin(); vv.addEventListener('scroll', pin); addEventListener('scroll', pin, { passive: true });
    vv.addEventListener('resize', () => { pin(); if (document.activeElement?.closest?.('#l-sets')) requestAnimationFrame(showRow); });
  }
  ro.observe($('#r-chart')); ro.observe($('#b-chart'));
}
boot();
