// Lifts that Klift draws itself: a lifter seen from the side, built from joints and moved between key positions (ADR 0027).
// The key positions at the end are the lift; everything above them only turns a position into a picture.
// The owner checked every position by eye. Do not change one without showing it again.
// Units are centimetres, y is up, the lifter looks to the right.
export const D = Math.PI / 180, INK = '#1c2027', SKIN = '#e7e9ee', SUIT = '#8a94a6', SHOE = '#5a6372', FAR = '#c5cad3';
export const LEN = { shin: 43, thigh: 43, torso: 50, arm: 57, ankle: 9 };  // arm: shorter than in real life because the wide grip points it away from us
export const add = (p, a, l) => [p[0] + Math.cos(a * D) * l, p[1] + Math.sin(a * D) * l];
export const n1 = v => Math.round(v * 10) / 10;
// smooth closed line through points
const loop = P => { let d = `M${n1(P[0][0])} ${n1(-P[0][1])}`; const n = P.length; for (let i = 0; i < n; i++) { const a = P[(i + n - 1) % n], b = P[i], c = P[(i + 1) % n], e = P[(i + 2) % n], k = 6; d += `C${n1(b[0] + (c[0] - a[0]) / k)} ${n1(-(b[1] + (c[1] - a[1]) / k))} ${n1(c[0] - (e[0] - b[0]) / k)} ${n1(-(c[1] - (e[1] - b[1]) / k))} ${n1(c[0])} ${n1(-c[1])}`; } return d + 'Z'; };
// a limb from p to q: half widths along it, on the front and on the back of the body
export const limb = (p, q, front, back, s = 1) => { const L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, u = [(q[0] - p[0]) / L, (q[1] - p[1]) / L], f = [-u[1] * s, u[0] * s], at = (t, o) => [p[0] + u[0] * L * t + f[0] * o, p[1] + u[1] * L * t + f[1] * o]; return loop([...front.map(([t, o]) => at(t, o)), ...back.slice().reverse().map(([t, o]) => at(t, -o))]); };
const line = (p, q, t1, o1, t2, o2, t3, o3, s = 1) => { const L = Math.hypot(q[0] - p[0], q[1] - p[1]) || 1, u = [(q[0] - p[0]) / L, (q[1] - p[1]) / L], f = [-u[1] * s, u[0] * s], at = (t, o) => [n1(p[0] + u[0] * L * t + f[0] * o), n1(-(p[1] + u[1] * L * t + f[1] * o))]; return `M${at(t1, o1)}Q${at(t2, o2)} ${at(t3, o3)}`; };
export const place = (P, o, a) => P.map(([x, y]) => [o[0] + x * Math.cos(a * D) - y * Math.sin(a * D), o[1] + x * Math.sin(a * D) + y * Math.cos(a * D)]);

// knee between hip and ankle, always bending forwards
export const kneeOf = (hip, ank, th, sh) => { const dx = ank[0] - hip[0], dy = ank[1] - hip[1], d = Math.min(Math.hypot(dx, dy), th + sh - .01), a = (th * th - sh * sh + d * d) / (2 * d), h = Math.sqrt(Math.max(0, th * th - a * a)), L = Math.hypot(dx, dy), u = [dx / L, dy / L]; return [hip[0] + u[0] * a - u[1] * h, hip[1] + u[1] * a + u[0] * h]; };
export const footAt = (x, heel, up) => { const ball = [13 + x, 2 + up]; return { ball, heel, ank: place([[-13, LEN.ankle - 2]], ball, -heel)[0] }; };
// the free arm, behind the body. ox, oy: the hand from the shoulder. ex, ey: the elbow, when it must be in one exact place
const offArm = (sho, hand, side) => { const d = Math.hypot(hand[0] - sho[0], hand[1] - sho[1]) || 1, u = [(hand[0] - sho[0]) / d, (hand[1] - sho[1]) / d], o = Math.sqrt(Math.max(0, 30 * 30 - Math.min(d, 60) ** 2 / 4)) * side; return { hand, elb: [(sho[0] + hand[0]) / 2 + u[1] * o, (sho[1] + hand[1]) / 2 - u[0] * o] }; };
/** Joints from a pose. Legs: shin/thigh angles (both legs together), or hip [x,y] with a foot x, heel and lift for each leg.
 *  torso, shin, thigh: degrees from horizontal. short: thigh seen shorter, knees out. arm: length seen from the side, wide grip = shorter.
 *  shrug: cm the shoulders rise. rack 0..1: elbow at the angle elbow and elen cm from the shoulder, instead of on a straight or folded arm. */
export function joints(p) {
  const arm = p.arm || LEN.arm, near = footAt(p.nx || 0, p.heel, p.nup || 0); let hip, far = null;
  if (p.hx !== undefined) { hip = [p.hx, p.hy]; near.knee = kneeOf(hip, near.ank, LEN.thigh * p.short, LEN.shin); far = footAt(p.fx || 0, p.fheel ?? p.heel, p.fup || 0); far.knee = kneeOf(hip, far.ank, LEN.thigh * p.short * (p.fs || 1), LEN.shin * (p.fs || 1)); }
  else { near.knee = add(near.ank, p.shin, LEN.shin); hip = add(near.knee, p.thigh, LEN.thigh * p.short); }
  const top = add(hip, p.torso, LEN.torso * (p.tl || 1)), sho = add(top, p.torso + 4, p.shrug || 0);
  let bar = p.bar ? p.bar.slice() : [sho[0] + 7.5, sho[1] + 5.6]; const d = Math.hypot(bar[0] - sho[0], bar[1] - sho[1]);
  const over = Math.max(0, d - arm); if (over) bar = [sho[0] + (bar[0] - sho[0]) * arm / d, sho[1] + (bar[1] - sho[1]) * arm / d];
  const m = [(sho[0] + bar[0]) / 2, (sho[1] + bar[1]) / 2], h = Math.min(d, arm) / 2, off = Math.min(13, Math.sqrt(Math.max(0, (arm / 2) ** 2 - h * h)));
  const u = d ? [(bar[0] - sho[0]) / d, (bar[1] - sho[1]) / d] : [0, -1]; let elb = [m[0] + u[1] * off * (p.side ?? 1), m[1] - u[0] * off * (p.side ?? 1)];
  if (p.rack) { const r = add(sho, p.elbow ?? -8, p.elen || 28); elb = [elb[0] + (r[0] - elb[0]) * p.rack, elb[1] + (r[1] - elb[1]) * p.rack]; }
  const hand = p.gx === undefined ? bar : [sho[0] + p.gx, sho[1] + p.gy];  // hands on handles instead of on the bar
  return { ball: near.ball, ank: near.ank, knee: near.knee, near, far, hip, top, sho, elb, hand, bar, over, d, off: p.ox === undefined ? null : p.ex === undefined ? offArm(sho, [sho[0] + p.ox, sho[1] + p.oy], p.os ?? 1) : { hand: [sho[0] + p.ox, sho[1] + p.oy], elb: [sho[0] + p.ex, sho[1] + p.ey] } };
}
const HEAD = [[-8.6, 3], [-7.2, 9], [-1.5, 12.2], [5, 11], [8.2, 6.4], [8.4, 2.4], [10.2, -1], [8.4, -2.6], [8.4, -6], [6.2, -9.6], [1, -9], [-3.4, -7.4], [-7.4, -3]];
// parts that overlap get one outline together
export const part = (ds, fill) => ds.map(d => `<path d="${d}" fill="${fill}" stroke="${INK}" stroke-width="3.4" stroke-linejoin="round"/>`).join('') + ds.map(d => `<path d="${d}" fill="${fill}"/>`).join('');
/** The picture of one position, as SVG. kit (gym.js): the exercise is not a lift with a bar. Then it finds the joints itself, and
 *  back, mid and front draw what belongs to it: behind the body, between the body and the near arm, and in front. */
export function draw(p, kit) {
  const j = (kit ? kit.joints : joints)(p), { hip, top, sho, elb, hand, bar } = j, chest = add(top, p.torso, (p.shrug || 0) * .75);
  const ink = (ds, w = 1.5) => `<path d="${ds.join('')}" fill="none" stroke="${INK}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const neckTop = add(top, p.torso * .5 + (90 - p.head) * .5 - 6, 12.5), hc = p.lie ? place([[2.8, 8]], neckTop, -p.head)[0] : [neckTop[0] + 2.8, neckTop[1] + 8];
  // the shoe bends at the ball of the foot: the toes stay on the floor
  const shoeOf = f => [[-19.5, -2], [-20, 1.5], [-18.5, 7.5], [-14, 9.5], [-8, 8.5], [-2, 4.8], [4, 3], [8.4, 1], [8.2, -1.8], [-3, -2]].map(q => place([q], f.ball, f.free || q[0] < 0 ? -f.heel : f.heel > 60 ? -Math.min(f.heel, (f.heel - 60) * 3) : 0)[0]);  // off the floor the toes turn too
  const torsoF = [[-.06, 7], [.12, 9.4], [.35, 8.4], [.6, 10.2], [.82, 11], [1, 7.5], [1.06, 2]], torsoB = [[-.06, 7], [.12, 10], [.35, 8], [.6, 9.4], [.82, 10.2], [1, 7], [1.06, 2]];
  const thighF = [[-.1, 5], [.06, 9.5], [.3, 10.4], [.62, 8.8], [.9, 6.6], [1.04, 4.4]], thighB = [[-.12, 6], [-.02, 11.5], [.16, 11.4], [.42, 8.4], [.75, 6.2], [1.02, 4.4]];
  const shinF = [[-.08, 3.6], [.04, 6.2], [.3, 5.2], [.7, 3.8], [1, 3.6]], shinB = [[-.08, 3.8], [.06, 5.2], [.26, 7.6], [.5, 6.6], [.8, 3.9], [1, 3.8]];
  const up = [[-.12, 3.6], [.02, 6.8], [.25, 6.9], [.6, 5.5], [1.02, 4.4]], fo = [[-.08, 3.4], [.1, 5], [.35, 4.9], [.75, 3.6], [1, 3]];
  const cut = (F, t) => { const r = F.filter(q => q[0] < t), i = F.findIndex(q => q[0] >= t), a = F[i - 1], b = F[i]; return [...r, [t, a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0])]]; };
  const disc = `<g><circle cx="${n1(bar[0])}" cy="${n1(-bar[1])}" r="${p.plate || 21.3}" fill="#d7261e" fill-opacity=".2" stroke="#d7261e" stroke-width="2.4"/><circle cx="${n1(bar[0])}" cy="${n1(-bar[1])}" r="7" fill="none" stroke="#d7261e" stroke-width="1.6"/><circle cx="${n1(bar[0])}" cy="${n1(-bar[1])}" r="3" fill="#dfe3e8" stroke="${INK}" stroke-width="1.2"/></g>`;
  // what is in the hand. tool 1: a dumbbell, tool 2: a kettlebell, turned to the angle ang. A dumbbell seen from its end is round (ang 999)
  const RED = `fill="#d7261e" stroke="${INK}" stroke-width="1.6"`, held = (a, c) => `<g transform="translate(${n1(bar[0])} ${n1(-bar[1])}) rotate(${n1(a)})">${c}</g>`;
  const dumbbell = () => p.ang > 900 ? held(0, `<circle r="8.5" ${RED}/><circle r="3" fill="#dfe3e8" stroke="${INK}" stroke-width="1.2"/>`)
    : held(-p.ang, `<rect x="-9" y="-2" width="18" height="4" fill="#b9c0ca" stroke="${INK}" stroke-width="1.2"/><rect x="-17" y="-8" width="9" height="16" rx="2.5" ${RED}/><rect x="8" y="-8" width="9" height="16" rx="2.5" ${RED}/>`);
  const kettlebell = () => held(-p.ang - 90, `<path d="M-5.5 8Q-8 -2.5 0 -2.5Q8 -2.5 5.5 8" fill="none" stroke="${INK}" stroke-width="5.6"/><path d="M-5.5 8Q-8 -2.5 0 -2.5Q8 -2.5 5.5 8" fill="none" stroke="#b9c0ca" stroke-width="3"/><circle cy="15.5" r="10.5" ${RED}/>`);
  const plate = kit ? '' : !p.tool ? disc : p.tool === 1 ? dumbbell() : kettlebell();
  const legOf = (f, skin, shoe) => part([limb(f.knee, f.ank, shinF, shinB)], skin) + part([loop(shoeOf(f))], shoe)
    + part([limb(hip, f.knee, thighF, thighB)], skin) + ink([line(f.knee, f.ank, .12, -3, .3, -4.4, .52, -2.6), line(hip, f.knee, .66, 2.5, .8, 4.4, .92, 2.6)]);
  const apart = j.far && Math.hypot(j.far.ank[0] - j.near.ank[0], j.far.ank[1] - j.near.ank[1]) > .4;
  const behind = apart ? legOf(j.far, FAR, '#474f5c') + part([limb(hip, j.far.knee, cut(thighF, .56), cut(thighB, .56))], '#6f7888') : '';
  const wood = (x, top, w, h, fill = '#2f353f') => `<rect x="${n1(x)}" y="${n1(-top)}" width="${n1(w)}" height="${n1(h)}" rx="2" fill="${fill}" stroke="#59616e" stroke-width="1.5"/>`;
  // block: under the plates, on legs when it is high. pin: holds the bar up from a post. deck: the lifter stands on it
  const blocks = !p.block ? '' : p.block < 60 ? wood(p.blockx - 27, p.block, 54, p.block) : wood(p.blockx - 24, p.block - 9, 7, p.block - 9) + wood(p.blockx + 17, p.block - 9, 7, p.block - 9) + wood(p.blockx - 27, p.block, 54, 9);
  const post = p.pin ? wood(p.pinx + 16, p.pin + 16, 7, p.pin + 16) + wood(p.pinx - 5, p.pin - 2.5, 24, 4) : '';
  const deck = p.deck ? [wood(-26, p.deck, 66, p.deck, '#566070') + `<g transform="translate(0 ${n1(-p.deck)})">`, '</g>'] : ['', ''];
  const bench = p.bench ? wood(p.benchx - 40, p.bench - 7, 6, p.bench - 7) + wood(p.benchx - 10, p.bench - 7, 6, p.bench - 7) + wood(p.benchx - 44, p.bench, 44, 7, '#566070') : '';
  // hex: the frame of a trap bar. handles: from the yoke of a safety bar to the hands. inside: the near leg is in front of the arms
  const steel = (d, w) => `<path d="${d}" fill="none" stroke="${INK}" stroke-width="${w + 2.4}" stroke-linecap="round" stroke-linejoin="round"/><path d="${d}" fill="none" stroke="#b9c0ca" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
  const hex = p.hex ? steel(`M${n1(bar[0] - 37)} ${n1(-bar[1])}h74`, 2.6) : '', handles = p.gx === undefined ? '' : steel(`M${n1(bar[0])} ${n1(-bar[1])}Q${n1(sho[0] + 5)} ${n1(-sho[1] - 12)} ${n1(hand[0])} ${n1(-hand[1])}`, 2.6);
  const front = p.inside ? legOf(j.near, SKIN, SHOE) + part([limb(hip, j.near.knee, cut(thighF, .56), cut(thighB, .56))], SUIT) : '';
  const free = j.off ? part([limb(j.off.elb, j.off.hand, fo, fo), limb(sho, j.off.elb, up, up)], FAR) : '';
  // walk: marks on the floor that move past
  const marks = p.walk === undefined ? '' : [-2, -1, 0, 1, 2, 3].map(i => { const x = i * 46 - ((p.walk % 46) + 46) % 46; return x < -62 || x > 62 ? '' : `<path d="M${n1(x)} 3.5h16" stroke="#59616e" stroke-width="2"/>`; }).join('');
  const more = where => kit && kit[where] ? kit[where](j, p) : '', palm = (h, fill) => !kit ? '' : part([p.hd === undefined ? limb(add(h, 90, 3.4), add(h, -90, 3.4), [[0, 2.6], [.5, 4.4], [1, 2.6]], [[0, 2.6], [.5, 4.4], [1, 2.6]]) : limb(add(h, p.hd, -2), add(h, p.hd, 9), [[0, 2.6], [.5, 3], [1, 1.6]], [[0, 2.6], [.5, 2.6], [1, 1.4]])], fill);
  return deck[0] + marks + blocks + post + bench + more('back') + (j.off ? palm(j.off.hand, FAR) : '') + free + behind + part([limb(sho, neckTop, [[-.2, 5.5], [.5, 5.4], [1.3, 5.2]], [[-.1, 6.6], [.35, 6], [1.3, 5]], -1), loop(place(HEAD, hc, -p.head))], SKIN)
    + legOf(j.near, SKIN, SHOE)
    + part([limb(hip, chest, torsoF, torsoB, -1), limb(hip, j.near.knee, cut(thighF, .56), cut(thighB, .56))], SUIT)
    + ink([line(hip, sho, .02, 6.5, -.02, 2, .06, -3, -1), line(hip, sho, .5, -3, .62, -5.5, .78, -5, -1)], 1.3)
    + handles + more('mid') + palm(hand, SKIN) + part([limb(elb, hand, fo, fo), limb(sho, elb, up, up)], SKIN) + ink([line(sho, elb, .34, -4, .42, -.5, .36, 3.4), line(sho, elb, .55, 1.4, .72, 2, .9, .6)], 1.3)
    + front + hex + plate + more('front') + deck[1];
}

// ---- the snatch -----------------------------------------------------------------------------------------------
const SNATCH = [
  { name: 'Floor', at: 0, hold: .55, heel: 0, shin: 69, thigh: 171, short: 1, torso: 27.6, bar: [10.5, 22.5], head: -4, side: 1 },
  { name: 'Knee', at: .8, heel: 0, shin: 87, thigh: 133, short: 1, torso: 30, bar: [9.6, 51.4], head: 2, side: 1 },
  { name: 'Hip', at: 1.2, heel: 0, shin: 68, thigh: 117, short: 1, torso: 84, bar: [8.6, 79.9], head: 2, side: 1 },
  { name: 'Extension', at: 1.4, heel: 34, shin: 84, thigh: 97, short: 1, torso: 97, bar: [8.2, 104], head: 0, side: .8, shrug: 9 },
  { name: '', at: 1.63, heel: 4, shin: 64, thigh: 128, short: .96, torso: 82, bar: [12, 125], head: 2, side: -1, shrug: 4 },
  { name: 'Catch', at: 1.93, hold: .7, heel: 0, shin: 58, thigh: 200, short: .88, torso: 67, bar: [5.8, 135.4], head: 4, side: 0 },
  { name: '', at: 2.47, heel: 0, shin: 68, thigh: 150, short: .94, torso: 61.5, bar: [6, 169.7], head: 2, side: 0 },
  { name: 'Stand', at: 3, hold: .9, heel: 0, shin: 88, thigh: 91, short: 1, torso: 88, bar: [6, 201.8], head: 0, side: 0 },
];
const rnd = v => Math.round(v * 100) / 100;
// a pull with straight arms: from the shin angle, the bar and where the shoulder is, find the thigh and the torso
const pull = (name, at, shin, bar, sx, arm, more = {}) => {
  const short = more.short || 1, ank = [0, LEN.ankle], knee = add(ank, shin, LEN.shin), sho = [sx, bar[1] + Math.sqrt(arm * arm - (sx - bar[0]) ** 2)];
  const th = LEN.thigh * short, D2 = Math.hypot(sho[0] - knee[0], sho[1] - knee[1]), dir = Math.atan2(sho[1] - knee[1], sho[0] - knee[0]) / D;
  const thigh = dir + Math.acos((th * th + D2 * D2 - LEN.torso ** 2) / (2 * th * D2)) / D, hip = add(knee, thigh, th);
  return { name, at, heel: 0, shin, thigh: rnd(thigh), short, torso: rnd(Math.atan2(sho[1] - hip[1], sho[0] - hip[0]) / D), bar, head: 0, side: 1, arm, ...more };
};
const CLEAN = [
  pull('Floor', 0, 67, [11.4, 22.5], 15.5, 62, { hold: .55, head: -4 }),
  pull('Knee', .8, 87, [10, 53], 15, 62, { head: 2 }),
  { name: 'Hip', at: 1.2, heel: 0, shin: 68, thigh: 117, short: 1, torso: 85, bar: [13, 76], head: 2, side: 1, arm: 62 },
  { name: 'Extension', at: 1.4, heel: 34, shin: 84, thigh: 97, short: 1, torso: 97, bar: [10.5, 98.6], head: 0, side: .8, shrug: 9, arm: 62 },
  { name: '', at: 1.6, heel: 4, shin: 64, thigh: 140, short: .96, torso: 82, bar: [11, 106.5], head: 2, side: -1, shrug: 4, rack: 0, arm: 62 },
  { name: 'Catch', at: 1.88, hold: .7, heel: 0, shin: 57, thigh: 200, short: .88, torso: 74, head: 2, side: 0, rack: 1, elbow: -4, arm: 62 },
  { name: '', at: 2.45, heel: 0, shin: 68, thigh: 150, short: .94, torso: 67.5, head: 2, side: 0, rack: 1, elbow: -5, arm: 62 },
  { name: 'Stand', at: 3, hold: .9, heel: 0, shin: 88, thigh: 91, short: 1, torso: 90, head: 0, side: 0, rack: 1, elbow: -14, arm: 62 },
];
const J = o => ({ heel: 0, fheel: o.heel || 0, nx: 0, fx: 0, nup: 0, fup: 0, short: 1, torso: 90, head: 0, side: 0, rack: 0, elbow: -14, shrug: 0, arm: 62, ...o });
const JERK = [
  J({ name: 'Rack', at: 0, hold: .6, hx: 1, hy: 94.6, rack: 1 }),
  J({ name: 'Dip', at: .55, hx: .5, hy: 82, rack: 1 }),
  J({ name: 'Drive', at: .85, hx: 4, hy: 101, heel: 32, fheel: 32, shrug: 6, bar: [11, 172], rack: .85, elbow: -28, head: -7, side: 1 }),
  J({ name: '', at: 1, hx: 1, hy: 92, nx: -30, fx: 20, heel: 42, fheel: 6, nup: 3, fup: 4, bar: [7, 185], rack: .25, elbow: 20, head: -2, side: 1, torso: 90, shrug: 3 }),
  J({ name: 'Split', at: 1.18, hold: .8, hx: -2, hy: 77, nx: -66, fx: 32, heel: 50, fheel: 0, bar: [-.5, 191.8], torso: 89, shrug: 3, head: 3 }),
  J({ name: '', at: 1.55, hx: -6, hy: 81, nx: -66, fx: 18, heel: 50, fheel: 4, fup: 6, bar: [-4.6, 195.8], torso: 89, shrug: 3, head: 3 }),
  J({ name: '', at: 1.85, hx: -9, hy: 84, nx: -66, fx: 3, heel: 52, fheel: 0, bar: [-7.6, 198.8], torso: 89, shrug: 3, head: 2 }),
  J({ name: '', at: 2.2, hx: -1, hy: 90, nx: -30, fx: 3, heel: 34, fheel: 0, nup: 7, bar: [.4, 204.8], torso: 89, shrug: 3, head: 1 }),
  J({ name: 'Stand', at: 2.55, hold: .9, hx: 4, hy: 94.6, nx: 3, fx: 3, bar: [5.4, 209.4], torso: 89, shrug: 3 }),
];
const DEAD = [
  pull('Floor', 0, 75, [10.2, 22.5], 12.5, 62.5, { hold: .6, short: .95, head: -4 }),
  pull('Knee', .8, 88, [9.6, 54], 14.5, 62.5, { head: -2 }),
  { name: 'Lockout', at: 1.5, hold: .9, heel: 0, shin: 89, thigh: 91, short: 1, torso: 91, bar: [11.5, 83.4], head: 0, side: 1, arm: 62.5 },
  pull('', 2.4, 88, [9.6, 54], 14.5, 62.5, { head: -2 }),
  pull('', 3.3, 75, [10.2, 22.5], 12.5, 62.5, { hold: .05, short: .95, head: -4 }),
];
// ---- hang and power versions: the same lifts with another start or another catch ----
const tall = (bar, arm) => ({ name: 'Start', heel: 0, shin: 89, thigh: 91, short: 1, torso: 90, bar, head: 0, side: 1, arm });
// from: where the bar starts. Each start is the hang position and the seconds from there to the hip
const HANG = {
  snatch: { tall: tall([9.5, 88.8], 57), above: [pull('Above knee', 0, 82, [11.5, 63], 15, 57, { head: 2 }), .34], knee: [SNATCH[1], .4], below: [pull('Below knee', 0, 80, [12.2, 41], 14.5, 57, { head: 1 }), .5] },
  clean: { tall: tall([11.5, 83.9], 62), above: [pull('Above knee', 0, 82, [12, 63], 15, 62, { head: 2 }), .34], knee: [CLEAN[1], .4], below: [pull('Below knee', 0, 77, [14, 41], 15, 62, { head: 1 }), .5] },
};
// power: pulled higher and caught with the thighs well above parallel. [on the way, catch]
const POWER = {
  snatch: [{ ...SNATCH[4], shin: 72, thigh: 115, short: 1, torso: 84, bar: [12, 140] }, { ...SNATCH[5], shin: 66, thigh: 140, short: .96, torso: 74, bar: [5.4, 179.3], head: 2 }],
  clean: [{ ...CLEAN[4], shin: 72, thigh: 118, short: 1, torso: 84, bar: [12.5, 119] }, { ...CLEAN[5], shin: 66, thigh: 140, short: .96, torso: 74, elbow: -8 }],
};
function version(kind, from, power) {
  const K = kind === 'snatch' ? SNATCH : CLEAN, H = HANG[kind], [floor, knee, hip, ext, way, bottom, rise, stand] = K, keys = [];
  let at = 0; const put = (k, dt, hold) => keys.push({ ...k, at: at += dt, hold });
  if (from === 'floor') { put(floor, 0, .55); put(knee, .8); put(hip, .4); }
  else if (from === 'pause') { put(floor, 0, .55); put({ ...knee, name: 'Pause at knee' }, .8, 1.5); put(hip, .4); }
  else if (from.startsWith('block')) { const [k, dt] = H[from.slice(5)]; put({ ...k, name: 'On the blocks' }, 0, .55); put(hip, dt); }
  else if (from === 'high') { put(H.tall, 0, .5); put({ ...hip, name: 'High hang' }, .45, .3); }
  else { const [k, dt] = H[from]; put(H.tall, 0, .5); put({ ...k, name: { above: 'Above knee', knee: 'Knee', below: 'Below knee' }[from] }, .75, .3); put(hip, dt); }
  put(ext, .2);
  if (power) { put(POWER[kind][0], .24); put(POWER[kind][1], .26, .6); put(stand, .6, .9); }
  else { put(way, way.at - ext.at); put(bottom, bottom.at - way.at, .7); put(rise, rise.at - bottom.at); put(stand, stand.at - rise.at, .9); }
  // the plates stand on the blocks: 22.5 cm from the middle of the bar to the edge of a plate
  return from.startsWith('block') ? keys.map(k => ({ ...k, block: keys[0].bar[1] - 22.5, blockx: keys[0].bar[0] })) : keys;
}
// ---- pulls: the first half of the lift, and the bar goes down again ----
const steps = list => { let at = 0; return list.map(([k, dt, hold]) => ({ ...k, at: at += dt, hold })); };
function pulling(kind, how) {
  const [floor, knee, hip, ext] = kind === 'snatch' ? SNATCH : CLEAN, H = HANG[kind], end = { ...H.tall, name: 'Stand' }, above = { ...H.above[0], name: '' }, by = { ...knee, name: '' }, down = { ...floor, name: '' };
  if (how === 'deadlift') return steps([[floor, 0, .55], [knee, .9], [above, .3], [end, .6, .8], [above, .7], [by, .3], [down, .9, .05]]);
  // high pull: the elbows go up and out, so from the side the upper arm looks short
  const arm = { elbow: 10, elen: 12, rack: 0 }, high = { ...ext, ...arm, name: 'High pull', heel: 26, torso: 95, bar: kind === 'snatch' ? [11, 130] : [11.5, 126], rack: 1, side: 0, shrug: 6 };
  const top = how === 'high' ? [[ext, .2], [high, .24, .12], [end, .45, .15]] : [[ext, .22, .14], [end, .35, .15]];
  return steps([[floor, 0, .55], [knee, .8], [hip, .4], ...top, [above, .6], [by, .3], [down, .8, .05]]).map(k => ({ ...arm, ...k }));
}
// ---- from the shoulders without a split. feet: cm the feet leave the floor ----
const OVER = J({ name: 'Stand', hx: 1, hy: 94.6, bar: [2.4, 209.4], torso: 89, shrug: 3 });
const PRESS = steps([[JERK[0], 0, .6], [JERK[1], .55], [JERK[2], .3],
  [J({ name: 'Press', hx: 1.5, hy: 95, heel: 4, bar: [8, 188], rack: .4, elbow: 8, head: -3, side: 1, torso: 90, shrug: 3 }), .3], [{ ...OVER, name: 'Lockout' }, .35, .9]]);
const landing = (feet, hy) => steps([[JERK[0], 0, .6], [JERK[1], .55], [JERK[2], .3],
  [J({ name: '', hx: 0, hy: hy + 9, heel: 10, nup: feet, fup: feet, bar: [7, 187], rack: .3, elbow: 14, head: -2, side: 1, torso: 88, shrug: 3 }), .16],
  [J({ name: 'Catch', hx: -3, hy, bar: [2.4, hy + 114.4], torso: 86, shrug: 3, head: 3 }), .18, .6], [OVER, .6, .9]]);
// strict press: only the arms work. The head moves back to let the bar pass
const UP = [[J({ name: 'Press', hx: 1, hy: 94.6, torso: 91, bar: [10.5, 172], rack: .85, elbow: -28, head: -7, side: 1 }), .55], [J({ name: '', hx: 1, hy: 94.6, bar: [7, 190], rack: .4, elbow: 8, head: -3, side: 1, shrug: 2 }), .3]];
const STRICT = steps([[JERK[0], 0, .5], ...UP, [{ ...OVER, name: 'Lockout' }, .35, .8], [{ ...UP[1][0], name: '' }, .4], [{ ...UP[0][0], name: '' }, .3], [{ ...JERK[0], name: '' }, .4, .05]]);
// ---- behind the neck: the bar lies on the back of the shoulders, elbows under it, chest a little forward so the bar stays over the foot ----
const neck = k => { const n = { ...k, elbow: -102, elen: 23 }, { sho } = joints({ ...n, bar: [0, 0] }); return { ...n, bar: n.bar || [sho[0] - 8.5, sho[1] + 5] }; };
const N = o => neck(J({ torso: 82, head: 4, ...o })), BACK = N({ name: 'Rack', hx: 2, hy: 94.3, rack: 1 });
const LAUNCH = [[BACK, 0, .6], [N({ name: 'Dip', hx: 2, hy: 82, rack: 1 }), .55], [N({ name: 'Drive', hx: 5, hy: 101, heel: 32, shrug: 6, torso: 84, bar: [2.5, 172], rack: .8 }), .3]];
const past = k => neck({ ...k, bar: [Math.min(k.bar[0], 3), k.bar[1]], side: 0, head: 3 });  // the bar goes up behind the head
const NPRESS = steps([[BACK, 0, .5], [N({ name: 'Press', hx: 2, hy: 94.5, torso: 84, bar: [.5, 172], rack: .85 }), .5], [N({ name: '', hx: 1.5, hy: 94.6, torso: 87, bar: [1.5, 192], rack: .4, shrug: 2 }), .3],
  [neck({ ...OVER, name: 'Lockout' }), .35, .8], [N({ name: '', hx: 1.5, hy: 94.6, torso: 87, bar: [1.5, 192], rack: .4, shrug: 2 }), .4], [N({ name: '', hx: 2, hy: 94.5, torso: 84, bar: [.5, 172], rack: .85 }), .3], [{ ...BACK, name: '' }, .4, .05]]);
const behind = (keys, first) => [...steps(LAUNCH), ...keys.slice(3).map((k, i) => i < first ? past(k) : neck(k))];
// ---- thruster: a front squat that does not stop at the top. The squat is given by its hip here, so it can go over into the drive ----
const byHip = ({ shin, thigh, ...k }) => { const { hip } = joints({ shin, thigh, ...k }); return J({ ...k, hx: hip[0], hy: hip[1] }); };
const RACK = byHip(CLEAN[7]), MID = byHip(CLEAN[6]), BOTTOM = byHip({ ...CLEAN[5], name: 'Bottom' });
const DRIVE = [[MID, .4], [JERK[2], .4], [{ ...PRESS[3] }, .28], [{ ...OVER, name: 'Lockout' }, .3, .5]];
const THRUSTER = steps([[{ ...RACK, name: 'Rack' }, 0, .4], [MID, .45], [BOTTOM, .45, .05], ...DRIVE, [{ ...PRESS[3], name: '' }, .35], [{ ...RACK, name: '' }, .4, .05]]);
// ---- with a snatch grip from behind the neck, into the overhead squat of the snatch ----
const wide = k => ({ ...k, arm: 57, elbow: -102, elen: 19 }), WN = o => wide(N({ arm: 57, ...o }));
const [LOW, HALF, TALL] = [5, 6, 7].map(i => wide(byHip({ arm: 57, ...SNATCH[i] }))), WBACK = WN({ name: 'Rack', hx: 2, hy: 94.3, rack: 1 });
const RISE = [[HALF, .55], [TALL, .55, .9]];
// Snatch balance: from the pulling stance, up on the toes, and the feet jump out to the squat stance. Heaving: the feet
// stand wide from the start and stay flat. apart: the far foot is seen beside the near one when the feet are wide
const apart = k => ({ ...k, nx: -3.6, fx: 8.4, fup: (k.fup || 0) + 6 });
const balance = jump => {
  const feet = jump ? k => k : apart, heel = jump ? 34 : 0;
  return steps([[feet(WBACK), 0, .6], [feet(WN({ name: 'Dip', hx: 2, hy: 83, rack: 1 })), .5], [feet(WN({ name: 'Drive', hx: jump ? 5 : 2.5, hy: jump ? 101 : 94.6, heel, shrug: 4, torso: 84, bar: [2.5, jump ? 164 : 158], rack: .85 })), .28],
    [apart(WN({ name: jump ? 'Jump' : '', hx: -2, hy: 76, heel: jump ? 14 : 0, nup: jump ? 13 : 0, fup: jump ? 13 : 0, torso: 78, bar: [4, jump ? 158 : 152], rack: .4 })), .24], [apart(LOW), .24, .6], ...RISE.map(([k, ...t]) => [apart(k), ...t])]);
};
const DROP = steps([[WBACK, 0, .8], [WN({ name: '', hx: -3, hy: 68, heel: 4, nup: 2, fup: 2, torso: 76, bar: [4, 146], rack: .35 }), .24], [LOW, .2, .6], ...RISE]);
const PRESSED = steps([[WBACK, 0, .6], [WN({ name: 'Press', hx: -3, hy: 74, torso: 77, bar: [2.5, 145], rack: .6 }), .8], [{ ...LOW, name: 'Bottom' }, .8, .5], ...RISE]);
// push press: a deep dip and a fast drive send the bar up. Press: legs straight, and slow
const WPUSH = steps([[WBACK, 0, .5], [WN({ name: 'Dip', hx: 1, hy: 77, rack: 1 }), .55], [WN({ name: 'Drive', hx: 5.5, hy: 102, heel: 38, shrug: 7, torso: 85, bar: [2.5, 178], rack: .7 }), .26],
  [WN({ name: 'Press', hx: 1.5, hy: 95, heel: 4, torso: 87, bar: [4, 193], rack: .25, shrug: 2 }), .24], [{ ...TALL, name: 'Lockout' }, .24, .9]]);
const wpress = name => [WN({ name, hx: 2, hy: 94.5, torso: 84, bar: [1, 168], rack: .85 }), WN({ name: '', hx: 1.5, hy: 94.6, torso: 87, bar: [3.5, 187], rack: .4 })];
const WPRESS = steps([[WBACK, 0, .5], ...wpress('Press').map(k => [k, .8]), [{ ...TALL, name: 'Lockout' }, .7, .8], ...wpress('').reverse().map(k => [k, .5]), [{ ...WBACK, name: '' }, .5, .05]]);
// Sots press: sitting at the bottom the whole time
const SIT = wide(neck({ ...LOW, bar: null, arm: 57, torso: 62, rack: 1, name: 'Bottom' })), HALFWAY = { ...LOW, torso: 64, bar: [4, 112], rack: .6, name: 'Press' };
const SOTS = steps([[SIT, 0, .5], [HALFWAY, .6], [{ ...LOW, name: 'Lockout' }, .5, .7], [{ ...HALFWAY, name: '' }, .5], [{ ...SIT, name: '' }, .5, .05]]);
// ---- muscle: the knees stay straight after the extension. tall: no pull with the legs ----
function muscle(kind) {
  const [floor, knee, hip, ext, , , , stand] = kind === 'snatch' ? SNATCH : CLEAN, arm = { elbow: 10, elen: 12, rack: 0 };
  const high = { ...ext, ...arm, name: 'High pull', heel: 10, torso: 93, bar: kind === 'snatch' ? [11, 133] : [11.5, 128], rack: 1, side: 0, shrug: 6 };
  const over = kind === 'snatch' ? [[{ ...stand, ...arm, name: 'Turnover', bar: [9.5, 170], rack: 1, elbow: -2, elen: 14, shrug: 2 }, .3], [stand, .4, .9]] : [[{ ...stand, name: 'Rack', elen: 28 }, .34, .9]];
  return steps([[floor, 0, .55], [knee, .8], [hip, .4], [ext, .2], [high, .22], ...over]).map(k => ({ ...arm, ...k }));
}
function tallLift(kind) {
  const [, , , ext, way, bottom, rise, stand] = kind === 'snatch' ? SNATCH : CLEAN;
  const shrug = { ...ext, name: 'Shrug', heel: 16, shin: 87, thigh: 93, torso: 92, bar: [ext.bar[0] + 2, ext.bar[1] - 2] };
  return steps([[HANG[kind].tall, 0, .6], [shrug, .32], [way, .26], [bottom, .3, .7], [rise, .55], [stand, .55, .9]]);
}
// ---- more jerks ----
const UNDER = wide => byHip({ ...SNATCH[wide], arm: 62, name: wide === 5 ? 'Catch' : '', torso: wide === 5 ? 71 : 66, bar: [6.5, wide === 5 ? 141.4 : 175] });
const SQUATJERK = steps([[JERK[0], 0, .6], [JERK[1], .55], [JERK[2], .3], [J({ name: '', hx: -4, hy: 66, heel: 6, nup: 5, fup: 5, torso: 80, bar: [7, 164], rack: .3, elbow: 14, side: 1, shrug: 2 }), .24], [UNDER(5), .22, .7], [UNDER(6), .6], [OVER, .6, .9]]);
const PAUSEJERK = JERK.map((k, i) => i === 1 ? { ...k, name: 'Pause in the dip', hold: 2 } : k);
// dip squat: down and up with the heels on the floor. Drive: fast, up on the toes, and the bar comes off the shoulders
const DIP = steps([[JERK[0], 0, .5], [J({ name: 'Dip', hx: .5, hy: 80, rack: 1 }), .8, .25], [{ ...JERK[0], name: 'Stand' }, .7, .5]]);
const DRIVEN = steps([[JERK[0], 0, .5], [JERK[1], .5], [J({ name: 'Drive', hx: 5, hy: 102, heel: 40, shrug: 7, bar: [13, 170], rack: 1, elbow: -24, head: -5 }), .22, .15], [{ ...JERK[0], name: '' }, .32, .7]]);
// from blocks: the plates start on the blocks and the lifter stands up to take the bar
const FROMBLOCKS = (() => { const start = J({ name: 'On the blocks', hx: .8, hy: 89, rack: 1 }), [x, y] = joints(start).bar; return [...steps([[start, 0, .7], [{ ...JERK[0], hold: .5 }, .5, .5]]), ...JERK.slice(1).map(k => ({ ...k, at: k.at + .5 }))].map(k => ({ ...k, block: y - 22.5, blockx: x })); })();
// balance: starts in a short split, and only the front foot steps
const short = o => J({ nx: -58, fx: 12, heel: 42, fheel: 0, ...o });
const BALANCE = steps([[short({ name: 'Short split', hx: -10, hy: 84, rack: 1 }), 0, .7], [short({ name: 'Dip', hx: -10, hy: 74, rack: 1 }), .5], [short({ name: 'Drive', hx: -8, hy: 88, heel: 50, fheel: 12, shrug: 5, bar: [-1, 160], rack: .85, elbow: -26, head: -5, side: 1 }), .28],
  [short({ name: '', hx: 0, hy: 82, fx: 28, fup: 7, heel: 48, bar: [6, 178], rack: .3, elbow: 16, side: 1, shrug: 3 }), .18], [short({ name: 'Full split', hx: 6, hy: 77, fx: 40, heel: 50, torso: 89, bar: [7.5, 191.8], shrug: 3, head: 3 }), .18, .8],
  [short({ name: '', hx: -2, hy: 81, fx: 26, fup: 6, heel: 46, torso: 89, bar: [-.6, 195.8], shrug: 3, head: 2 }), .4], [short({ name: 'Back to the short split', hx: -10, hy: 84, torso: 89, bar: [-8.6, 198.8], shrug: 3 }), .4, .9]]);
// recovery: the bar waits on pins at the height of the split
const RECOVERY = steps([[{ ...JERK[4], name: 'Under the bar' }, 0, .9], [JERK[5], .5], [JERK[6], .4], [JERK[7], .45], [JERK[8], .4, .9]]).map(k => ({ ...k, pin: JERK[4].bar[1], pinx: JERK[4].bar[0] }));
// ---- from a deficit: the feet are deck cm higher, so the bar starts that much lower on the shins ----
const DECK = 10, low = k => k.bar && k.bar[1] === 22.5;
const LOWER = { snatch: pull('', 0, 65, [11.4, 22.5 - DECK], 18.5, 57), clean: pull('', 0, 65, [11.4, 22.5 - DECK], 18.5, 62), deadlift: pull('', 0, 68, [10.8, 22.5 - DECK], 17, 62.5, { short: .97 }) };
const deficit = (keys, from) => keys.map(k => { if (!low(k)) return { ...k, deck: DECK }; const { shin, thigh, torso, short, bar } = LOWER[from]; return { ...k, shin, thigh, torso, short, bar, deck: DECK }; });
// ---- no feet: the feet stand wide from the start and stay flat ----
const NOFEET = SNATCH.map((k, i) => ({ ...apart(byHip({ arm: 57, ...k, ...(i === 3 ? { heel: 0, shin: 87, thigh: 94, torso: 96, bar: [8.4, 98.4] } : i === 4 ? { heel: 0 } : {}) })), at: k.at, hold: k.hold, name: k.name }));
// ---- hinge with a snatch grip, and a stop on the way up ----
const HINGE = pull('Bottom', 0, 89, [8.8, 45], 21, 57, { head: 4 }), RDL = steps([[{ ...HANG.snatch.tall }, 0, .5], [HINGE, 1.3, .2], [{ ...HANG.snatch.tall, name: 'Stand' }, 1, .5]]);
const halting = kind => { const [floor, knee] = kind === 'snatch' ? SNATCH : CLEAN; return steps([[floor, 0, .55], [knee, .9], [{ ...HANG[kind].above[0], name: 'Halt' }, .4, 2], [{ ...knee, name: '' }, .4], [{ ...floor, name: '' }, .9, .05]]); };
// ==== From here to the hip thrust and floor press: 13 lifts (#74) that the owner had merged without checking them first ====
// ---- split snatch and split clean: the pull of the full lift, caught in a deep split ----
function splitLift(kind) {
  const sn = kind === 'snatch', K = sn ? SNATCH : CLEAN, arm = sn ? 57 : 62, up = sn ? {} : { rack: 1, elbow: -8 }, at = y => sn ? { bar: [y[0], y[1]] } : { bar: null };
  const P = K.slice(0, 4).map(k => byHip({ arm, ...k })), S = o => J({ arm, side: 0, head: 2, torso: 88, ...up, ...o });
  return steps([[P[0], 0, .55], [P[1], .8], [P[2], .4], [P[3], .2],
    [J({ name: '', arm, hx: 0, hy: 80, nx: -32, fx: 18, heel: 40, fheel: 6, nup: 4, fup: 5, torso: 84, shrug: 4, side: -1, head: 2, bar: sn ? [12, 131] : [12.5, 116] }), .22],
    [S({ name: 'Split', hx: -2, hy: 61, nx: -66, fx: 35, heel: 54, ...at([0, 167.8]) }), .28, .8],
    [S({ name: '', hx: -6, hy: 74, nx: -66, fx: 20, heel: 50, fheel: 4, fup: 6, ...at([-4, 180.8]) }), .42], [S({ name: '', hx: -9, hy: 83, nx: -66, fx: 3, heel: 52, fheel: 0, ...at([-7, 189.8]) }), .3],
    [S({ name: '', hx: -1, hy: 90, nx: -30, fx: 3, heel: 34, fheel: 0, nup: 7, ...at([1, 196.8]) }), .35], [S({ name: 'Stand', hx: 4, hy: 94.6, nx: 3, fx: 3, torso: 89, ...at([6, 201.4]) }), .35, .9]]);
}
// ---- sumo: both feet are drawn, wide apart, and the arms hang between the legs. fs: the far leg is a little smaller ----
const SU = o => J({ nx: -6, fx: 13, fup: 8, fs: .92, short: .74, arm: 63, side: 0, inside: 1, elbow: 10, elen: 12, ...o });
const SUMO = { floor: SU({ name: 'Floor', hx: -26.5, hy: 50, torso: 44.5, bar: [9, 22.5], head: -2 }), knee: SU({ name: 'Knee', hx: -20, hy: 73, torso: 52, short: .8, bar: [9.6, 50], head: 0 }), top: SU({ name: 'Lockout', hx: .5, hy: 91.6, torso: 91, short: .93, bar: [8.8, 79.2] }) };
const plain = k => ({ ...k, name: '' });
const SUMODEAD = steps([[SUMO.floor, 0, .6], [SUMO.knee, .8], [SUMO.top, .7, .9], [plain(SUMO.knee), .9], [plain(SUMO.floor), .9, .05]]);
const SUMOHIGH = steps([[SUMO.floor, 0, .5], [SUMO.knee, .6], [{ ...SUMO.top, name: 'Extension', hx: 3, hy: 97, heel: 22, fheel: 22, torso: 94, short: 1, shrug: 7, bar: [8.5, 92] }, .4],
  [{ ...SUMO.top, name: 'High pull', hx: 1, hy: 93.2, heel: 5, fheel: 5, short: .95, torso: 92, shrug: 6, bar: [10.5, 131], rack: 1 }, .28, .12], [{ ...SUMO.top, name: 'Stand' }, .45, .1], [plain(SUMO.knee), .6], [plain(SUMO.floor), .6, .05]]);
// ---- trap bar: the hands beside the body, so the bar goes straight up under the shoulders ----
const TB = k => ({ ...k, hex: 1 }), TBK = pull('Knee', 0, 74, [5.5, 48], 8.5, 62.5);
const TRAP = steps([[pull('Floor', 0, 66, [6, 22.5], 9, 62.5, { head: -2 }), 0, .6], [TBK, .8], [{ name: 'Lockout', heel: 0, shin: 89, thigh: 91, short: 1, torso: 90, bar: [3, 82.6], head: 0, side: 1, arm: 62.5 }, .7, .9], [plain(TBK), .9], [pull('', 0, 66, [6, 22.5], 9, 62.5, { head: -2 }), .9, .05]]).map(TB);
// ---- Pendlay row: from the floor every time, back flat and still ----
const DOWN = { ...pull('Floor', 0, 92, [9.5, 22.5], 14, 62), side: 0, rack: 0, elbow: 164, elen: 27 };
const ROW = steps([[DOWN, 0, .6], [{ ...DOWN, name: 'Chest', bar: [3, 66], rack: 1 }, .38, .15], [{ ...DOWN, name: '' }, .5, .35]]);
// ---- reverse curl: small plates, the elbows stay where they are ----
const CU = (name, a) => { const k = { name, heel: 0, shin: 88, thigh: 91, short: 1, torso: 89, head: 0, side: 0, arm: 62, rack: 1, elbow: -88, elen: 29, plate: 12 }, e = add(joints({ ...k, bar: [0, 0] }).sho, -88, 29); return { ...k, bar: add(e, a, 29) }; };
const CURL = steps([[CU('Start', -76), 0, .5], [CU('', -20), .4], [CU('Halfway', 15), .3], [CU('Top', 66), .4, .25], [CU('', 0), .6], [CU('', -76), .6, .1]]);
// ---- safety bar: the yoke lies on the shoulders and the hands hold two handles in front ----
const SB = k => { const n = { ...k, arm: 62, side: 0, rack: 1, elbow: -72, elen: 24, gx: 15, gy: -3 }, { sho } = joints({ ...n, bar: [0, 0] }); return { ...n, bar: [sho[0] - 3, sho[1] + 4] }; };
const SAFETY = [{ name: 'Rack', heel: 0, shin: 87, thigh: 93, short: 1, torso: 84, head: 2 }, { name: '', heel: 0, shin: 69, thigh: 148, short: .95, torso: 60, head: 2 }, { name: 'Bottom', heel: 0, shin: 59, thigh: 196, short: .89, torso: 62, head: 4 }].map(SB);
const SAFETYSQUAT = steps([[SAFETY[0], 0, .5], [SAFETY[1], .55], [SAFETY[2], .55, .15], [SAFETY[1], .5], [{ ...SAFETY[0], name: 'Stand' }, .5, .7]]);
// ---- single leg ----
const SS = o => N({ nx: -54, fx: 32, heel: 48, fheel: 0, rack: 1, torso: 84, ...o }), SPLITSQUAT = steps([[SS({ name: 'Split', hx: -10, hy: 81 }), 0, .5], [SS({ name: 'Bottom', hx: -10, hy: 49, heel: 54 }), 1, .2], [SS({ name: 'Up', hx: -10, hy: 81 }), .8, .5]]);
const FL = o => J({ rack: 1, elbow: -8, torso: 88, ...o }), APART = [-46, 40];
const FRONTLUNGE = steps([[FL({ name: 'Stand', hx: -45, hy: 94.6, nx: -46, fx: -46 }), 0, .5], [FL({ name: '', hx: -30, hy: 86, nx: -46, fx: 2, fup: 12, heel: 24 }), .45], [FL({ name: 'Bottom', hx: -3, hy: 49, nx: -46, fx: APART[1], heel: 54 }), .6, .2],
  [FL({ name: '', hx: -26, hy: 82, nx: -46, fx: 2, fup: 12, heel: 26 }), .6], [FL({ name: 'Back', hx: -45, hy: 94.6, nx: -46, fx: -46 }), .45, .6]]);
const OH = o => J({ arm: 57, side: 0, torso: 88, head: 2, ...o });
const WALK = steps([[OH({ name: 'Stand', hx: -45, hy: 94.6, nx: -46, fx: -46, bar: [-42, 201.4] }), 0, .5], [OH({ name: '', hx: -30, hy: 86, nx: -46, fx: 2, fup: 12, heel: 24, bar: [-27, 192.8] }), .45], [OH({ name: 'Bottom', hx: -3, hy: 49, nx: -46, fx: APART[1], heel: 54, bar: [0, 155.8] }), .6, .2],
  [OH({ name: '', hx: 25, hy: 84, nx: 0, fx: 40, nup: 10, heel: 34, bar: [28, 190.8] }), .65], [OH({ name: 'Next step', hx: 41, hy: 94.6, nx: 40, fx: 40, bar: [44, 201.4] }), .45, .7]]);
// ---- hip thrust: the upper back turns on the edge of the bench ----
const HT = (name, hx, hy) => { const sx = -56, sy = 43, torso = Math.atan2(sy - hy, sx - hx) / D; return J({ name, hx, hy, nx: 34, fx: 34, torso: torso < 0 ? torso + 360 : torso, head: -48, lie: 1, bench: 34, benchx: -46, bar: [hx + 4, hy + 13.5], arm: 62 }); };
const THRUST = steps([[HT('Bottom', -9.6, 24), 0, .4], [HT('Top', -6.1, 44.5), .7, .7], [HT('', -9.6, 24), .9, .1]]);
// ---- floor press: the elbows stop on the floor ----
const FP = o => J({ hx: 2, hy: 11, nx: 46, fx: 46, torso: 179.5, head: -84, lie: 1, arm: 60, elbow: -24, elen: 15, ...o });
const FLOORPRESS = steps([[FP({ name: 'Lockout', bar: [-44, 70.5] }), 0, .5], [FP({ name: 'Elbows on the floor', bar: [-33, 32], rack: 1 }), .9, .6], [FP({ name: 'Lockout', bar: [-44, 70.5] }), .6, .4]]);
// ==== Dumbbells and kettlebells (#76): 17 lifts that the owner had merged without checking them first ====
const DBL = o => J({ tool: 1, ang: 0, lie: 1, ...o }), KB = o => J({ tool: 2, ang: -90, lie: 1, ...o });
// the hand hangs straight down from the shoulder, dx to the front
const hang = (k, dx = 1, len = 60) => { const { sho } = joints({ ...k, bar: [0, 0] }); return { ...k, bar: [sho[0] + dx, sho[1] - Math.sqrt(len * len - dx * dx)] }; };
// the hand at an angle from the shoulder, and the kettlebell in line with the arm
const swing = (k, a, len = 60, turn = a) => { const { sho } = joints({ ...k, bar: [0, 0] }); return { ...k, bar: add(sho, a, len), ang: turn }; };
// ---- dumbbells ----
const SLRDL = steps([[hang(DBL({ name: 'Stand', hx: 1, hy: 94.6 })), 0, .5], [hang(DBL({ name: '', hx: -4, hy: 93.5, torso: 52, head: 28, fx: -58, fup: 24, fheel: 66 })), .65], [hang(DBL({ name: 'Bottom', hx: -10, hy: 91, torso: 13, head: 58, fx: -111, fup: 66, fheel: 90 })), .6, .25],
  [hang(DBL({ name: '', hx: -4, hy: 93.5, torso: 52, head: 28, fx: -58, fup: 24, fheel: 66 })), .6], [hang(DBL({ name: 'Stand', hx: 1, hy: 94.6 })), .6, .5]]);
const BUL = (name, hx, hy) => hang(DBL({ name, hx, hy, torso: 80, head: 4, fx: 26, fheel: 0, nx: -89.5, nup: 48, heel: 165, bench: 42, benchx: -50 }));
const BULGARIAN = steps([[BUL('Top', -8, 82), 0, .5], [BUL('Bottom', -11, 51), 1, .2], [BUL('Top', -8, 82), .8, .5]]);
const CLOSEPRESS = steps([[FP({ name: 'Lockout', bar: [-46, 69] }), 0, .5], [FP({ name: 'Elbows on the floor', bar: [-27, 32], rack: 1 }), .9, .6], [FP({ name: 'Lockout', bar: [-46, 69] }), .6, .4]]).map(k => ({ ...k, elbow: -14, elen: 21, tool: 1, ang: 0 }));
const AR = o => { const k = DBL({ hx: -9, hy: 55, nx: 33, fx: 33, bench: 44, benchx: 10, torso: 86, ang: 999, rack: 1, ...o }), { sho } = joints({ ...k, bar: [0, 0] }); return { ...k, bar: [sho[0] + o.at[0], sho[1] + o.at[1]] }; };
const ARNOLD = steps([[AR({ name: 'Palms to the face', at: [16, 4], elbow: -58, elen: 27 }), 0, .5], [AR({ name: 'Turn out', at: [4, 14], elbow: -80, elen: 19 }), .5], [AR({ name: 'Lockout', at: [1, 59], elbow: 60, elen: 26, rack: .1 }), .6, .3], [AR({ name: '', at: [4, 14], elbow: -80, elen: 19 }), .6], [AR({ name: '', at: [16, 4], elbow: -58, elen: 27 }), .5, .1]]).map(({ at: t, ...k }) => ({ ...k, at: t }));
const ONE = o => DBL({ ox: 6, oy: -52, os: 1, elbow: 10, elen: 14, ...o });
const DBSNATCH = steps([[ONE({ name: 'Floor', hx: -26, hy: 45, torso: 32, head: 14, bar: [13, 10] }), 0, .5], [ONE({ name: 'Hip', hx: -6, hy: 84, torso: 72, bar: [12, 73] }), .5], [ONE({ name: 'Extension', hx: 4, hy: 100, heel: 32, fheel: 32, torso: 95, shrug: 8, bar: [8, 101] }), .2],
  [ONE({ name: '', hx: 0, hy: 92, torso: 88, shrug: 4, bar: [13, 142], rack: 1, ang: 20 }), .2], [ONE({ name: 'Catch', hx: -5, hy: 80, torso: 84, shrug: 3, bar: [3, 191] }), .24, .35], [ONE({ name: 'Stand', hx: 1, hy: 94.6, torso: 89, shrug: 3, bar: [3, 207] }), .45, .7]]);
const SHO = o => ONE({ rack: 1, elbow: -36, elen: 27, ang: 14, bar: null, ...o }), HIGH = o => ONE({ elbow: -36, elen: 27, shrug: 3, ...o });
const HANGCJ = steps([[hang(ONE({ name: 'Start', hx: 1, hy: 94.6 }), 3), 0, .4], [hang(ONE({ name: 'Hang', hx: -16, hy: 84, torso: 52, head: 6 }), 0), .55, .1], [hang(ONE({ name: 'Extension', hx: 4, hy: 100, heel: 30, fheel: 30, torso: 95, shrug: 8 }), 6, 58), .32], [ONE({ name: '', hx: -1, hy: 90, torso: 88, shrug: 3, bar: [15, 126], rack: .8, ang: 8 }), .2], [SHO({ name: 'Shoulder', hx: -4, hy: 82, torso: 86 }), .2, .15], [SHO({ name: '', hx: 1, hy: 94.6 }), .4, .3],
  [SHO({ name: 'Dip', hx: .5, hy: 82 }), .4], [HIGH({ name: 'Drive', hx: 4, hy: 101, heel: 32, fheel: 32, bar: [11, 172], rack: .85 }), .28], [HIGH({ name: '', hx: 0, hy: 91, heel: 8, fheel: 8, bar: [7, 188], rack: .3 }), .16], [HIGH({ name: 'Catch', hx: -3, hy: 83, torso: 86, bar: [2.4, 196] }), .18, .3], [HIGH({ name: 'Stand', hx: 1, hy: 94.6, torso: 89, bar: [2.4, 207.5] }), .45, .7]]);
const DBTHRUSTER = THRUSTER.map(k => ({ ...k, tool: 1, ang: 14, elbow: k.rack === 1 ? -34 : -28 }));
const PLANK = o => DBL({ nx: -119, fx: -119, heel: 62, fheel: 62, elbow: 152, elen: 25, ...o }), START = DBL({ name: 'Hands on the dumbbells', hx: -24, hy: 49, torso: 27, head: 22, bar: [16, 10], elbow: 152, elen: 25 });
const DEVIL = steps([[START, 0, .35], [PLANK({ name: 'Plank', hx: -28.3, hy: 51.5, torso: 16, head: 58, bar: [16, 10] }), .42], [PLANK({ name: 'Chest down', hx: -21.6, hy: 14, torso: 1, head: 70, bar: [16, 10], rack: 1 }), .4, .2], [PLANK({ name: '', hx: -28.3, hy: 51.5, torso: 16, head: 58, bar: [16, 10] }), .5], [{ ...START, name: '' }, .42, .05],
  [hang(DBL({ name: 'Back swing', hx: -20, hy: 80, torso: 30, head: 18, elbow: 152, elen: 25 }), -22), .4], [DBL({ name: 'Hips through', hx: 3, hy: 97, heel: 16, fheel: 16, torso: 92, bar: [32, 103], elbow: 20, elen: 16, ang: -30 }), .32], [DBL({ name: '', hx: 1, hy: 93, torso: 90, bar: [22, 170], rack: .9, elbow: 20, elen: 20, ang: 30 }), .24], [DBL({ name: 'Overhead', hx: 1, hy: 94.6, torso: 89, shrug: 3, bar: [2.4, 207.5], elbow: 20, elen: 20 }), .26, .6],
  [DBL({ name: '', hx: -4, hy: 88, torso: 74, bar: [28, 128], rack: .5, elbow: 0, elen: 20 }), .45], [{ ...START, name: '' }, .5, .05]]);
// farmer carry: the legs swing past each other and the marks on the floor move back. 92 cm for two steps
const FA = (n, a, o) => hang(DBL({ name: '', torso: 88, hx: 1, hy: 93, ...o, walk: n * 92 + a * 23 }), 2), CONTACT = { hy: 90.5 }, step = (front, back) => ({ [front + 'x']: 23, [back + 'x']: -23 });
const cycle = n => [[FA(n, 0, { ...CONTACT, ...step('n', 'f'), heel: 0, fheel: 30 }), .26], [FA(n, 1, { hy: 94, nx: 0, fx: -4, fup: 9, heel: 0, fheel: 26 }), .26], [FA(n, 2, { ...CONTACT, ...step('f', 'n'), heel: 30, fheel: 0 }), .26], [FA(n, 3, { hy: 94, fx: 0, nx: -4, nup: 9, heel: 26, fheel: 0 }), .26]];
const FARMER = steps([[FA(0, -1, { name: 'Stand', hy: 94.6 }), 0, .5], ...cycle(0), ...cycle(1), ...cycle(2), [FA(3, 0, { name: 'Walk', ...CONTACT, ...step('n', 'f'), fheel: 30 }), .26], [FA(3, 1, { name: 'Stand', hy: 94.6 }), .4, .4]]);
// ---- kettlebells ----
const GO = (k, name) => { const g = { ...byHip(k), lie: 1, tool: 2, ang: -90, rack: 1, elbow: -70, elen: 25, name }, { sho } = joints({ ...g, bar: [0, 0] }); return { ...g, bar: [sho[0] + 15, sho[1] - 3] }; };
const GOBLET = steps([[GO(CLEAN[7], 'Stand'), 0, .5], [GO(CLEAN[6], ''), .5], [GO(CLEAN[5], 'Bottom'), .5, .2], [GO(CLEAN[6], ''), .45], [GO(CLEAN[7], 'Stand'), .45, .6]]);
const HIKE = { hx: -22, hy: 79, torso: 27, head: 24 }, FLOAT = { hx: 1, hy: 94.4, torso: 89 };
const kbSwing = top => { const k = (name, o, a, turn) => swing(KB({ name, ...o }), a, 60, turn), down = k('', { hx: -4, hy: 91, torso: 74, head: 6 }, -68), up = k('Hips through', { hx: 2, hy: 94.2, torso: 88 }, -58), front = k(top ? '' : 'Chest height', FLOAT, -6, -10);
  const high = top ? [[front, .24], [k('', FLOAT, 42), .16], [k('Overhead', { ...FLOAT, shrug: 2 }, 88, 90), .24, .12], [k('', FLOAT, 42), .24], [k('', FLOAT, -6, -10), .16]] : [[front, .32, .08]];
  const rep = n => [[up, .28], ...high, [down, top ? .22 : .3], [k(n ? '' : 'Back swing', HIKE, -128), .28, n ? .05 : 0]]; return steps([[k('Back swing', HIKE, -128), 0, .25], ...rep(0), ...rep(1)]); };
const KO = o => KB({ ox: 8, oy: -50, os: 1, elbow: 10, elen: 16, ...o }), BACKSWING = swing(KO({ name: 'Back swing', ...HIKE, ox: -30, oy: -44 }), -128);
const RACKED = o => { const k = KO({ rack: 1, elbow: -74, elen: 25, ang: -108, ...o }), { sho } = joints({ ...k, bar: [0, 0] }); return { ...k, bar: [sho[0] + 11, sho[1] + 1] }; };
const KBSNATCH = steps([[BACKSWING, 0, .3], [swing(KO({ name: 'Hips through', hx: 3, hy: 96, heel: 8, fheel: 8, torso: 91, shrug: 3 }), -66), .3], [KO({ name: 'High pull', hx: 1, hy: 94.6, torso: 89, bar: [22, 146], rack: 1, elbow: 14, elen: 17, ang: 10 }), .24], [KO({ name: '', hx: 1, hy: 94, torso: 89, bar: [10, 184], rack: .5, elbow: 30, elen: 22, ang: 130 }), .16], [KO({ name: 'Overhead', hx: 1, hy: 94.6, torso: 89, shrug: 3, bar: [2.4, 206], ang: 238 }), .2, .7],
  [KO({ name: '', hx: 1, hy: 94, torso: 89, bar: [14, 180], rack: .5, elbow: 30, elen: 22, ang: 130 }), .3], [swing(KO({ name: '', hx: -2, hy: 92, torso: 80 }), -50), .3], [{ ...BACKSWING, name: '' }, .3, .05]]);
const KBCLEAN = steps([[BACKSWING, 0, .3], [swing(KO({ name: 'Hips through', hx: 3, hy: 96, heel: 8, fheel: 8, torso: 91, shrug: 3 }), -74, 58), .3], [KO({ name: '', hx: 1, hy: 94, torso: 89, bar: [19, 122], rack: 1, elbow: -60, elen: 20, ang: -40 }), .2], [RACKED({ name: 'Rack', hx: 1, hy: 94.6 }), .22, .7], [KO({ name: '', hx: 0, hy: 93.5, torso: 86, bar: [21, 118], rack: 1, elbow: -60, elen: 20, ang: -50 }), .28], [{ ...BACKSWING, name: '' }, .42, .05]]);
// lunge back, then stand on the front leg and drive the back knee up. bend: lean to the side of the kettlebell, seen as a shorter upper body
function kneeDrive(bend) {
  const arm = bend ? { ex: -17, ey: 9, ox: -1, oy: 25 } : { ox: 10, oy: -46 };  // side bend: the free hand is behind the head
  const k = (name, o) => hang(KO({ name, hx: 1, hy: 94.6, ...arm, ...o }), 2), up = { hx: 1, hy: 94.6, nx: 36, nup: 41, heel: 0 }, tops = [[k('Knee up', up), .45, bend ? .15 : .4]];
  if (bend) tops.push([k('Side bend', { ...up, tl: .7, ey: 2, oy: 21 }), .55, .3], [k('', { ...up, tl: 1 }), .5, .1]);
  return steps([[k('Stand', {}), 0, .4], [k('', { hx: -10, hy: 88, nx: -34, nup: 8, heel: 34, torso: 86 }), .4], [k('Lunge', { hx: -28, hy: 50, nx: -76, heel: 54, torso: 86 }), .5, .15], [k('', { hx: -6, hy: 88, nx: -26, nup: 12, heel: 40, torso: 86 }), .45], ...tops, [k('Stand', {}), .45, .4]]).map(q => ({ tl: 1, ...q }));
}
// Turkish get-up: the arm with the kettlebell stays straight up the whole way. The free hand and the far leg carry the body around
const UPARM = k => { const g = KB({ ang: 238, arm: 62, ...k }), { sho } = joints({ ...g, bar: [0, 0] }); return { ...g, bar: [sho[0], sho[1] + 60] }; };
const G = (name, o) => UPARM({ name, nx: 44, fs: 1, ...o });
const GET = [G('Lying', { hx: 2, hy: 11, torso: 179.5, head: -84, fx: 84, ex: -12, ey: -5, ox: -34, oy: -6 }), G('On the elbow', { hx: 3, hy: 11, torso: 141, head: -42, fx: 85, ex: -5, ey: -37, ox: -33, oy: -38 }), G('On the hand', { hx: 4, hy: 12, torso: 116, head: -20, fx: 86, ex: -17, ey: -26, ox: -33, oy: -52 }),
  G('Hips up', { hx: 4, hy: 36, torso: 143, head: -30, fx: 60, fup: 4, ex: -11, ey: -31, ox: -21, oy: -61 }), G('Leg through', { hx: 1, hy: 36, torso: 135, head: -24, fx: -32, fheel: 58, fs: .66, ex: -12, ey: -34, ox: -23, oy: -66 }), G('Half kneeling', { hx: 4, hy: 52, torso: 90, fx: -44, fheel: 55, fs: .97, ex: -15, ey: -23, ox: -7, oy: -46 }), G('Standing', { hx: 45, hy: 94.6, torso: 90, fx: 44, ex: -3, ey: -29, ox: 7, oy: -55 })];
const GETUP = (() => { const t = [0, .9, .7, .7, .8, .8, .9], back = GET.slice(0, -1).reverse().map((k, i) => [{ ...k, name: '' }, t[6 - i], i === 5 ? .1 : .12]); return steps([...GET.map((k, i) => [k, t[i], i === 0 ? .5 : i === 6 ? .8 : .22]), ...back]); })();
/** A lift from its key positions: poseAt(t) stands still at the holds and moves through the others without stopping. */
export function lift(keys, still, box, kit) {
  const names = [...new Set(keys.flatMap(k => Object.keys(k)))].filter(n => !['name', 'at', 'hold', 'bar'].includes(n)), base = { arm: LEN.arm };
  const bars = keys.map(k => k.bar || (kit ? [0, 0] : joints(k).bar)), get = i => [...names.map(n => keys[i][n] ?? base[n] ?? 0), ...bars[i]];
  const T = []; let shift = 0; for (const k of keys) { T.push({ k, a: k.at + shift, b: k.at + shift + (k.hold || 0) }); shift += k.hold || 0; }
  const length = T.at(-1).b, times = T.map(t => (t.a + t.b) / 2);
  const slope = (n, c) => { if (keys[n].hold) return 0; const p = get(n - 1)[c], q = get(n + 1)[c], m = get(n)[c], l = (m - p) / (T[n].a - T[n - 1].b), r = (q - m) / (T[n + 1].a - T[n].b); return l * r <= 0 ? 0 : 2 * l * r / (l + r); };
  const poseAt = t => {
    t = Math.max(0, Math.min(length, t)); let i = T.findIndex(x => t <= x.b); if (i < 0) i = T.length - 1; if (t >= T[i].a) return keys[i];
    const h = T[i].a - T[i - 1].b, u = (t - T[i - 1].b) / h, u2 = u * u, u3 = u2 * u, a = get(i - 1), b = get(i);
    const v = a.map((x, c) => (2 * u3 - 3 * u2 + 1) * x + (u3 - 2 * u2 + u) * slope(i - 1, c) * h + (3 * u2 - 2 * u3) * b[c] + (u3 - u2) * slope(i, c) * h);
    return { ...Object.fromEntries(names.map((n, c) => [n, v[c]])), bar: v.slice(-2) };
  };
  return { length, poseAt, box, kit, still: times[keys.findIndex(k => k.name === still)] };
}
const clean = lift(CLEAN, 'Catch', '-52 -190 104 194'), jerk = lift(JERK, 'Split', '-82 -236 150 240');
// ---- front squat: the rack and the bottom of the clean. down: seconds to the bottom, wait: seconds there ----
const squat = (down, wait) => lift(steps([[{ ...CLEAN[7], name: 'Rack' }, 0, .5], [CLEAN[6], down / 2], [{ ...CLEAN[5], name: 'Bottom' }, down / 2, wait], [CLEAN[6], .5], [CLEAN[7], .5, .7]]), 'Bottom', clean.box);
// ---- lifts one after the other. A jerk after a clean starts exactly where the clean ends, with the bar on the shoulders ----
const from = (keys, still, box) => lift([{ ...keys[0], hx: .75, hy: 94.96 }, ...keys.slice(1)], still, box), after = from(JERK, 'Split', jerk.box);
const join = (...parts) => {
  const at = []; let length = 0; for (const p of parts) { at.push(length); length += p.length; }
  const last = parts.at(-1), poseAt = t => { const i = Math.max(0, at.findLastIndex(a => t >= a)); return parts[i].poseAt(t - at[i]); };
  return { length, poseAt, box: last.box, still: at.at(-1) + last.still };
};
/** still: the moment to show when nothing may move. box: the part of the drawing to show. */
export const LIFTS = {
  snatch: lift(SNATCH, 'Catch', '-52 -228 104 232'), clean, jerk, deadlift: lift(DEAD, 'Lockout', '-52 -188 104 192'),
  ...Object.fromEntries([['snatch', 'snatch'], ['clean', 'clean']].flatMap(([kind, id]) => [
    ['power', 'floor', true], ['hang', 'above'], ['hangknee', 'knee'], ['hangbelow', 'below'], ['highhang', 'high'],
    ['hangpower', 'above', true], ['hangbelowpower', 'below', true], ['highhangpower', 'high', true],
    ['block', 'blockabove'], ['blockbelow', 'blockbelow'], ['blockpower', 'blockabove', true], ['pause', 'pause'],
  ].map(([p, from, power]) => [p + id, lift(version(kind, from, power), 'Catch', kind === 'snatch' ? '-52 -228 104 232' : '-52 -190 104 194')]))),
  ...Object.fromEntries(['snatch', 'clean'].flatMap(kind => ['', 'high', 'deadlift'].map(how =>
    [kind + (how === 'deadlift' ? how : how + 'pull'), lift(pulling(kind, how), { '': 'Extension', high: 'High pull', deadlift: 'Stand' }[how], '-52 -192 104 196')]))),
  pushpress: lift(PRESS, 'Lockout', '-52 -236 104 240'), pushjerk: lift(landing(0, 84), 'Catch', '-52 -236 104 240'), powerjerk: lift(landing(4, 81), 'Catch', '-52 -236 104 240'),
  snatchbalance: lift(balance(true), 'Catch', '-52 -228 104 232'), heavingbalance: lift(balance(false), 'Catch', '-52 -228 104 232'),
  pressingbalance: lift(PRESSED, 'Bottom', '-52 -228 104 232'), dropsnatch: lift(DROP, 'Catch', '-52 -228 104 232'),
  snatchpushpress: lift(WPUSH, 'Lockout', '-52 -228 104 232'), snatchneckpress: lift(WPRESS, 'Lockout', '-52 -228 104 232'), sotspress: lift(SOTS, 'Lockout', '-52 -192 104 196'),
  musclesnatch: lift(muscle('snatch'), 'Turnover', '-52 -228 104 232'), muscleclean: lift(muscle('clean'), 'High pull', '-52 -192 104 196'),
  tallsnatch: lift(tallLift('snatch'), 'Catch', '-52 -228 104 232'), tallclean: lift(tallLift('clean'), 'Catch', '-52 -192 104 196'),
  squatjerk: lift(SQUATJERK, 'Catch', '-52 -236 104 240'), blockjerk: lift(FROMBLOCKS, 'Split', jerk.box), pausejerk: lift(PAUSEJERK, 'Pause in the dip', jerk.box),
  jerkdip: lift(DIP, 'Dip', '-52 -192 104 196'), jerkdrive: lift(DRIVEN, 'Drive', '-52 -198 104 202'),
  jerkbalance: lift(BALANCE, 'Full split', jerk.box), jerkrecovery: lift(RECOVERY, 'Under the bar', jerk.box),
  deficitsnatch: lift(deficit(SNATCH, 'snatch'), 'Floor', '-52 -238 104 242'), deficitclean: lift(deficit(CLEAN, 'clean'), 'Floor', '-52 -200 104 204'),
  deficitsnatchpull: lift(deficit(pulling('snatch', ''), 'snatch'), 'Floor', '-52 -202 104 206'), deficitcleanpull: lift(deficit(pulling('clean', ''), 'clean'), 'Floor', '-52 -202 104 206'),
  deficitdeadlift: lift(deficit(DEAD, 'deadlift'), 'Floor', '-52 -198 104 202'), nofeetsnatch: lift(NOFEET, 'Extension', '-52 -228 104 232'),
  snatchrdl: lift(RDL, 'Bottom', '-52 -188 104 192'), haltingsnatch: lift(halting('snatch'), 'Halt', '-52 -160 104 164'), haltingclean: lift(halting('clean'), 'Halt', '-52 -160 104 164'),
  splitsnatch: lift(splitLift('snatch'), 'Split', jerk.box), splitclean: lift(splitLift('clean'), 'Split', '-82 -192 150 196'),
  sumodeadlift: lift(SUMODEAD, 'Floor', '-56 -192 112 196'), sumohighpull: lift(SUMOHIGH, 'High pull', '-56 -196 112 200'),
  trapdeadlift: lift(TRAP, 'Floor', '-56 -190 112 194'), pendlayrow: lift(ROW, 'Chest', '-60 -126 120 130'), reversecurl: lift(CURL, 'Halfway', '-52 -188 104 192'),
  safetysquat: lift(SAFETYSQUAT, 'Bottom', '-52 -190 104 194'), splitsquat: lift(SPLITSQUAT, 'Bottom', '-80 -180 144 184'),
  frontlunge: lift(FRONTLUNGE, 'Bottom', '-80 -190 150 194'), overheadlunge: lift(WALK, 'Bottom', '-80 -228 156 232'),
  hipthrust: lift(THRUST, 'Top', '-94 -90 160 94'), floorpress: lift(FLOORPRESS, 'Elbows on the floor', '-84 -98 162 102'),
  singlelegrdl: lift(SLRDL, 'Bottom', '-122 -190 196 194'), bulgariansquat: lift(BULGARIAN, 'Bottom', '-98 -172 158 176'), closefloorpress: lift(CLOSEPRESS, 'Elbows on the floor', '-84 -90 162 94'),
  arnoldpress: lift(ARNOLD, 'Palms to the face', '-54 -178 118 182'), dbsnatch: lift(DBSNATCH, 'Catch', '-52 -222 104 226'), dbhangcleanjerk: lift(HANGCJ, 'Shoulder', '-52 -222 104 226'),
  dbthruster: lift(DBTHRUSTER, 'Bottom', '-52 -224 104 228'), devilpress: lift(DEVIL, 'Chest down', '-138 -222 206 226'), farmercarry: lift(FARMER, 'Walk', '-62 -188 124 194'),
  gobletsquat: lift(GOBLET, 'Bottom', '-52 -188 104 192'), russianswing: lift(kbSwing(false), 'Chest height', '-62 -188 164 192'), americanswing: lift(kbSwing(true), 'Overhead', '-62 -236 164 240'),
  kbsnatch: lift(KBSNATCH, 'Overhead', '-66 -226 146 230'), kbclean: lift(KBCLEAN, 'Rack', '-62 -192 130 196'), getup: lift(GETUP, 'Half kneeling', '-86 -224 196 228'),
  kneedrive: lift(kneeDrive(false), 'Knee up', '-92 -188 158 192'), kneedrivebend: lift(kneeDrive(true), 'Side bend', '-92 -188 158 192'),
  thruster: lift(THRUSTER, 'Bottom', '-52 -236 104 240'),
  cluster: join(lift([...CLEAN.slice(0, 5), { ...CLEAN[5], hold: .1 }], 'Catch', clean.box), lift(steps([[{ ...BOTTOM, name: '' }, 0, .05], ...DRIVE.slice(0, 3), [{ ...OVER, name: 'Lockout' }, .3, .9]]), 'Lockout', '-52 -236 104 240')),
  strictpress: lift(STRICT, 'Lockout', '-52 -236 104 240'), neckpress: lift(NPRESS, 'Lockout', '-52 -236 104 240'),
  neckpushpress: lift(behind(PRESS, 1), 'Lockout', '-52 -236 104 240'), necksplitjerk: lift(behind(JERK, 1), 'Split', jerk.box),
  neckpushjerk: lift(behind(landing(0, 84), 1), 'Catch', '-52 -236 104 240'), neckpowerjerk: lift(behind(landing(4, 81), 1), 'Catch', '-52 -236 104 240'),
  frontsquat: squat(1, .15), pausefrontsquat: squat(1, 2), tempofrontsquat: squat(3, .15),
  cleanjerk: join(clean, after), cleansquatjerk: join(clean, squat(1, .15), after),
  cleanpushjerk: join(clean, from(landing(0, 84), 'Catch', '-52 -236 104 240')),
  powercleanjerk: join(lift(version('clean', 'floor', true), 'Catch', clean.box), after), hangcleanjerk: join(lift(version('clean', 'above'), 'Catch', clean.box), after),
};

const PAUSE = .3, STEP = 30;  // seconds between two rounds; at most one picture per 30 ms
const inBox = new WeakMap();  // box -> its drawing: { box, svg, show, length, on }. The lift editor and Exercises each have a box
const visible = c => c.svg.isConnected && c.box.offsetParent;
// a drawing starts when it comes into view and stops when it is hidden or replaced
const watch = new ResizeObserver(es => { for (const { target } of es) { const c = inBox.get(target); if (c && !c.on && visible(c)) go(c); } });
function go(c) {
  let t = 0, last = performance.now(); c.on = true; c.show(0);
  const tick = at => {
    if (!visible(c)) { c.on = false; return; }
    if (at - last >= STEP) {
      if (!c.box.classList.contains('still')) { t += Math.min(.1, (at - last) / 1000); if (t > c.length + PAUSE) t = 0; c.show(t); }
      last = at;
    }
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}
/** Put a lift in the box. It plays whenever the box is on screen. */
export const play = (box, id) => show(box, LIFTS[id]);
export function show(box, { box: view, poseAt, length, still, kit }) {
  const [x, , w] = view.split(' '), svg = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
  svg.setAttribute('viewBox', view); svg.setAttribute('class', 'fig');
  const at = t => { svg.innerHTML = (kit?.floor === false ? '' : `<path d="M${x} 0h${w}" stroke="#7d8695" stroke-width="1.5"/>`) + (kit?.draw || draw)(poseAt(t), kit); };
  box.replaceChildren(svg); inBox.delete(box);
  if (matchMedia('(prefers-reduced-motion:reduce)').matches) { at(still); return; }
  const c = { box, svg, show: at, length, on: false };
  inBox.set(box, c); at(0); watch.observe(box);
  if (visible(c)) go(c);
}
