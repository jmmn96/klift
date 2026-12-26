// New records (ADR 0022): what counts as one, the screen that shows it, and the image to share.
import { barHtml, PLATES } from './plates.js';

const kg = n => String(Math.round(n * 100) / 100);
const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));

/** Heaviest of these rep maxes with at least `reps` reps; the first date wins a tie. */
export const rmBest = (rms, reps) => rms.filter(m => m.reps >= reps)
  .reduce((b, m) => (!b || m.weight_kg > b.weight_kg || (m.weight_kg === b.weight_kg && m.performed_on < b.performed_on) ? m : b), null);

/** The best record in these sets against `bests` (everything logged before them), or null.
 *  A working set is a record when it is heavier than every earlier working set of at least as many reps.
 *  With nothing earlier to beat there is no record. Unweighted lifts compare reps. */
export function newRecord(sets, bests) {
  if (!bests) return null;
  const work = sets.filter(s => !s.is_warmup), rms = bests.rep_maxes || [];
  for (const s of work.filter(x => x.weight_kg > 0).sort((a, b) => b.weight_kg - a.weight_kg || b.reps - a.reps)) {
    const old = rmBest(rms, s.reps);
    if (old && s.weight_kg > old.weight_kg) return { set: s, old };
  }
  const reps = Math.max(0, ...work.filter(x => !(x.weight_kg > 0)).map(x => x.reps));
  if (!rms.length && bests.best_reps_bodyweight && reps > bests.best_reps_bodyweight) return { reps, oldReps: bests.best_reps_bodyweight };
  return null;
}

/** Add saved sets to `bests`, so the next lift is compared with them too. */
export function addToBests(bests, sets, day) {
  const b = { rep_maxes: [...(bests?.rep_maxes || [])], best_reps_bodyweight: bests?.best_reps_bodyweight ?? null };
  for (const s of sets) {
    if (s.is_warmup) continue;
    if (!(s.weight_kg > 0)) { b.best_reps_bodyweight = Math.max(b.best_reps_bodyweight || 0, s.reps); continue; }
    const i = b.rep_maxes.findIndex(m => m.reps === s.reps), m = { reps: s.reps, weight_kg: s.weight_kg, performed_on: day, rpe: s.rpe ?? null };
    if (i < 0) b.rep_maxes.push(m);
    else if (s.weight_kg > b.rep_maxes[i].weight_kg || (s.weight_kg === b.rep_maxes[i].weight_kg && day < b.rep_maxes[i].performed_on)) b.rep_maxes[i] = m;
  }
  b.rep_maxes.sort((x, y) => x.reps - y.reps);
  return b;
}

// ---- the screen: c = { title, big, unit, gain, old, when, day, plates: [..] | null } ----------------------
export function showRecord(c, { onShare }) {
  const d = document.querySelector('#rec');
  d.querySelector('#rec-in').innerHTML = `<p class="mute">New record · ${esc(c.when)}</p><h2 id="rec-h">${esc(c.title)}</h2>` +
    (c.plates ? `<div class="bar" aria-hidden="true">${barHtml(c.plates, 0)}</div>` : '') +
    `<span class="huge">${esc(c.big)}${c.unit ? `<small>${esc(c.unit)}</small>` : ''}</span>` +
    `${c.gain ? `<span class="gain">${esc(c.gain)}</span>` : ''}<p class="mute">${esc(c.old)}</p>`;
  d.querySelector('#rec-done').onclick = () => d.close();
  d.querySelector('#rec-share').onclick = () => onShare(c);
  d.onclick = e => { if (e.target === d) d.close(); };  // a tap outside
  if (!d.open) d.showModal();
}

// ---- the image: drawn here, on the device. It holds only what the screen shows -----------------------
function plateLook(p) {  // the CSS is the one source for plate colours and sizes
  const i = document.createElement('i'); i.className = 'p' + String(p).replace('.', '-'); document.body.append(i);
  const s = getComputedStyle(i), v = k => s.getPropertyValue(k).trim(), out = { c: v('--c'), h: parseFloat(v('--h')) / 100, w: parseFloat(v('--w')) };
  i.remove(); return out;
}
export async function recordImage(c) {
  const W = 1080, H = 1350, cv = document.createElement('canvas'), g = cv.getContext('2d'), NUM = '"Barlow Condensed","Arial Narrow",sans-serif';
  cv.width = W; cv.height = H;
  try { await document.fonts.load('600 100px "Barlow Condensed"'); } catch { /* the fallback font is fine */ }
  const text = (t, y, font, color, max = W - 140) => { g.font = font; g.fillStyle = color; g.textAlign = 'center'; g.fillText(t, W / 2, y, max); };
  const box = (x, y, w, h, r, color) => { g.fillStyle = color; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };
  g.fillStyle = '#15171b'; g.fillRect(0, 0, W, H);
  text('New record', 150, '500 40px system-ui,sans-serif', '#b4bac4');
  text(c.title, 235, '600 72px system-ui,sans-serif', '#fff');
  let y = 660;
  if (c.plates) {
    const look = Object.fromEntries(PLATES.map(p => [p, plateLook(p)])), full = 330, cy = 480, k = 2;
    const side = c.plates.reduce((a, p) => a + look[p].w * k + 6, 0), fit = Math.min(1, 300 / Math.max(side, 1));
    box(90, cy - 11, W - 180, 22, 6, '#b4bac2');
    for (const dir of [-1, 1]) {
      let x = W / 2 + dir * 150; box(dir < 0 ? x - 18 : x, cy - 38, 18, 76, 5, '#b8bdc5'); x += dir * 24;
      for (const p of c.plates) {
        const w = look[p].w * k * fit, h = full * look[p].h;
        box(dir < 0 ? x - w : x, cy - h / 2, w, h, 9, look[p].c); x += dir * (w + 6 * fit);
      }
    }
    y = 930;
  }
  g.font = `600 300px ${NUM}`; const bw = g.measureText(c.big).width; g.font = `600 110px ${NUM}`; const uw = c.unit ? g.measureText(c.unit).width + 24 : 0;
  const x0 = (W - bw - uw) / 2; g.textAlign = 'left'; g.fillStyle = '#fff'; g.font = `600 300px ${NUM}`; g.fillText(c.big, x0, y);
  if (c.unit) { g.fillStyle = '#b4bac4'; g.font = `600 110px ${NUM}`; g.fillText(c.unit, x0 + bw + 24, y); }
  if (c.gain) { g.font = `600 72px ${NUM}`; const w = g.measureText(c.gain).width + 80; box((W - w) / 2, y + 50, w, 104, 52, '#fff'); text(c.gain, y + 127, `600 72px ${NUM}`, '#15171b'); }
  text(c.old, y + 225, '400 38px system-ui,sans-serif', '#b4bac4');
  text('Klift', H - 110, `600 64px ${NUM}`, '#fff');
  text(c.day || c.when, H - 60, '400 32px system-ui,sans-serif', '#9aa3b0');
  return new Promise((ok, no) => cv.toBlob(b => (b ? ok(b) : no(new Error('Could not draw the image'))), 'image/png'));
}
