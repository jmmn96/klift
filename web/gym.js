// The exercises without a bar, dumbbell or kettlebell: bodyweight, machines, cables and the medicine ball (ADR 0027).
// The same figure as lifter.js, and the same units: centimetres, y is up, degrees against the clock, 0 is to the right.
// Each exercise is a list of key positions (seq) and what belongs to it: a bar, a machine, a wall. Red is the weight, or what moves.
// The owner accepted these 55 without checking them first (#134). Do not change one without showing it.
import { D, FAR, INK, LEN, SHOE, SKIN, SUIT, add, footAt, kneeOf, lift, limb, n1, part, place, show } from './lifter.js';

export const UPPER = 28, FORE = 29;  // upper arm and forearm
const dist = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1]);
const angle = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]) / D;
// a foot in the air, or against something: the toes point to the angle a
const foot = (ank, a) => ({ ank, heel: -a, free: true, ball: place([[13, 2 - LEN.ankle]], ank, a)[0] });
// the elbow between shoulder and hand. side 1: down and back when the hand is in front. flex under 1: the elbow points to us, so the arm looks less bent
const elbowOf = (sho, hand, side, flex) => { const d = dist(sho, hand) || 1, o = Math.sqrt(Math.max(0, (UPPER + FORE) ** 2 - Math.min(d, UPPER + FORE) ** 2)) / 2 * side * flex; return [(sho[0] + hand[0]) / 2 + (hand[1] - sho[1]) / d * o, (sho[1] + hand[1]) / 2 - (hand[0] - sho[0]) / d * o]; };
/** Joints from a position. Each part can be given in the way that fits the exercise:
 *  body: hip hx hy, or shoulder sx sy, or shoulder dx dy from the hand px py (hanging), or nothing: it stands on the leg (shin, thigh);
 *  near leg: thigh and shin angles ta sa with foot fo, or ankle ax ay with foot fo, or on the floor nx heel nup. Far leg: tb sb fb, bx by fb, fx fheel fup;
 *  near arm: hand px py, or rx ry from the shoulder, or angles elbow fore (elen, flen: how long they look). Far arm: qx qy, or elbow2 fore2. */
export function solve(p) {
  const th = LEN.thigh * p.short, has = n => p[n] !== undefined; let hip, sho = has('dx') ? [p.px + p.dx, p.py + p.dy] : has('sx') ? [p.sx, p.sy] : null;
  const leg = (t, s, f, x, y, bx, heel, up) => {
    if (has(t)) { const knee = add(hip, p[t], th), ank = add(knee, p[s], LEN.shin); return { ...foot(ank, p[f]), knee }; }
    const g = has(x) ? foot([p[x], p[y]], p[f]) : has(bx) ? footAt(p[bx], p[heel], p[up] || 0) : null; if (g && hip) g.knee = kneeOf(hip, g.ank, th, LEN.shin); return g;
  };
  if (sho) hip = add(sho, p.torso, -LEN.torso); else if (has('hx')) hip = [p.hx, p.hy];
  const near = leg('ta', 'sa', 'fo', 'ax', 'ay', 'nx', 'heel', 'nup');
  if (!hip) { near.knee = add(near.ank, p.shin, LEN.shin); hip = add(near.knee, p.thigh, th); }
  const far = leg('tb', 'sb', 'fb', 'bx', 'by', 'fx', 'fheel', 'fup'), top = sho || add(hip, p.torso, LEN.torso); sho = add(top, p.torso, p.shrug);
  let hand, elb;
  if (has('fore')) { elb = add(sho, p.elbow, p.elen ?? UPPER); hand = add(elb, p.fore, p.flen ?? FORE); }
  else { hand = has('px') ? [p.px, p.py] : [sho[0] + p.rx, sho[1] + p.ry]; const l = dist(sho, hand), most = UPPER + FORE + 2; if (l > most) hand = add(sho, angle(sho, hand), most);  // an arm doesn't get longer
     elb = elbowOf(sho, hand, p.side, p.flex); }
  let off = null;
  if (has('qx')) off = { hand: [p.qx, p.qy], elb: elbowOf(sho, [p.qx, p.qy], p.side2 ?? p.side, p.flex2 ?? p.flex) };
  else if (has('fore2')) { const e = add(sho, p.elbow2, p.elen2 ?? UPPER); off = { elb: e, hand: add(e, p.fore2, p.flen2 ?? FORE) }; }
  return { ball: near.ball, ank: near.ank, knee: near.knee, near, far, hip, top, sho, elb, hand, bar: hand, off };
}
/** Key positions. Each one says only what changes: [seconds, changes, seconds it stands still, name]. */
export const seq = (first, ...rest) => { let k = { lie: 1, head: 0, shrug: 0, side: 1, flex: 1, short: 1, torso: 90, name: '', ...first, at: 0, hold: first.hold || .4 }; const keys = [k]; for (const [dt, change, hold, name = ''] of rest) { k = { ...k, ...change, name, hold, at: k.at + dt }; keys.push(k); } return keys; };
export const gym = (keys, still, box, props = {}) => lift(keys, still, box, { joints: solve, ...props });

// ---- what stands in the gym ----------------------------------------------------------------------------------------
export const STEEL = '#b9c0ca', RED = '#d7261e', DARK = '#4a525f', EDGE = '#6b7482', PAD = '#566070';
export const xy = p => `${n1(p[0])} ${n1(-p[1])}`, way = P => 'M' + P.map(xy).join('L');
export const rod = (P, w = 3, c = STEEL) => `<path d="${way(P)}" fill="none" stroke="${INK}" stroke-width="${w + 2.4}" stroke-linecap="round" stroke-linejoin="round"/><path d="${way(P)}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linecap="round" stroke-linejoin="round"/>`;
export const wire = (P, c = STEEL, w = 1.6) => `<path d="${way(P)}" fill="none" stroke="${c}" stroke-width="${w}" stroke-linejoin="round"/>`;
export const block = (x, top, w, h, fill = DARK) => `<rect x="${n1(x)}" y="${n1(-top)}" width="${n1(w)}" height="${n1(h)}" rx="2" fill="${fill}" stroke="${EDGE}" stroke-width="1.5"/>`;
// a cushion or a plate with its middle at c, turned to the angle a
export const slab = (c, a, long, thick, fill = PAD) => `<rect x="${n1(-long / 2)}" y="${n1(-thick / 2)}" width="${n1(long)}" height="${n1(thick)}" rx="${n1(Math.min(3, thick / 2))}" transform="translate(${xy(c)}) rotate(${n1(-a)})" fill="${fill}" stroke="${INK}" stroke-width="1.6"/>`;
export const dot = (c, r, fill = STEEL) => `<circle cx="${n1(c[0])}" cy="${n1(-c[1])}" r="${r}" fill="${fill}" stroke="${INK}" stroke-width="1.6"/>`;
export const disc = (c, r = 21.3) => `<circle cx="${n1(c[0])}" cy="${n1(-c[1])}" r="${r}" fill="${RED}" fill-opacity=".2" stroke="${RED}" stroke-width="2.4"/><circle cx="${n1(c[0])}" cy="${n1(-c[1])}" r="${n1(r / 3)}" fill="none" stroke="${RED}" stroke-width="1.6"/>` + dot(c, 3);
const pulley = c => dot(c, 5.5, EDGE) + dot(c, 1.8);
// a weight stack: the red plates go up with the cable
const stack = (x, top, up) => block(x - 11, top, 22, top, '#20242b') + [5, 11, 17].map(y => block(x - 8, y + 5, 16, 5, PAD)).join('') + wire([[x, top - 2], [x, 46 + up]]) + [23, 29, 35, 41].map(y => block(x - 8, y + 5 + up, 16, 5, RED)).join('');
const wall = (x, w = 12, top = 400) => block(x, top, w, top);
const bar = c => dot(c, 3.2);
const ring = (c, top) => wire([[c[0] + (c[0] - top[0]) * -.02, c[1] + 18], top], '#8a94a6', 3) + `<circle cx="${n1(c[0])}" cy="${n1(-c[1] - 9)}" r="9.5" fill="none" stroke="${INK}" stroke-width="5.4"/><circle cx="${n1(c[0])}" cy="${n1(-c[1] - 9)}" r="9.5" fill="none" stroke="${STEEL}" stroke-width="3"/>`;

// ---- standing, sitting -----------------------------------------------------------------------------------------------
export const STAND = { hx: 1, hy: 94.6, torso: 90, nx: 0, heel: 0, nup: 0 }, HANGING = { elbow: -94, fore: -84 }, FRONT = { elbow: 3, fore: 5 };
const SQUAT = { hx: -17, hy: 35.7, torso: 60, short: .92, head: 2 };
const airsquat = gym(seq({ ...STAND, ...HANGING, hold: .5 }, [.55, { hx: -15, hy: 66, torso: 64, short: .96, elbow: -34, fore: -28 }], [.5, { ...SQUAT, ...FRONT }, .2, 'Bottom'], [.45, { hx: -13, hy: 66, torso: 66, short: .96, elbow: -34, fore: -28 }], [.5, { ...STAND, short: 1, ...HANGING }, .5]), 'Bottom', '-56 -188 132 192');
const pistol = gym(seq({ ...STAND, ...HANGING, elbow: -60, fore: -50, tb: -62, sb: -62, fb: 20, hold: .5 }, [.8, { hx: -14, hy: 62, torso: 64, tb: -20, sb: -18, fb: 60, elbow: -20, fore: -14 }], [.7, { hx: -15, hy: 28, torso: 56, tb: 10, sb: 8, fb: 88, ...FRONT, head: 4 }, .25, 'Bottom'],
  [.7, { hx: -13, hy: 62, torso: 64, tb: -20, sb: -18, fb: 60, elbow: -20, fore: -14 }], [.7, { ...STAND, elbow: -60, fore: -50, tb: -62, sb: -62, fb: 20, head: 0 }, .5]), 'Bottom', '-56 -188 148 192');
// the ball has its own place (bx by): it leaves the hands
const BALL = 16, HOLD = { ...STAND, torso: 88, rx: 19, ry: -9, u: 26, v: 138, flex: .8 }, DEEP = { ...SQUAT, torso: 64, u: 28, v: 79 }, THROWN = { hx: 3, hy: 99, heel: 24, torso: 89, rx: 14, ry: 53, u: 25, v: 217, head: -8 };
const wallball = gym(seq({ ...HOLD, hold: .4 }, [.4, { hx: -14, hy: 64, torso: 66, short: .96, u: 26, v: 108 }], [.35, DEEP, .08, 'Bottom'], [.35, { hx: -11, hy: 66, torso: 70, short: .97, u: 27, v: 112 }], [.32, { ...THROWN, short: 1 }, 0, 'Throw'], [.42, { ...STAND, u: 46, v: 270, rx: 16, ry: 52 }],
  [.42, { u: 25, v: 215, head: -6 }], [.32, { ...HOLD, head: 0 }], [.36, { hx: -14, hy: 64, torso: 66, short: .96, u: 26, v: 108 }], [.35, DEEP, .08], [.35, { hx: -11, hy: 66, torso: 70, short: .97, u: 27, v: 112 }], [.32, { ...THROWN, short: 1 }], [.42, { ...STAND, u: 46, v: 270, rx: 16, ry: 52 }], [.42, { u: 25, v: 215, head: -6 }], [.4, { ...HOLD, head: 0 }, .5]),
'Throw', '-56 -298 136 302', { back: (j, p) => wall(62, 14) + block(58, 288, 6, 36, PAD) + `<circle cx="${n1(p.u)}" cy="${n1(-p.v)}" r="${BALL}" fill="${RED}" stroke="${INK}" stroke-width="1.6"/><path d="M${n1(p.u - BALL + 1)} ${n1(-p.v)}q${BALL - 1} 8 ${2 * BALL - 2} 0M${n1(p.u)} ${n1(-p.v - BALL + 1)}q-8 ${BALL - 1} 0 ${2 * BALL - 2}" fill="none" stroke="${INK}" stroke-width="1.1"/>` });
// arms crossed on the chest, whatever way the body points
const crossed = torso => ({ torso, head: 90 - torso, elbow: torso - 146, elen: 25, fore: torso + 14, flen: 21 });
const backext = gym(seq({ hx: 14, hy: 92, ta: 225, sa: 225, fo: -45, ...crossed(45), hold: .6, name: 'Straight' }, [1.1, crossed(-48), .15, 'Bottom'], [.9, crossed(45), .7, 'Straight']), 'Straight', '-84 -164 186 168', {
  back: j => rod([[-62, 3], [40, 3]], 5, DARK) + rod([[-20, 3], [16, 62]], 5, DARK) + rod([[-20, 3], [-52, 14]], 5, DARK) + slab(add(add(j.ank, -135, 12), 135, -2), 135, 34, 5, DARK) + rod([add(j.ank, 135, 9), add(j.ank, -45, 12), [-30, 6]], 3) + slab(add(add(j.hip, 225, 14), -45, 17), 45, 34, 11),
  front: j => dot(add(add(j.ank, 45, 7), 135, 9.5), 6, PAD) });
const calfraise = gym(seq({ nx: 0, nup: 12, heel: 0, shin: 89, thigh: 91, torso: 90, rx: 15, ry: 6, flex: .8, hold: .3 }, [.6, { heel: -24 }, .25, 'Stretch'], [.6, { heel: 36 }, .6, 'Top'], [.8, { heel: -24 }, .2], [.6, { heel: 36 }, .6], [.6, { heel: 0 }, .3]), 'Top', '-52 -212 144 216', {
  back: (j, p) => stack(74, 196, (j.sho[1] - 157) * .9) + rod([[74, 180], [48, 180], [48, 6]], 4, DARK) + block(4, 12, 40, 12) + rod([[48, 172], add(j.sho, 60, 12)], 4),
  front: j => slab([j.sho[0] + 1, j.sho[1] + 9], 8, 26, 8) });
// jumps: the feet have their own places, so one can step down first
const BOX = 60, ARMSUP = { elbow: 40, fore: 60 };
const boxjump = gym(seq({ ...STAND, nx: -22, fx: -22, fheel: 0, fup: 0, hx: -21, ...HANGING, hold: .4 }, [.4, { hx: -36, hy: 72, torso: 48, elbow: -150, fore: -140, head: 6 }, .05, 'Dip'], [.24, { hx: -15, hy: 101, torso: 78, heel: 44, fheel: 44, nup: 3, fup: 3, ...ARMSUP, head: 0 }, 0, 'Jump'],
  [.24, { hx: 16, hy: 136, torso: 62, nx: 14, fx: 14, nup: 70, fup: 70, heel: 14, fheel: 14, elbow: 10, fore: 30 }], [.2, { hx: 24, hy: 114, torso: 54, nx: 40, fx: 40, nup: BOX, fup: BOX, heel: 0, fheel: 0, elbow: -20, fore: 10, head: 4 }, .12, 'Land'], [.45, { hx: 41, hy: 94.6 + BOX, torso: 90, ...HANGING, head: 0 }, .5, 'Stand'],
  [.5, { hx: 30, hy: 140, torso: 78, nx: 10, nup: 40, heel: 20, head: 6 }], [.4, { hx: -2, hy: 89, torso: 74, nx: -22, nup: 0, heel: 14 }], [.4, { hx: -14, hy: 94, torso: 86, fx: 0, fup: 50, fheel: 20, heel: 0 }], [.4, { ...STAND, nx: -22, hx: -21, fx: -22, fup: 0, fheel: 0, head: 0 }, .4]), 'Land', '-78 -246 196 250', { back: () => block(32, BOX, 54, BOX) });
const boxover = gym(seq({ ...STAND, nx: -76, fx: -76, fheel: 0, fup: 0, hx: -75, ...HANGING, hold: .35 }, [.36, { hx: -90, hy: 72, torso: 48, elbow: -150, fore: -140, head: 6 }, .05], [.22, { hx: -70, hy: 101, torso: 76, heel: 44, fheel: 44, nup: 3, fup: 3, ...ARMSUP, head: 0 }], [.22, { hx: -38, hy: 134, torso: 60, nx: -36, fx: -36, nup: 70, fup: 70, heel: 14, fheel: 14, elbow: 10, fore: 30 }],
  [.2, { hx: -26, hy: 108, torso: 50, nx: -12, fx: -12, nup: BOX, fup: BOX, heel: 0, fheel: 0, elbow: -20, fore: 10, head: 6 }, .1, 'On the box'], [.24, { hx: 2, hy: 122, torso: 58, heel: 34, fheel: 34, elbow: -50, fore: -20 }], [.22, { hx: 42, hy: 122, torso: 70, nx: 36, fx: 36, nup: 44, fup: 44, heel: 24, fheel: 24, elbow: -30, fore: 10 }], [.2, { hx: 50, hy: 80, torso: 58, nx: 58, fx: 58, nup: 0, fup: 0, heel: 0, fheel: 0, elbow: -40, fore: -10 }, .08, 'Land'], [.42, { hx: 59, hy: 94.6, torso: 90, ...HANGING, head: 0 }, .6]),
'On the box', '-128 -226 264 230', { back: () => block(-27, BOX, 54, BOX) });
// double-under: two turns of the rope in one jump. turn: where the rope is. It passes under the feet just before and just after the highest point
const jump = n => [[.31, { hy: 117, nup: 23, heel: 34, turn: 90 - 720 * n }, 0, 'Two turns'], [.31, { hy: 91, nup: 0, heel: 12, turn: -270 - 720 * n }]];
const doubleunder = gym(seq({ ...STAND, hy: 92, heel: 8, elbow: -104, elen: 25, fore: -30, flen: 21, turn: 450, hold: .05 }, [.3, { hy: 91, heel: 12, turn: 330 }], [.2, { turn: 210 }], ...jump(0).slice(0, 1).map(([, k, ...m]) => [.27, k, ...m]), ...jump(0).slice(1), ...jump(1), ...jump(2), [.3, { ...STAND, turn: -1910 }, .1]), 'Two turns', '-100 -218 226 222', {
  front: (j, p) => { const a = p.turn, L = Math.min(97, j.hand[1] + 30), side = d => { const m = add(add(j.hand, a, L * .55), a + 90, 16 + d), e = add(j.hand, a, L), c = add(e, a + 90, 10 + d); return `${xy(m)} ${xy(c)} ${xy(e)}`; }; const d = `M${xy(j.hand)}C${side(5)}C${xy(add(add(j.hand, a, L), a + 90, 5))} ${xy(add(add(j.hand, a, L * .55), a + 90, 9))} ${xy(j.hand)}`;
    return `<path d="${d}" fill="none" stroke="${INK}" stroke-width="4"/><path d="${d}" fill="none" stroke="${RED}" stroke-width="2.2"/>`; } });
doubleunder.still -= .12;  // in the air, with the rope on its way to the feet

// ---- on the floor ------------------------------------------------------------------------------------------------------
const FLAT = { sx: -48, sy: 11, torso: 180, head: -86, nx: 32, heel: 0, elbow: -5, fore: -4, hd: 0 };
const LOW = 180, HIGH = 214;
const glutebridge = gym(seq({ ...FLAT, hold: .4 }, [.7, { torso: HIGH }, .7, 'Top'], [.9, { torso: LOW }, .3], [.7, { torso: HIGH }, .7], [.9, { torso: LOW }, .3]), 'Top', '-92 -86 160 90');
const bridgeone = gym(seq({ ...FLAT, tb: 62, sb: 58, fb: 140, hold: .4 }, [.7, { torso: HIGH, tb: 24, sb: 24, fb: 106 }, .7, 'Top'], [.9, { torso: LOW, tb: 62, sb: 58, fb: 140 }, .3], [.7, { torso: HIGH, tb: 24, sb: 24, fb: 106 }, .7], [.9, { torso: LOW, tb: 62, sb: 58, fb: 140 }, .3]), 'Top', '-92 -112 180 116');
// push-up: one straight line that turns on the toes
const line = a => ({ shin: a, thigh: a, torso: a }), PLANK = { nx: -119, heel: 62, nup: 0, ...line(18.6), head: 64, py: 4, hd: 0 };
const pushup = (px, flex) => gym(seq({ ...PLANK, px, flex, hold: .35 }, [.8, { ...line(-.4), head: 74 }, .12, 'Bottom'], [.6, { ...line(18.6), head: 64 }, .35], [.8, { ...line(-.4), head: 74 }, .12], [.6, { ...line(18.6), head: 64 }, .35]), 'Bottom', '-136 -96 208 100');
// against the wall, upside down: the back is to the wall and the heels slide on it
const UPSIDE = { px: 0, py: 4, dx: 2, dy: 57, torso: 268, ta: 88, sa: 88, fo: 128, head: -180, hd: 180 }, HEADDOWN = { dx: 9, dy: 32, torso: 270 };
const WALL = { back: () => wall(20) + block(-34, 3, 54, 3, PAD) };
const hspustrict = gym(seq({ ...UPSIDE, hold: .4 }, [1.1, HEADDOWN, .2, 'Head to the floor'], [1, UPSIDE, .5], [1.1, HEADDOWN, .2], [1, UPSIDE, .4]), 'Head to the floor', '-70 -226 116 230', WALL);
const TUCK = { dx: 8, dy: 32, torso: 264, ta: 196, sa: 66, fo: 96 };
const hspu = gym(seq({ ...UPSIDE, hold: .4 }, [.9, HEADDOWN, .15], [.5, TUCK, .15, 'Knees down'], [.24, { torso: 270, ta: 96, sa: 92, fo: 130, dy: 37 }], [.26, UPSIDE, .5, 'Kick up'], [.9, HEADDOWN, .15], [.5, TUCK, .15], [.24, { torso: 270, ta: 96, sa: 92, fo: 130, dy: 37 }], [.26, UPSIDE, .4]), 'Knees down', '-82 -226 128 230', WALL);
// facing the wall: the hands walk in while the feet walk up. x: the hands, y: the ankles, a: one hand and one foot ahead of the other
const WX = -84, climb = (y, a = 0, long = 131) => { const k = [WX + 16 + Math.max(0, y - 140) * .14, y], s = [k[0] + Math.sqrt(long ** 2 - (y - 60.5) ** 2), 60.5], x = s[0] - 3, t = angle(k, s); return { sx: s[0], sy: s[1], torso: t, px: x + a, py: 4, qx: x - a, qy: 4, ax: k[0], ay: k[1] + a, bx: k[0], by: k[1] - a, fo: t - 112, fb: t - 112, head: 62 - t * .92 }; };
const STEPS = [[54, 0], [84, 8], [114, -8], [140, 8], [162, -7], [180, 5], [195.6, 0, 135.7]].map(s => climb(...s));
const DOWNW = { ...climb(54), sx: WX + 151, sy: 16.5, torso: 0, px: 54, qx: 54, head: 74, fo: -68, fb: -68, ay: 20, by: 20 };
const wallwalk = gym(seq({ ...DOWNW, hd: 0, hold: .4 }, [.55, { ...STEPS[0] }], ...STEPS.slice(1, -1).map(k => [.42, k]), [.45, STEPS.at(-1), .8, 'Chest to the wall'], ...STEPS.slice(1, -1).reverse().map(k => [.34, k]), [.36, STEPS[0]], [.5, DOWNW, .4]), 'Chest to the wall', '-104 -226 208 230', { back: () => wall(WX - 12) });
const LONG = { sx: -50, sy: 12.5, torso: 180, head: -88, nx: 34, heel: 0, elbow: 178, fore: 182, hd: 184 };
const { sx: _x, sy: _y, ...LAID } = LONG;
const situp = gym(seq({ ...LAID, hx: 0, hy: 12, hold: .3 }, [.34, { torso: 166, elbow: 120, fore: 110, hd: 110, head: -70 }], [.4, { torso: 112, elbow: 26, fore: 12, hd: 10, head: -20 }], [.32, { torso: 66, elbow: -34, fore: -28, hd: -28, head: 22 }, .2, 'Touch the feet'], [.5, { torso: 118, elbow: 40, fore: 36, hd: 34, head: -22 }], [.5, { ...LAID, hx: 0, hy: 12 }, .3]), 'Touch the feet', '-122 -122 208 126', { back: () => `<path d="M-34 0Q-20 -9 -8 0Z" fill="${PAD}" stroke="${INK}" stroke-width="1.6"/>` });
// a banana that rocks on its lower back. r: how far it has rocked towards the shoulders
const rock = r => ({ hx: -r * .22, hy: 14 + Math.max(0, r) * .1, torso: 171 + r, ta: 15 + r, sa: 14 + r, fo: 46 + r, elbow: 163 + r, fore: 160 + r, hd: 160 + r, head: -70 - r });
const hollowrock = gym(seq({ ...rock(0), hold: .5, name: 'Hollow' }, ...[1, 2, 3].flatMap(() => [[.34, rock(14)], [.42, rock(-9)]]), [.34, rock(0), .5]), 'Hollow', '-124 -84 242 88');
// on the back: one arm and the other leg go out, just above the floor
const BUG = { ...LAID, hx: 0, hy: 12, nx: undefined, head: -88, ta: 88, sa: 2, fo: 92, tb: 88, sb: 2, fb: 92, elbow: 90, fore: 90, hd: 90, elbow2: 90, fore2: 90 };
const deadbug = gym(seq({ ...BUG, hold: .4 }, [.9, { elbow: 171, fore: 175, hd: 175, tb: 12, sb: 8, fb: 82 }, .35, 'Arm and leg out'], [.9, { ...BUG }, .2], [.9, { elbow2: 171, fore2: 175, ta: 12, sa: 8, fo: 82 }, .35], [.9, { ...BUG }, .4]), 'Arm and leg out', '-124 -88 236 92');
// on the elbows, one straight line. It is a hold: only the breathing moves
const HOLDS = a => ({ nx: -119, heel: 64, nup: 0, shin: a, thigh: a, torso: a }), LIE = { ...HOLDS(7), elbow: -90, fore: 0, hd: 0, head: 88 };
const plank = gym(seq({ ...LIE, hold: 1.2, name: 'Hold' }, [1.2, HOLDS(7.7), .3], [1.2, HOLDS(7), .3], [1.2, HOLDS(7.7), .3], [1.2, HOLDS(7), .6]), 'Hold', '-138 -84 226 88');
// burpee: o is where the feet stand
const burpee = (o, end) => { const at = k => ({ ...k, hx: k.hx + o, nx: k.nx + o }), DOWNH = at({ hx: -22, hy: 40, torso: 24, nx: 0, heel: 14, head: 30, nup: 0 }), PL = at({ hx: -29, hy: 47, torso: 17, nx: -119, heel: 62, head: 60, nup: 0 });
  return [{ ...at(STAND), px: 5 + o, py: 88, hd: -80, hold: .35 }, [.5, { ...DOWNH, px: 17 + o, py: 4, hd: 0 }, .05, 'Hands down'], [.16, at({ hx: -28, hy: 47, nx: -56, nup: 9, heel: 40 })], [.16, PL, .05], [.32, at({ hx: -21.6, hy: 14, torso: 1, nx: -119, head: 74 }), .1, 'Chest down'], [.36, PL], [.16, at({ hx: -28, hy: 52, nx: -56, nup: 9, heel: 40 })], [.18, { ...DOWNH, heel: 10 }], ...end]; };
const burp = gym(seq(...burpee(0, [[.3, { ...STAND, hx: 2, hy: 98, heel: 26, torso: 88, px: 16, py: 176, hd: 80, head: 0 }], [.2, { hy: 116, nup: 15, heel: 44, torso: 90, px: 5, py: 222, hd: 95 }, .06, 'Jump'], [.24, { hy: 90, nup: 0, heel: 8, px: 14, py: 190 }], [.3, { ...STAND, px: 5, py: 88, hd: -80 }, .5]])), 'Hands down', '-140 -238 206 242');
const FROM = -68, OVER = 62;
const barburpee = gym(seq(...burpee(FROM, [[.26, { hx: FROM - 10, hy: 74, torso: 56, nx: FROM, heel: 6, px: FROM - 26, py: 66, hd: -120, head: 8 }], [.22, { hx: FROM + 14, hy: 104, torso: 72, nx: FROM + 8, nup: 10, heel: 48, px: FROM + 46, py: 124, hd: 20, head: 2 }], [.2, { hx: 12, hy: 116, torso: 68, nx: 8, nup: 40, heel: 26, px: 48, py: 128 }, 0, 'Over the bar'], [.24, { hx: OVER - 6, hy: 86, torso: 66, nx: OVER, nup: 0, heel: 0, px: OVER + 34, py: 96, hd: -10 }, .05], [.4, { ...STAND, hx: OVER + 1, nx: OVER, px: OVER + 5, py: 88, hd: -80, head: 0 }, .6]])), 'Chest down', '-208 -216 314 220', { front: () => disc([14, 22.5], 22.5) });

// ---- hanging and on the rings --------------------------------------------------------------------------------------------
const HANG = { dx: -2, dy: -55, torso: 91, ta: -92, sa: -98, fo: -48, flex: .55 };
const RIG = y => ({ back: () => rod([[52, 0], [52, y], [2, y]], 5, DARK), front: () => '', mid: () => bar([0, y]) });
const HB = 230, UP = { dx: -14.5, dy: -3, torso: 99, ta: -86, sa: -96, head: -6 };
const HUNG = { px: 0, py: HB, ...HANG }, RIGBOX = '-62 -272 124 276';
const strict = (up, low) => seq({ ...HUNG, ...low, hold: .4 }, [1, up, .25, 'Top'], [1.1, { ...HANG, head: 0, ...low }, .35], [1, up, .25], [1.1, { ...HANG, head: 0, ...low }, .35]);
const pullup = gym(strict(UP, {}), 'Top', RIGBOX, RIG(HB));
const chinup = gym(strict({ ...UP, dx: -13, dy: -1, torso: 97 }, { flex: 1, dy: -58 }), 'Top', RIGBOX, RIG(HB));
const weighted = gym(strict(UP, {}), 'Top', RIGBOX, { ...RIG(HB), front: j => { const h = [j.hip[0] + 3, j.hip[1] + 3], w = [j.hip[0] + 8, j.hip[1] - 34]; return wire([[h[0] - 9, h[1] + 2], w, [h[0] + 6, h[1] + 1]], STEEL, 2) + disc(w, 13); } });
// kip: chest through (arch), feet in front (hollow), then the hips throw the body up
const ARCH = { flex: .8, dx: 13, dy: -56, torso: 77, ta: -108, sa: -128, fo: -80, head: -4 }, HOLLOW = { dx: -15, dy: -55, torso: 106, ta: -66, sa: -66, fo: -30, head: 4 };
const POP = { dx: -23, dy: -34, torso: 116, ta: -78, sa: -92, fo: -44 }, AWAY = { dx: -29, dy: -24, torso: 100, ta: -76, sa: -78, fo: -34, head: 0 };
const kips = (top, hold = .08) => seq({ ...HUNG, hold: .3 }, [.38, ARCH], [.42, HOLLOW, 0, 'Kip'], [.2, POP], [.24, top, hold, 'Top'], [.24, AWAY], [.36, ARCH], [.4, HOLLOW], [.2, POP], [.24, top, hold], [.24, AWAY], [.36, ARCH], [.42, { ...HOLLOW, dx: -8, torso: 98 }], [.4, { ...HANG, head: 0 }, .4]);
const KIPBOX = '-92 -272 160 276';
const kipping = gym(kips(UP), 'Kip', KIPBOX, RIG(HB)), chest = gym(kips({ ...UP, dx: -15, dy: 7, torso: 110, ta: -80, head: -14 }, .12), 'Top', KIPBOX, RIG(HB));
// butterfly: a circle without a stop. Up behind the bar, chin over it, and down close to it
const FLY = [[.24, { dx: -21, dy: -40, torso: 113, ta: -84, sa: -104, fo: -56 }], [.2, { ...UP, dx: -17, dy: -3, torso: 98, ta: -100, sa: -128 }, 0, 'Top'], [.17, { dx: -7, dy: -22, torso: 88, ta: -104, sa: -132, head: -4 }], [.2, ARCH], [.24, HOLLOW]];
const butterfly = gym(seq({ ...HUNG, hold: .3 }, [.36, ARCH], [.38, HOLLOW], ...FLY, ...FLY, ...FLY, [.4, { ...HANG, head: 0 }, .4]), 'Top', KIPBOX, RIG(HB));
const TOES = { dx: -27, dy: -50, torso: 126, ta: 100, sa: 97, fo: 128, head: 12 };
const toes = gym(seq({ ...HUNG, hold: .3 }, [.38, ARCH], [.36, { ...HOLLOW, torso: 112, ta: -30, sa: -52, fo: 0 }], [.26, TOES, .1, 'Toes to the bar'], [.36, { ...HOLLOW, dx: -10, ta: -60, sa: -64 }], [.34, ARCH], [.36, { ...HOLLOW, torso: 112, ta: -30, sa: -52, fo: 0 }], [.26, TOES, .1], [.36, { ...HOLLOW, dx: -10, ta: -60, sa: -64 }], [.4, { ...HANG, head: 0 }, .4]), 'Toes to the bar', '-84 -272 202 276', RIG(HB));
const KNEES = { dx: -28, dy: -49, torso: 150, ta: 118, sa: -52, fo: 14, head: 14, flex: .3 };
const knees = gym(seq({ ...HUNG, hold: .3 }, [.38, ARCH], [.36, { ...HOLLOW, torso: 112, ta: -20, sa: -96, fo: -30 }], [.26, KNEES, .1, 'Knees to the elbows'], [.36, { ...HOLLOW, dx: -10, ta: -60, sa: -84 }], [.34, ARCH], [.36, { ...HOLLOW, torso: 112, ta: -20, sa: -96, fo: -30 }], [.26, KNEES, .1], [.36, { ...HOLLOW, dx: -10, ta: -60, sa: -84 }], [.4, { ...HANG, head: 0 }, .4]), 'Knees to the elbows', '-84 -272 178 276', RIG(HB));
// the same without a swing, and only until the thighs are past level
const RAISED = { dx: -7, torso: 97, ta: 14, sa: -82, fo: -32 };
const kneeraise = gym(seq({ ...HUNG, hold: .4 }, [.8, RAISED, .3, 'Knees up'], [1.1, HANG, .3], [.8, RAISED, .3], [1.1, HANG, .4]), 'Knees up', '-84 -272 168 276', RIG(HB));
// muscle-up: over the bar, then a dip to straight arms
const MB = 224, SUPPORT = { dx: -5, dy: 56, torso: 84, ta: -92, sa: -96, fo: -50, head: 0 };
const barmu = gym(seq({ ...HUNG, py: MB, hold: .3 }, [.4, ARCH], [.44, { ...HOLLOW, dx: -24, dy: -51, torso: 118, ta: -44, sa: -46 }], [.24, { dx: -36, dy: -20, torso: 128, ta: -72, sa: -84, fo: -40 }], [.2, { dx: -20, dy: 6, torso: 96, ta: -84, sa: -110, head: 8 }], [.18, { dx: 12, dy: 24, torso: 58, ta: -106, sa: -128, head: 16 }, .1, 'Over the bar'], [.5, SUPPORT, .5, 'Support'],
  [.36, { dx: -10, dy: 26, torso: 78, ta: -84, sa: -90 }], [.24, { dx: -30, dy: -14, torso: 100, ta: -74, sa: -78 }], [.34, ARCH], [.4, { ...HOLLOW, dx: -8, torso: 98 }], [.4, { ...HANG, flex: .8 }, .4]), 'Over the bar', '-90 -320 172 324', RIG(MB));
const RINGTOP = y => ({ back: () => '', mid: (j, p) => ring([p.px, p.py], [p.px * .2, y]) });
const ringmu = gym(seq({ ...HUNG, px: 0, py: 216, hold: .4 }, [.4, { ...ARCH, dx: 9 }], [.42, { ...HOLLOW }], [.4, { dx: -17, dy: -14, torso: 116, ta: -70, sa: -80, px: 4 }], [.22, { dx: -4, dy: 10, torso: 84, ta: -92, sa: -112, px: -2, head: 10 }], [.24, { dx: 17, dy: 23, torso: 60, ta: -104, sa: -126, px: -5, head: 14 }, .15, 'Bottom of the dip'], [.6, { ...SUPPORT, dx: 1, torso: 89, px: 0 }, .5, 'Support'],
  [.5, { dx: 14, dy: 25, torso: 64, ta: -102, sa: -122, px: -4 }], [.3, { dx: -8, dy: 4, torso: 92, ta: -88, sa: -100, px: 0 }], [.5, { ...HANG }, .4]), 'Bottom of the dip', '-78 -318 156 322', RINGTOP(330));
const DIPUP = { dx: 1, dy: 57, torso: 88, ta: -84, sa: -146, fo: -110, head: 0 }, DIPLOW = { dx: 19, dy: 23, torso: 66, ta: -88, sa: -158, fo: -120, head: 10 };
const dips = py => seq({ px: 0, py, ...DIPUP, hold: .4 }, [.9, DIPLOW, .15, 'Bottom'], [.7, DIPUP, .4], [.9, DIPLOW, .15], [.7, DIPUP, .4]);
const dip = gym(dips(102), 'Bottom', '-72 -204 144 208', { back: () => rod([[-40, 0], [-40, 100]], 5, DARK) + rod([[40, 0], [40, 100]], 5, DARK), mid: () => rod([[-52, 100], [52, 100]], 4.5) });
const ringdip = gym(dips(104).map((k, i) => ({ ...k, px: i % 2 ? -3 : 0 })), 'Bottom', '-72 -224 144 228', RINGTOP(330));
// rope: b is how high the feet stand. Reach, knees up, stand up on the rope
const RX = 13, perch = (b, o) => ({ ax: 5, ay: 14 + b, fo: -14, bx: 3, by: 20 + b, fb: -30, ...o });
const pullOn = b => [[.4, { px: RX, py: 198 + b, hx: -8, hy: 100 + b, torso: 88 }], [.3, { qx: RX, qy: 186 + b }, .05, 'Reach'], [.5, perch(b + 46, { hx: -22, hy: 98 + b, torso: 76, head: -6 }), .1, 'Knees up'], [.6, { hx: -7, hy: 146 + b, torso: 88, head: 0 }, .1, 'Stand on the rope']];
const ropeclimb = gym(seq({ ...perch(0), hx: -7, hy: 100, torso: 88, px: RX, py: 156, qx: RX, qy: 144, flex: .8, hold: .4 }, ...pullOn(0), ...pullOn(46), [.9, { ...perch(0), hx: -7, hy: 100, px: RX, py: 156, qx: RX, qy: 144 }, .3]), 'Knees up', '-72 -300 144 304', { back: () => `<path d="M${RX} 0V-400" stroke="${INK}" stroke-width="7"/><path d="M${RX} 0V-400" stroke="#a48a63" stroke-width="4.4"/><path d="M${RX} 0V-400" stroke="#7d6746" stroke-width="4.4" stroke-dasharray="2 5"/>` });
const LEAN = { ax: 66, ay: 13, ...line(161), fo: 70, head: -52, px: -44, py: 112 };
const ringrow = gym(seq({ ...LEAN, hold: .4 }, [.8, { ...line(137), fo: 50, head: -38, px: -17, py: 112 }, .25, 'Chest to the rings'], [.9, LEAN, .35], [.8, { ...line(137), fo: 50, head: -38, px: -17 }, .25], [.9, LEAN, .4]), 'Chest to the rings', '-104 -176 208 180', { mid: (j, p) => ring([p.px, p.py], [-30, 260]) });

// ---- machines ------------------------------------------------------------------------------------------------------------------
const chair = (hip, back, h = 12) => block(hip[0] - 4, hip[1] - 14, 8, hip[1] - 14) + slab([hip[0] + 11, hip[1] - 13], 0, 44, 8) + (back ? slab(add(add(hip, back, 30), back + 90, 15), back, 54, 8) : '');
const SIT = { hx: -10, hy: 54, torso: 97, nx: 26, heel: 0 };
const RAIL = 45, SLED = d => { const c = add([0, 34], RAIL, d); return { ax: c[0] - 4, ay: c[1] + 4 }; };
const legpress = gym(seq({ hx: 0, hy: 32, torso: 142, head: -34, fo: 135, ...SLED(83), rx: 38, ry: -34, flex: .6, hold: .5 }, [1.1, SLED(45), .2, 'Bottom'], [.8, SLED(83), .5], [1.1, SLED(45), .2], [.8, SLED(83), .5]), 'Bottom', '-88 -166 232 170', {
  back: j => { const f = add(add(j.ank, 45, 12), 135, 8), low = add(add(f, 45, 8), -45, 24); return rod([[14, 14], [134, 134]], 5, DARK) + rod([[126, 126], [126, 0]], 5, DARK) + rod([[-60, 3], [126, 3]], 5, DARK) + rod([[-30, 3], [-44, 40]], 5, DARK) + slab(add(add([0, 32], 142, 28), 232, 15), 142, 66, 9) + slab([8, 17], 20, 34, 8) + rod([low, add(f, 45, 8)], 5) + rod([add(f, 45, 4), add(f, 45, 26)], 5) + slab(f, 135, 50, 6, PAD); },
  front: j => disc(add(add(add(j.ank, 45, 12), 135, 8), 45, 26), 20) + rod([[30, 26], [40, 36]], 3) });
const kick = a => ({ sa: a, fo: a + 84 });
const legext = gym(seq({ hx: -6, hy: 56, torso: 101, ta: 1, ...kick(-100), rx: 14, ry: -54, flex: .5, head: -4, hold: .4 }, [.8, kick(-4), .4, 'Knees straight'], [1.1, kick(-100), .3], [.8, kick(-4), .4], [1.1, kick(-100), .4]), 'Knees straight', '-84 -146 184 150', {
  back: (j, p) => stack(-58, 116, (p.sa + 100) * .34) + chair([-6, 56], 101) + rod([[30, 44], [30, 3], [-58, 3]], 5, DARK) + rod([[4, 44], [10, 49]], 3),
  front: (j, p) => rod([add(j.knee, p.sa - 90, 9), add(add(j.knee, p.sa, 34), p.sa - 90, 9), add(add(j.knee, p.sa, 34), p.sa + 90, 6)], 3) + dot(add(add(j.knee, p.sa, 34), p.sa + 90, 9.5), 6.5, PAD) + dot(add(j.knee, p.sa - 90, 9), 3) });
const curlLeg = a => ({ sa: a, fo: a + 78 });
const legcurl = gym(seq({ hx: 0, hy: 70, torso: 1, ta: 181, ...curlLeg(182), head: 64, rx: 14, ry: -24, flex: .9, hold: .4 }, [.8, curlLeg(72), .35, 'Heels up'], [1.1, curlLeg(182), .3], [.8, curlLeg(72), .35], [1.1, curlLeg(182), .4]), 'Heels up', '-114 -132 234 136', {
  back: (j, p) => stack(102, 116, (182 - p.sa) * .34) + rod([[-20, 3], [102, 3]], 5, DARK) + rod([[-14, 3], [-14, 54]], 5, DARK) + rod([[44, 3], [44, 54]], 5, DARK) + slab([12, 55], 0, 96, 9) + rod([[58, 50], [66, 44]], 3),
  front: (j, p) => rod([add(j.knee, p.sa + 90, 9), add(add(j.knee, p.sa, 34), p.sa + 90, 8), add(add(j.knee, p.sa, 34), p.sa - 90, 5)], 3) + dot(add(add(j.knee, p.sa, 34), p.sa - 90, 11), 6.5, PAD) + dot(add(j.knee, p.sa + 90, 9), 3) });
const twice = (first, change, name, out = .7, back = 1) => { const start = Object.fromEntries(Object.keys(change).map(k => [k, first[k] ?? 0])); return seq({ hold: .4, ...first }, [out, change, .3, name], [back, start, .25], [out, change, .3], [back, start, .4]); };
const chestpress = gym(twice({ ...SIT, rx: 15, ry: -11, flex: .8 }, { rx: 55, ry: -9 }, 'Arms straight'), 'Arms straight', '-84 -158 166 162', {
  back: j => stack(-60, 146, (j.hand[0] + 1) * .55) + chair([-10, 54], 97) + rod([[-60, 3], [50, 3], [50, 14]], 5, DARK) + rod([[50, 14], [j.hand[0], j.hand[1] - 9]], 4) + dot([50, 14], 4), mid: j => rod([[j.hand[0], j.hand[1] - 9], [j.hand[0], j.hand[1] + 9]], 3.4) });
// two arms, each with its own plates on a horn that turns with it. The far one is drawn a little higher
const arms = (pivot, turn) => { const horn = (q, h) => add(q, angle(q, h) + turn, 42), up = q => [q[0] - 6, q[1] + 6]; return {
  back: j => { const q = up(pivot), h = up(j.hand), w = horn(q, h); return rod([w, q, h], 3.4, '#7d8695') + disc(w, 16); },
  mid: j => rod([horn(pivot, j.hand), pivot, j.hand], 4) + rod([add(j.hand, 90, 8), add(j.hand, -90, 8)], 3.4), front: j => disc(horn(pivot, j.hand), 16) + dot(pivot, 4) }; };
const iso = (keys, still, box, pivot, turn, frame) => { const a = arms(pivot, turn); return gym(keys, still, box, { ...a, back: j => frame + a.back(j) }); };
const isochest = iso(twice({ ...SIT, torso: 100, rx: 17, ry: -12, flex: .8 }, { rx: 55, ry: 8 }, 'Arms straight'), 'Arms straight', '-84 -216 164 220', [-22, 180], 62, rod([[-52, 3], [-52, 180], [-22, 180]], 5, DARK) + rod([[-60, 3], [30, 3]], 5, DARK) + chair([-10, 54], 100));
const isoincline = iso(twice({ ...SIT, hx: -4, hy: 50, torso: 122, head: -20, rx: 21, ry: -3, flex: .8 }, { rx: 37, ry: 43 }, 'Arms straight'), 'Arms straight', '-108 -206 188 210', [-72, 138], 78, rod([[-72, 3], [-72, 138]], 5, DARK) + rod([[-78, 3], [30, 3]], 5, DARK) + chair([-4, 50], 122));
// a cable goes from the stack over a pulley to the hand
const rise = (j, from, zero, k = .7) => Math.max(0, (dist(j.hand, from) - zero) * k);
const KNEEPAD = [20, 71];
const pulldown = (first, change, one) => gym(twice({ ...SIT, hx: -14, hy: 54, torso: 94, nx: 20, flex: .8, ...first }, change, 'Bar to the chest', .9, 1.1), 'Bar to the chest', '-72 -234 150 238', {
  back: j => stack(56, 224, rise(j, [2, 220], 62)) + rod([[56, 224], [2, 226]], 5, DARK) + rod([[44, 3], [-30, 3]], 5, DARK) + rod([[44, 58], [KNEEPAD[0], 58], KNEEPAD], 4, DARK) + chair([-14, 54]) + pulley([2, 220]) + wire([[2, 220], j.hand]), front: () => dot(KNEEPAD, 7, PAD), mid: j => one ? rod([[j.hand[0] - 5, j.hand[1]], [j.hand[0] + 5, j.hand[1]]], 3) : bar(j.hand) });
const latpulldown = pulldown({ rx: 12, ry: 55 }, { rx: 17, ry: -3, torso: 105, head: -8 });
const latone = pulldown({ rx: 12, ry: 55, qx: 10, qy: 66 }, { rx: 14, ry: -8, torso: 98, head: -4 }, true);
const cablerow = gym(twice({ hx: -26, hy: 42, torso: 80, ax: 50, ay: 46, fo: 80, px: 39, py: 74 }, { torso: 95, px: -13, py: 62 }, 'Handle to the belly', .8, 1), 'Handle to the belly', '-84 -146 194 150', {
  back: j => stack(94, 134, rise(j, [82, 62], 41, .55)) + pulley([80, 62]) + rod([[94, 3], [-50, 3]], 5, DARK) + rod([[-30, 3], [-30, 26]], 5, DARK) + rod([[30, 3], [30, 26]], 5, DARK) + slab([-8, 29], 0, 86, 7) + rod([[60, 3], [60, 26]], 4, DARK) + slab([61, 46], 82, 40, 5, DARK) + wire([[80, 62], [j.hand[0] + 7, j.hand[1]]]), mid: j => rod([[j.hand[0] + 7, j.hand[1]], [j.hand[0], j.hand[1] + 6], [j.hand[0], j.hand[1] - 6], [j.hand[0] + 7, j.hand[1]]], 2.4) });
// a cable tower: x of the stack, height of the pulley, which side it is on. zero: the cable when the weight rests
const tower = (x, py, zero, end = () => '', tip = 0) => { const s = x > 0 ? -1 : 1, P = [x + s * 16, py], hold = j => [j.hand[0] - s * tip, j.hand[1]]; return { back: j => stack(x, 212, rise(j, P, zero)) + rod([[x + s * 10, py], P], 4, DARK) + pulley(P), mid: j => wire([P, tip ? hold(j) : j.hand]) + end(j), front: () => '' }; };
const straightBar = j => bar(j.hand), grip = j => rod([add(j.hand, 90, 5), add(j.hand, -90, 5)], 3), rope = j => rod([[j.hand[0] + 9, j.hand[1]], add(j.hand, 80, 3)], 2.6, '#a48a63');
const SPLIT = { hx: -2, hy: 91, nx: -20, heel: 12, nup: 0, fx: 14, fheel: 0, fup: 0 }, TOWER = '-56 -218 152 222';
const facepull = gym(twice({ ...SPLIT, torso: 88, rx: 54, ry: 16, flex: .25, side: -1 }, { rx: 9, ry: 17, flex: .62, torso: 95, head: -2 }, 'Hands beside the face', .8, 1), 'Hands beside the face', '-60 -218 172 222', tower(96, 168, 20, rope, 10));
const REST = { elbow2: -96, fore2: -82 };
const cablecurl = gym(twice({ ...STAND, ...REST, elbow: -88, fore: -72 }, { fore: 62 }, 'Top', .8, 1), 'Top', '-56 -218 152 222', tower(78, 16, 82, grip));
const behindcurl = gym(twice({ ...SPLIT, nx: -8, fx: 16, heel: 0, hx: 6, torso: 87, ...REST, elbow: -124, fore: -116 }, { elbow: -104, fore: 44 }, 'Top', .9, 1.1), 'Top', '-110 -218 162 222', tower(-92, 30, 48, grip));
const PUSH = { hx: -5, hy: 93, torso: 80, nx: 0, heel: 0, elbow: -98, fore: 44, head: 6 };
const pushdown = gym(twice(PUSH, { fore: -76 }, 'Elbows straight', .7, .9), 'Elbows straight', '-56 -218 142 222', tower(64, 204, 66, straightBar));
const pushone = gym(twice({ ...PUSH, elbow2: -128, elen2: 24, fore2: -28, flen2: 20 }, { fore: -76 }, 'Elbow straight', .7, .9), 'Elbow straight', '-56 -218 142 222', tower(64, 204, 66, grip));
const overheadext = gym(twice({ hx: -4, hy: 87, torso: 66, nx: -34, heel: 34, nup: 0, fx: 22, fheel: 0, fup: 0, elbow: 42, elen: 27, fore: 152, head: 16 }, { fore: 24, elbow: 34 }, 'Elbows straight', .8, 1), 'Elbows straight', '-112 -218 192 222', { ...tower(-94, 168, 88), mid: () => '', front: j => wire([[-78, 168], add(j.hand, 176, 9)]) + rod([add(j.hand, 176, 9), j.hand], 2.6, '#a48a63') });
// kneeling with the rope beside the head: the elbows go to the knees
const cablecrunch = gym(twice({ hx: -12, hy: 49, ta: -90, sa: 160, fo: -92, torso: 80, rx: 12, ry: 14, flex: .9, side: 1, head: 4 }, { hx: -27, hy: 46.5, ta: -70, torso: -8, rx: 17, ry: -11, head: 40 }, 'Elbows to the knees', .8, 1), 'Elbows to the knees', '-84 -218 180 222', tower(78, 190, 92, rope));
// a lever that turns at the elbow: arm curl and triceps machines. rest: the angle of the cushion under the upper arms
const lever = (rest, up) => ({ back: (j, p) => stack(74, 150, up(p)) + rod([[74, 3], [-30, 3]], 5, DARK) + chair([-14, 54]) + rod([[34, 3], [34, 66], add(j.elb, rest - 90, 12)], 5, DARK) + slab(add(add(j.sho, rest, 21), rest - 90, 12), rest, 34, 9), mid: (j, p) => rod([add(j.elb, rest - 90, 4), add(j.hand, p.fore, 3)], 3.4) + rod([add(j.hand, p.fore + 90, 6), add(j.hand, p.fore - 90, 6)], 3), front: j => dot(j.elb, 3.4) });
const ARMS = { ...SIT, hx: -14, nx: 22 }, ARMBOX = '-60 -164 152 168';
const preacher = gym(twice({ ...ARMS, torso: 80, elbow: -42, fore: -32, head: 10 }, { fore: 96 }, 'Top', .8, 1.1), 'Top', ARMBOX, lever(-42, p => (p.fore + 32) * .32));
const curlmachine = gym(twice({ ...ARMS, torso: 88, elbow: -8, fore: 6, head: 4 }, { fore: 124 }, 'Top', .8, 1.1), 'Top', ARMBOX, lever(-8, p => (p.fore - 6) * .32));
const tricepsmachine = gym(twice({ ...ARMS, torso: 86, elbow: -30, fore: 92, head: 6 }, { fore: -28 }, 'Elbows straight', .8, 1), 'Elbows straight', ARMBOX, lever(-30, p => (92 - p.fore) * .32));
// GHD: the hips on the cushion, the feet between the rollers
const ghd = gym(twice({ hx: -4, hy: 104, torso: 208, ta: -4, sa: -8, fo: 84, elbow: 204, fore: 206, hd: 206, head: -116 }, { torso: 62, elbow: -20, fore: -24, hd: -24, head: 24 }, 'Touch the feet', 1, 1.1), 'Touch the feet', '-126 -214 240 218', {
  back: j => rod([[-36, 3], [96, 3]], 5, DARK) + rod([[6, 3], [6, 74]], 6, DARK) + rod([[84, 3], [84, 78]], 6, DARK) + slab([96, 96], 88, 42, 5, DARK) + rod([[84, 78], [96, 78]], 5, DARK) + `<path d="M-12 -92Q-14 -72 6 -72Q26 -72 28 -92Z" fill="${PAD}" stroke="${INK}" stroke-width="1.6"/>`, front: j => dot(add(j.ank, 92, 11), 6.5, PAD) + dot(add(j.ank, -92, 13), 6.5, PAD) });

// ---- to the side -----------------------------------------------------------------------------------------------------------------
// These can't be seen from the side, so here the figure is made of points in space [right, up, to us], seen from the angles yaw and pitch.
export const plus = (a, b, k = 1) => a.map((v, i) => v + b[i] * k), unit = a => { const l = Math.hypot(...a) || 1; return a.map(v => v / l); };
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
export const camera = (yaw, pitch) => { const [c, s, k, l] = [Math.cos(yaw * D), Math.sin(yaw * D), Math.cos(pitch * D), Math.sin(pitch * D)]; return ([x, y, z]) => [x * c + z * s, y * k - (z * c - x * s) * l]; };
const TURN = [...Array(28)].map((_, i) => [Math.cos(i * Math.PI / 14), Math.sin(i * Math.PI / 14)]);
// the outline around points
export const hull = P => { const S = P.slice().sort((a, b) => a[0] - b[0] || a[1] - b[1]), half = L => { const h = []; for (const q of L) { while (h.length > 1 && (h.at(-1)[0] - h.at(-2)[0]) * (q[1] - h.at(-2)[1]) - (h.at(-1)[1] - h.at(-2)[1]) * (q[0] - h.at(-2)[0]) <= 0) h.pop(); h.push(q); } return h.slice(0, -1); }; return way([...half(S), ...half(S.reverse())]) + 'Z'; };
export const oval = (c, u, v, ru, rv) => TURN.map(([a, b]) => plus(plus(c, u, a * ru), v, b * rv));
export const ball = (c, u, v, w, ru, rv, rw) => [...oval(c, u, v, ru, rv), ...oval(c, u, w, ru, rw), ...oval(c, v, w, rv, rw), ...[-.8, -.5, .5, .8].flatMap(k => { const q = Math.sqrt(1 - k * k); return oval(plus(c, w, rw * k), u, v, ru * q, rv * q); })];
export const round = R => [R.map(([t, r]) => [t, r]), R.map(([t, r]) => [t, r])];
export const [THIGH, SHIN, UPARM, LOWARM] = [[[-.08, 7], [.1, 10], [.35, 9.6], [.75, 7], [1.03, 5]], [[-.06, 4.4], [.08, 5.8], [.28, 6.6], [.6, 5], [1, 3.8]], [[-.1, 4], [.04, 6.6], [.3, 6.4], [.7, 5.2], [1.03, 4.4]], [[-.08, 3.8], [.12, 5], [.4, 4.7], [.8, 3.4], [1, 3]]].map(round);
/** Pieces of a body in space, each a picture. see: the camera. P, N: the middle of the hips and of the shoulders. S: across the body, F: to the front. */
export const space = see => {
  const tube = (a, b, R, fill) => part([limb(see(a), see(b), ...R)], fill);
  return {
    limbs: (a, m, b, R1, R2, fill) => part([limb(see(m), see(b), ...R2), limb(see(a), see(m), ...R1)], fill), tube,
    leg: (hip, knee, ank, toes, fill, shoe, suit) => tube(knee, ank, SHIN, fill) + part([hull([...ball(plus(ank, unit(plus(toes, ank, -1)), -4), [1, 0, 0], [0, 1, 0], [0, 0, 1], 5, 5, 5), ...ball(plus(ank, unit(plus(toes, ank, -1)), 5), [1, 0, 0], [0, 1, 0], [0, 0, 1], 4.6, 4.6, 4.6), ...ball(toes, [1, 0, 0], [0, 1, 0], [0, 0, 1], 3, 3, 3)].map(see))], shoe) + tube(hip, knee, THIGH, fill) + part([limb(see(hip), see(plus(hip, plus(knee, hip, -1), .56)), ...round([[-.1, 8], [.2, 10.6], [.6, 10.4], [1, 9.4]]))], suit),
    // half the width and half the depth from the hips to the neck, rounded off between the numbers
    trunk: (P, N, S, F) => { const T = [[-.24, 8, 6], [-.04, 15.5, 10.5], [.16, 16, 11], [.45, 13.5, 9.5], [.75, 16.5, 11], [.95, 17.5, 9], [1.1, 9, 6]], mix = (i, u, c) => { const q = u * u * (3 - 2 * u); return T[i][c] + (T[i + 1][c] - T[i][c]) * (c ? q : u); };
      const R = T.slice(1).flatMap((_, i) => [0, .25, .5, .75, ...(i === T.length - 2 ? [1] : [])].map(u => oval(plus(P, plus(N, P, -1), mix(i, u, 0)), S, F, mix(i, u, 1), mix(i, u, 2)).map(see))); return part(R.slice(1).map((q, i) => hull([...R[i], ...q])), SUIT); },
    head: (N, H, S, F) => { const U = unit(plus(H, N, -1)); return tube(plus(N, U, 2), plus(H, U, -4), round([[0, 6], [.5, 5.4], [1, 5.4]]), SKIN) + part([hull([...ball(plus(H, U, 1.5), S, F, U, 7.6, 9, 9.5), ...ball(plus(H, U, -5), S, F, U, 5.4, 8, 6)].map(see)), hull(ball(plus(plus(H, F, 8.6), U, -1.5), S, F, U, 1.7, 2.4, 3).map(see))], SKIN); },
    hand: (c, fill = SKIN) => part([hull(ball(c, [1, 0, 0], [0, 1, 0], [0, 0, 1], 4, 4, 4).map(see))], fill),
  };
};
export const turned = (keys, still, box, draw, props) => lift(keys, still, box, { joints: solve, draw, ...props });
const mat = (see, x, w, z) => `<path d="${way([[x, 0, -z], [x + w, 0, -z], [x + w, 0, z], [x, 0, z]].map(see))}Z" fill="#2a303a" stroke="${EDGE}" stroke-width="1.2" stroke-linejoin="round"/>`;
// the elbow or knee between a and b, bending towards the direction to
const bend3 = (a, b, l1, l2, to) => { const v = plus(b, a, -1), d = Math.min(Math.hypot(...v), l1 + l2 - .01), u = unit(v), x = (l1 * l1 - l2 * l2 + d * d) / (2 * d), w = plus(to, u, -(to[0] * u[0] + to[1] * u[1] + to[2] * u[2])); return plus(plus(a, u, x), unit(w), Math.sqrt(Math.max(0, l1 * l1 - x * x))); };
// from the front, a little turned. open: the angle of the arm from straight down
const cablelateral = turned(seq({ open: 8, hold: .4 }, [.9, { open: 88 }, .3, 'Shoulder height'], [1.1, { open: 8 }, .3], [.9, { open: 88 }, .3], [1.1, { open: 8 }, .4]), 'Shoulder height', '-104 -216 196 220', p => {
  const see = camera(-14, 4), B = space(see), P = [0, 96, 0], N = [0, 144, 0], S = [1, 0, 0], F = [0, 0, 1], leg = s => B.leg([s * 9, 94, 0], [s * 11, 51, 3], [s * 12, 9, 0], [s * 15, 4, 15], SKIN, SHOE, SUIT);
  const a = (p.open - 90) * D, sho = [17, 141, 0], elb = [17 + Math.cos(a) * UPPER, 141 + Math.sin(a) * UPPER, 4], b = a + 6 * D, hand = [elb[0] + Math.cos(b) * FORE, elb[1] + Math.sin(b) * FORE, 11], from = [-74, 14, 11], h = see(hand);
  return stack(-90, 206, (dist(see(from), h) - 118) * .5) + rod([[-90, see(from)[1]], see(from)], 4, DARK) + leg(-1) + leg(1) + B.trunk(P, N, S, F) + B.head(N, [0, 166, 1], S, F) + B.hand([-19, 101, 14]) + B.limbs([-17, 141, 0], [-26, 115, -2], [-19, 101, 12], UPARM, LOWARM, SKIN) + pulley(see(from)) + wire([see(from), h]) + rod([add(h, 100, 6), add(h, -80, 6)], 3) + B.hand(hand) + B.limbs(sho, elb, hand, UPARM, LOWARM, SKIN);
});
// on hands and knees, seen from the front corner: the near knee opens to the side
const hydrant = turned(seq({ open: 0, hold: .4 }, [.8, { open: 74 }, .35, 'Knee to the side'], [.9, { open: 0 }, .25], [.8, { open: 74 }, .35], [.9, { open: 0 }, .4]), 'Knee to the side', '-90 -88 184 130', p => {
  const see = camera(-46, 13), B = space(see), P = [0, 50, 0], N = [49, 56, 0], S = [0, 0, 1], F = [.12, -1, 0], a = p.open * D;
  const leg = (s, c, ...f) => { const hip = [0, 48, s * 9], knee = plus(hip, [0, -Math.cos(c), Math.sin(c) * s], LEN.thigh), ank = plus(knee, [-1, .02, 0], LEN.shin); return B.leg(hip, knee, ank, plus(ank, [-13, c ? -4 : -2, 0]), ...f); };
  const arm = (s, fill) => { const sho = [49, 54, s * 16], hand = [52, 4, s * 17]; return B.hand([55, 3.4, s * 17], fill) + B.limbs(sho, [49, 29, s * 19], hand, UPARM, LOWARM, fill); };
  return mat(see, -76, 160, 42) + leg(-1, 0, FAR, '#474f5c', '#6f7888') + arm(-1, FAR) + B.trunk(P, N, S, F) + leg(1, a, SKIN, SHOE, SUIT) + arm(1, SKIN) + B.head(N, [71, 58, 0], S, F);
}, { floor: false });
// lying on the side with the front to us: the feet stay together and the top knee opens
const clamshell = turned(seq({ open: 8, hold: .4 }, [.8, { open: 66 }, .4, 'Knee open'], [.9, { open: 8 }, .25], [.8, { open: 66 }, .4], [.9, { open: 8 }, .4]), 'Knee open', '-122 -82 204 116', p => {
  const see = camera(8, 22), B = space(see), P = [0, 17, 0], N = [-50, 19, 0], S = [0, 1, 0], F = [0, 0, 1], low = [2, 8, 2], high = [2, 26, 2], down = [48, 5, -4], up = [48, 15, -4], a = p.open * D;
  const bottom = B.leg(low, bend3(low, down, LEN.thigh, LEN.shin, [0, 0, 1]), down, plus(down, [12, 0, 8]), FAR, '#474f5c', '#6f7888'), top = B.leg(high, bend3(high, up, LEN.thigh, LEN.shin, [0, Math.sin(a), Math.cos(a)]), up, plus(up, [12, 0, 8]), SKIN, SHOE, SUIT);
  return mat(see, -112, 184, 42) + B.hand([-103, 5, 6], FAR) + B.limbs([-50, 6, 2], [-76, 4, 2], [-100, 5, 6], UPARM, LOWARM, FAR) + bottom + B.trunk(P, N, S, F) + B.head(N, [-73, 17, 3], S, F) + top + B.hand([-22, 4, 27]) + B.limbs([-49, 33, 2], [-44, 17, 24], [-24, 5, 26], UPARM, LOWARM, SKIN);
}, { floor: false });

export const LIFTS = {
  airsquat, pistol, wallball, backext, calfraise, boxjump, boxover, doubleunder, hydrant, clamshell, cablelateral, glutebridge, bridgeone, pushup: pushup(22, .6), closepushup: pushup(13, 1), hspustrict, hspu, wallwalk, situp, hollowrock, plank, deadbug, burpee: burp, barburpee,
  pullup, chinup, weightedpullup: weighted, kippingpullup: kipping, chesttobar: chest, butterflypullup: butterfly, toestobar: toes, kneestoelbows: knees, kneeraise, barmuscleup: barmu, ringmuscleup: ringmu, dip, ringdip, ropeclimb, ringrow,
  legpress, legextension: legext, legcurl, chestpress, isochest, isoincline, latpulldown, latone, cablerow, facepull, cablecurl, behindcurl, pushdown, pushone, overheadext, cablecrunch, preachermachine: preacher, curlmachine, tricepsmachine, ghdsitup: ghd,
};
export const play = (box, id) => show(box, LIFTS[id]);
