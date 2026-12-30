// The bar and dumbbell lifts that are not in lifter.js: benches, curls, raises, squats on the back, lunges and the step-up (ADR 0071).
// The same figure and units as lifter.js: centimetres, y is up, degrees against the clock, 0 is to the right. Key positions as in gym.js.
import { D, FAR, INK, SHOE, SKIN, SNATCH, SUIT, add, draw, lift, limb, n1, part, place, show, steps } from './lifter.js';
import { DARK, EDGE, FORE, PAD, RED, SHIN, STEEL, THIGH, LOWARM, UPARM, UPPER, ball, block, camera, disc, dot, gym, hull, oval, plus, rod, round, seq, slab, solve, space, turned, unit, way, xy } from './gym.js';

// ---- what is in the hand --------------------------------------------------------------------------------------------
const RIM = `fill="${RED}" stroke="${INK}" stroke-width="1.6"`;
// a dumbbell seen from the side, its handle at the angle a
const dumbbell = (c, a, k = 1) => `<g transform="translate(${xy(c)}) rotate(${n1(-a)}) scale(${k})"><rect x="-9" y="-2" width="18" height="4" fill="${STEEL}" stroke="${INK}" stroke-width="1.2"/><rect x="-16" y="-8" width="8.5" height="16" rx="2.5" ${RIM}/><rect x="7.5" y="-8" width="8.5" height="16" rx="2.5" ${RIM}/></g>`;
// seen from its end: the palm faces up, or to the front
const end = c => `<circle cx="${n1(c[0])}" cy="${n1(-c[1])}" r="9" ${RIM}/>` + dot(c, 3.2);
// what each hand holds. near(hand, position) and far: the same for the other arm, behind the body
const holds = (near, far = near, props = {}) => ({ ...props, front: (j, p) => near(j.hand, p, j) + (props.front?.(j, p) || ''), back: (j, p) => (props.back?.(j, p) || '') + (far && j.off ? far(j.off.hand, p, j) : '') });
const ENDS = holds(h => end(h));
const barbell = r => holds(h => disc(h, r), null);
const across = h => dumbbell(h, 0);                                  // palms to each other, arms hanging
const inLine = (h, p) => dumbbell(h, p.fore + 90);                   // hammer grip: the handle stays square to the forearm

// ---- arms -----------------------------------------------------------------------------------------------------------
const arm = (elbow, fore, elen = UPPER, flen = FORE) => ({ elbow, elen, fore, flen });
const HANGS = arm(-92, -88);
const other = ({ elbow, elen, fore, flen }) => ({ elbow2: elbow, elen2: elen, fore2: fore, flen2: flen });
// both arms do the same. The far one is seen a little beside the near one
const both = (keys, d = 6) => keys.map(k => ({ ...k, elbow2: k.elbow + d, elen2: k.elen, fore2: k.fore + d, flen2: k.flen }));
const stand = { hx: 1, hy: 94.6, torso: 90, nx: 0, heel: 0, nup: 0 };

// ---- squats with a bar ----------------------------------------------------------------------------------------------
// the bar lies on the back and turns with it. high: on the neck muscles. low: on the shoulder blades
const turnedBy = (a, t) => ({ ...a, elbow: a.elbow + t - 90, fore: a.fore + t - 90 });
const HIGHBAR = arm(-105, 96, 22, 26.4), LOWBAR = arm(-125, 84, 20, 15.5);
const legs = (shin, thigh, torso, short, more) => ({ shin, thigh, torso, short, nx: 0, heel: 0, nup: 0, ...more });
const onBack = (bar, shin, thigh, torso, short, head = 2) => legs(shin, thigh, torso, short, { head, ...turnedBy(bar, torso) });
const squat = (top, half, bottom, { down = 1.1, wait = .1, name = 'Bottom', props = {} } = {}) => gym(seq({ ...top, hold: .5 }, [down / 2, half], [down / 2, bottom, wait, name], [.5, half], [.55, top, .7]), name, '-52 -190 112 194', holds(h => disc(h), null, props));
const HIGHSQ = [onBack(HIGHBAR, 88, 91, 87, 1, 0), onBack(HIGHBAR, 70, 148, 62, .95), onBack(HIGHBAR, 60, 196, 55, .9)];
const LOWSQ = [onBack(LOWBAR, 88, 91, 82, 1, 0), onBack(LOWBAR, 76, 146, 52, .96, 12), onBack(LOWBAR, 68, 187, 43, .9, 18)];
const backsquat = squat(...HIGHSQ), lowbarsquat = squat(...LOWSQ, {}), pausebacksquat = squat(...HIGHSQ, { wait: 2 }), tempobacksquat = squat(...HIGHSQ, { down: 3 });
// sit back onto the box, shins nearly upright
const boxsquat = squat(HIGHSQ[0], onBack(HIGHBAR, 84, 140, 60, .95, 8), onBack(HIGHBAR, 84, 181, 50, .92, 10), { wait: 1, name: 'On the box', props: { back: () => block(-52, 37, 36, 37, PAD) } });
// Zercher: the bar lies in the bend of the elbows. It is drawn before the near arm, which goes around it
const inCrook = j => disc([j.elb[0] + 4, j.elb[1] + 4.5]);
const ZE = (shin, thigh, torso, short, a) => legs(shin, thigh, torso, short, { ...arm(a, 62, 26, 22), head: 0 });
const zerchersquat = gym(seq({ ...ZE(88, 91, 88, 1, -70), hold: .5 }, [.55, ZE(72, 146, 72, .95, -64)], [.55, ZE(60, 198, 60, .9, -54), .15, 'Bottom'], [.5, ZE(72, 146, 72, .95, -64)], [.55, ZE(88, 91, 88, 1, -70), .7]), 'Bottom', '-56 -188 112 192', { mid: inCrook });
// the overhead squat is the catch of the snatch and the way up from it
const [LOW, RISE, TOP] = [5, 6, 7].map(i => ({ ...SNATCH[i], name: '' }));
const overhead = wait => lift(steps([[{ ...TOP, name: 'Lockout' }, 0, .5], [RISE, .6], [{ ...LOW, name: 'Bottom' }, .6, wait], [RISE, .55], [TOP, .55, .7]]), 'Bottom', '-52 -228 104 232');

// ---- hinges ---------------------------------------------------------------------------------------------------------
const hinge = (hx, hy, torso, head, a) => ({ ...stand, hx, hy, torso, head, ...a });
const hinged = (keys, still, box, props) => gym(seq({ ...keys[0], hold: .5 }, [.7, keys[1]], [.7, keys[2], .25, 'Bottom'], [.6, keys[1]], [.6, keys[0], .6]), still, box, props);
const RDL = [hinge(1, 94.6, 89, 0, HANGS), hinge(-10, 91, 55, 22, arm(-99, -98)), hinge(-19, 86, 24, 42, arm(-103, -101))];
const rdl = hinged(RDL, 'Bottom', '-52 -188 112 192', barbell());
// stiff legs: the knees stay nearly straight, so the hips stay high and the back goes flat to get the bar down
const stiffleg = hinged([RDL[0], hinge(-9, 93, 45, 30, arm(-98, -97)), hinge(-18, 90, -4, 62, arm(-102, -102))], 'Bottom', '-52 -188 120 192', barbell());
const dbrdl = gym(both(seq({ ...RDL[0], hold: .5 }, [.7, RDL[1]], [.7, RDL[2], .25, 'Bottom'], [.6, RDL[1]], [.6, RDL[0], .6]), 7), 'Bottom', '-52 -188 112 192', holds(across));
const GM = (hx, hy, torso, head) => ({ ...stand, hx, hy, torso, head, ...turnedBy(HIGHBAR, torso) });
const goodmorning = hinged([GM(1, 94.6, 88, 0), GM(-12, 91, 52, 24), GM(-25, 85, 14, 52)], 'Bottom', '-64 -188 140 192', barbell());

// ---- lunges ---------------------------------------------------------------------------------------------------------
// near: the leg in front of the body, far: the other one. heel: how far the heel is off the floor, up: the foot in the air
const feet = (nx, heel, nup, fx, fheel, fup) => ({ nx, heel, nup, fx, fheel, fup });
const at = (hx, hy, f, torso = 88) => ({ hx, hy, torso, head: 2, ...f });
const TOGETHER = at(1, 94.6, feet(0, 0, 0, 0, 0, 0));
// back one leg, down, up and the feet together again. Then the other leg
const back = (d, a, b) => { const leg = (s, sh, up) => d === 'near' ? feet(s, sh, up, 0, 0, 0) : feet(0, 0, 0, s, sh, up);
  return [[.45, at(-9, 89, leg(-44, 30, 9))], [.55, at(-30, 50, leg(-86, 56, 0)), .2, a], [.5, at(-9, 89, leg(-42, 36, 9))], [.45, TOGETHER, .3, b]]; };
const LUNGES = seq({ ...TOGETHER, hold: .4 }, ...back('near', 'Bottom', ''), ...back('far', '', ''));
const reverselunge = gym(both(LUNGES.map(k => ({ ...k, ...HANGS }))), 'Bottom', '-100 -188 136 192', holds(across));
const barbelllunge = gym(LUNGES.map(k => ({ ...k, ...turnedBy(HIGHBAR, k.torso) })), 'Bottom', '-100 -190 136 194', barbell());
// walking: the positions are places on the floor, and the view follows with cam. One stride is two marks of the floor
const STRIDE = 92;
const walkKeys = a => {
  const bottom = (x, nearFront) => at(x - 43, 49, nearFront ? feet(x, 0, 0, x - STRIDE, 56, 0) : feet(x - STRIDE, 56, 0, x, 0, 0));
  // from the lunge with one foot at x: up onto it, the back foot comes past it and reaches the next place
  const step = (x, nearFront, name) => { const f = (hx, hy, front, swing, sh, up, cam) => ({ ...at(hx, hy, nearFront ? feet(x, front, 0, swing, sh, up) : feet(swing, sh, up, x, front, 0)), cam });
    return [[.5, f(x - 17, 84, 0, x - 70, 62, 7, x - 27)], [.34, f(x + 1, 94, 0, x - 8, 30, 13, x - 9)], [.34, f(x + 26, 89, 14, x + 66, 4, 9, x + 17)], [.46, { ...bottom(x + STRIDE, !nearFront), cam: x + STRIDE - 46 }, .15, name]]; };
  return seq({ ...bottom(0, true), cam: -46, hold: .15, name: 'Bottom' }, ...step(0, true, ''), ...step(STRIDE, false, '')).map(k => ({ ...k, ...a(k) }));
};
// floor marks that stay where they are while the lifter walks past them
const walking = (keys, still, box, props) => lift(keys, still, box, { ...props, joints: solve, draw: (p, kit) =>
  [-3, -2, -1, 0, 1, 2, 3].map(i => i * 46 - ((p.cam % 46) + 46) % 46).filter(x => x > -80 && x < 70).map(x => `<path d="M${n1(x)} 3.5h16" stroke="#59616e" stroke-width="2"/>`).join('')
  + `<g transform="translate(${n1(-p.cam)} 0)">${draw(p, kit)}</g>` });
const walkinglunge = walking(both(walkKeys(() => HANGS)), 'Bottom', '-76 -188 152 192', holds(across));
const overheadwalk = walking(walkKeys(() => arm(93, 91)), 'Bottom', '-76 -232 152 236', barbell());

// ---- step-up --------------------------------------------------------------------------------------------------------
const BENCH = 44;
const UP = (hx, hy, torso, f) => ({ hx, hy, torso, head: 2, ...f, ...HANGS });
const onTop = 94.6 + BENCH;
const stepup = gym(both(seq({ ...UP(1, 94.6, 89, feet(0, 0, 0, 0, 0, 0)), hold: .5 },
  [.34, UP(0, 93, 86, feet(12, 0, 56, 0, 0, 0))], [.34, UP(8, 91, 80, feet(33, 0, BENCH, 0, 4, 0)), .2, 'Foot on the bench'],
  [.4, UP(19, 107, 76, feet(33, 0, BENCH, 0, 44, 0)), 0, 'Drive'], [.34, UP(30, 128, 84, feet(33, 0, BENCH, 8, 46, 30))], [.3, UP(34, 136, 88, feet(33, 0, BENCH, 17, 20, 56))],
  [.3, UP(34, onTop, 90, feet(33, 0, BENCH, 33, 0, BENCH)), .8, 'Both feet on the bench'],
  [.32, UP(32, 134, 87, feet(33, 0, BENCH, 13, 10, 55))], [.34, UP(22, 118, 80, feet(33, 0, BENCH, -1, 34, 24))], [.45, UP(10, 93, 80, feet(33, 0, BENCH, 0, 4, 0)), .1],
  [.36, UP(2, 93, 86, feet(14, 0, 56, 0, 0, 0))], [.34, UP(1, 94.6, 89, feet(0, 0, 0, 0, 0, 0)), .4])), 'Drive', '-44 -228 128 232',
  holds(across, across, { back: () => block(28, BENCH - 7, 6, BENCH - 7) + block(74, BENCH - 7, 6, BENCH - 7) + block(24, BENCH, 60, 7, PAD) }));

// ---- on a bench -----------------------------------------------------------------------------------------------------
const flatBench = (x = -78, w = 90, top = 42) => block(x + 8, top - 7, 6, top - 7) + block(x + w - 14, top - 7, 6, top - 7) + block(x, top, w, 7, PAD);
const LYING = { hx: 0, hy: 53, torso: 180, head: -88, nx: 32, heel: 0, nup: 0, fx: 38, fheel: 0, fup: 0 };
const press = (body, top, bottom, down = 1) => seq({ ...body, ...top, hold: .5, name: 'Lockout' }, [down, bottom, .35, 'Bottom'], [.7, top, .5, 'Lockout'], [down, bottom, .35], [.7, top, .4]);
const BENCHED = { back: () => flatBench() };
const bench = gym(press(LYING, arm(92, 91), arm(-38, 100, 25, 28)), 'Lockout', '-90 -138 164 142', holds(h => disc(h), null, BENCHED));
const dbbench = gym(both(press(LYING, arm(92, 89), arm(-55, 97, 23, 29)), 7), 'Lockout', '-90 -126 164 130', holds(end, end, BENCHED));
// the back of the bench at an angle, the seat under the hips
const INCLINED = { hx: -6, hy: 52, torso: 138, head: -44, nx: 34, heel: 0, nup: 0, fx: 40, fheel: 0, fup: 0 };
const incline = (torso, hx = -6, hy = 52) => ({ back: () => { const hip = [hx, hy], c = add(add(hip, torso, 30), torso + 90, 14);
  return rod([add(add(hip, torso, 46), torso + 90, 17), [hx - 30, 3]], 5, DARK) + rod([[hx + 8, hy - 16], [hx + 8, 3]], 5, DARK) + rod([[hx - 46, 3], [hx + 24, 3]], 5, DARK) + slab(c, torso, 80, 9) + slab([hx + 6, hy - 13], 10, 30, 8); } });
const inclinebench = gym(press(INCLINED, arm(91, 90), arm(-62, 88, 24, 28)), 'Lockout', '-86 -170 156 174', holds(h => disc(h), null, incline(138)));
const inclinedbpress = gym(both(press(INCLINED, arm(91, 89), arm(-68, 90, 23, 29)), 7), 'Lockout', '-86 -160 156 164', holds(end, end, incline(138)));
// seated, the back against the pad
const SEATED = { hx: -6, hy: 54, torso: 93, head: 0, nx: 32, heel: 0, nup: 0, fx: 38, fheel: 0, fup: 0 };
const upright94 = { back: () => rod([[-21, 40], [-24, 3]], 5, DARK) + rod([[2, 40], [2, 3]], 5, DARK) + rod([[-36, 3], [20, 3]], 5, DARK) + slab(add(add([-6, 54], 94, 27), 184, 14), 94, 54, 8) + slab([0, 41], 8, 34, 8) };
// the elbows go out to the sides, so on the way the upper arm is seen short
const SIDEWAYS = arm(8, 87, 13, 27);
const pressed = (bottom, top) => [[.35, SIDEWAYS], [.35, top, .4, 'Lockout'], [.4, SIDEWAYS], [.4, bottom, .25], [.35, SIDEWAYS], [.35, top, .4], [.4, SIDEWAYS], [.4, bottom, .4]];
const RACKED = arm(-72, 82, 24, 28);
const dbshoulderpress = gym(both(seq({ ...SEATED, ...RACKED, hold: .4 }, ...pressed(RACKED, arm(88, 90))), 9), 'Lockout', '-52 -186 112 190', holds(end, end, upright94));
// one arm at a time, standing, the other hand on the hip
const HIP = other(arm(-118, -28, 26, 20));
const onedbpress = gym(seq({ ...stand, ...HIP, ...RACKED, hold: .4 }, ...pressed(RACKED, arm(87, 91))), 'Lockout', '-52 -222 104 226', holds(end, null));
// lying, the upper arms stay where they are and only the elbows bend
const SKULL = [arm(100, 98), arm(103, 208, UPPER, 27)];
const dbskull = gym(both(press(LYING, SKULL[0], SKULL[1], 1.1), 7), 'Bottom', '-104 -138 178 142', holds(inLine, inLine, BENCHED));

// ---- curls ----------------------------------------------------------------------------------------------------------
// one arm after the other. low and high: the arm that works
const alternate = (body, low, high, far) => { const k = (n, f) => ({ ...n, ...other(f) }), rest = [.8, k(low, low), .15];
  return seq({ ...body, ...k(low, low), hold: .35 }, [.8, k(high, low), .3, 'Top'], rest, [.8, k(low, far), .3], rest); };
const CURLBOX = '-48 -188 104 192';
const dbcurl = gym(alternate(stand, arm(-91, -84), arm(-89, 68), arm(-70, 46)), 'Top', CURLBOX, holds(end));
const hammer = h => (hand, p) => dumbbell(hand, p[h] + 90);
const hammercurl = gym(alternate(stand, arm(-91, -84), arm(-87, 58), arm(-70, 38)), 'Top', CURLBOX, holds(hammer('fore'), hammer('fore2')));
const curled = (body, low, high, still, box, props, name = 'Top') => gym(seq({ ...body, ...low, hold: .4 }, [.8, high, .3, name], [1, low, .25], [.8, high, .3], [1, low, .4]), still, box, props);
const barbellcurl = curled(stand, arm(-91, -76), arm(-86, 64), 'Top', CURLBOX, barbell(17));
// sitting, bent forward, the elbow against the inside of the thigh. The free hand lies on the other knee
const concentrationcurl = curled({ hx: -20, hy: 54, torso: 50, head: 22, nx: 20, heel: 0, nup: 0, fx: 26, fheel: 0, fup: 0, qx: 24, qy: 62 }, arm(-84, -68), arm(-86, 76), 'Top', '-56 -142 112 146',
  holds(end, null, { back: () => flatBench(-48, 46, 42) }));
// sitting back on the incline bench: the arms hang behind the body
const inclinecurl = gym(both(seq({ ...INCLINED, torso: 124, head: -30, ...arm(-93, -88), hold: .4 }, [.9, arm(-94, 54), .3, 'Top'], [1.1, arm(-93, -88), .25], [.9, arm(-94, 54), .3], [1.1, arm(-93, -88), .4]), 8), 'Top', '-78 -160 130 164', holds(end, end, incline(124)));
// the upper arm lies on the slope of the preacher bench
const preacherSeat = { back: j => rod([[36, 3], [36, 52], add(j.elb, -138, 14)], 5, DARK) + rod([[-30, 3], [48, 3]], 5, DARK) + block(-18, 42, 8, 42) + slab([-8, 41], 0, 34, 8), mid: j => slab(add(add(j.sho, -42, 23), -132, 13), -42, 40, 12) };
const dbpreacher = curled({ hx: -14, hy: 54, torso: 78, head: 10, nx: 24, heel: 0, nup: 0, fx: 30, fheel: 0, fup: 0, ...other(arm(-84, -12, 26, 24)) }, arm(-42, -34), arm(-42, 92), 'Top', '-52 -146 116 150', holds(end, null, preacherSeat));

// ---- triceps --------------------------------------------------------------------------------------------------------
// one dumbbell behind the head, the upper arm beside the ear
const BEHIND = arm(100, 244, 27), ALOFT = arm(92, 93, 27);
const onetriceps = gym(seq({ ...stand, head: 8, ...HIP, ...BEHIND, hold: .4, name: 'Bottom' }, [.9, ALOFT, .4, 'Straight'], [1.1, BEHIND, .3], [.9, ALOFT, .4], [1.1, BEHIND, .4]), 'Bottom', '-52 -222 104 226', holds((h, p) => dumbbell(h, p.fore + 90, .9), null));
// both hands under the top of one big dumbbell, which hangs from them
const hung = h => `<g transform="translate(${xy([h[0], h[1] - 11])}) scale(1.15)"><rect x="-2" y="-11" width="4" height="22" fill="${STEEL}" stroke="${INK}" stroke-width="1.1"/><rect x="-10" y="6" width="20" height="9" rx="2.5" ${RIM}/><rect x="-10" y="-17" width="20" height="9" rx="2.5" ${RIM}/></g>`;
const dbtriceps = gym(both(seq({ ...stand, head: 8, ...arm(94, 96, 27), hold: .4 }, [1.1, arm(99, 243, 27), .25, 'Bottom'], [.8, arm(94, 96, 27), .4], [1.1, arm(99, 243, 27), .25], [.8, arm(94, 96, 27), .4]), 3), 'Bottom', '-52 -222 104 226', { mid: j => hung(j.hand) });
// bent over, the upper arm along the back: only the forearm swings back
const KICK = { hx: -12, hy: 87, torso: 16, head: 52, nx: -12, heel: 0, nup: 0, fx: 20, fheel: 0, fup: 0, qx: 15, qy: 58 };
const kickback = curled(KICK, arm(192, -84), arm(194, -167), 'Straight', '-72 -150 144 154', holds(inLine, null), 'Straight');

// ---- shoulders from the side, shrug and row -------------------------------------------------------------------------
const frontraise = gym(both(seq({ ...stand, ...arm(-88, -82), hold: .4 }, [1, arm(2, 8), .3, 'Shoulder height'], [1.1, arm(-88, -82), .25], [1, arm(2, 8), .3], [1.1, arm(-88, -82), .4]), 7), 'Shoulder height', '-48 -188 144 192', ENDS);
const dbshrug = gym(both(seq({ ...stand, ...HANGS, hold: .4 }, [.5, { shrug: 12 }, .7, 'Up'], [.8, { shrug: 0 }, .25], [.5, { shrug: 12 }, .7], [.8, { shrug: 0 }, .4]), 9), 'Up', CURLBOX, holds(across));
// bent over with a still back, the bar from the knees to the belly
const BENT = { hx: -20, hy: 83, torso: 36, head: 32, nx: 0, heel: 0, nup: 0 };
const barbellrow = curled(BENT, arm(-93, -91), arm(-191, -59, 28, 26), 'Belly', '-60 -168 120 172', barbell(), 'Belly');
// one knee and one hand on the bench, the other arm rows the dumbbell to the hip
const ONBENCH = { hx: -16, hy: 91, torso: 8, head: 62, nx: -30, heel: 0, nup: 0, tb: -82, sb: 182, fb: 190, qx: 35, qy: 47 };
const dbrow = curled(ONBENCH, arm(-86, -88), arm(-207, -93, 27, 27), 'Top', '-84 -146 152 150', holds(across, null, { back: () => flatBench(-66, 120, 43) }));

// ---- what goes to the side or lies across: the figure of points in space, as in gym.js ----------------------------------
const SIDE = [1, 0, 0], FRONT = [0, 0, 1];
const norm = v => unit(v);
// a disc or a plate across an axis: the two faces and what is between them
const wheel = (see, c, axis, r, thick) => { const a = norm(axis), u = norm(Math.abs(a[1]) < .9 ? [a[2], 0, -a[0]] : [1, 0, 0]), v = [a[1] * u[2] - a[2] * u[1], a[2] * u[0] - a[0] * u[2], a[0] * u[1] - a[1] * u[0]];
  return hull([-1, 1].flatMap(s => oval(plus(c, a, s * thick / 2), u, v, r, r)).map(see)); };
const faces = (see, c, axis, r, thick, fill, opacity = 1) => `<path d="${wheel(see, c, axis, r, thick)}" fill="${fill}" fill-opacity="${opacity}" stroke="${opacity < 1 ? fill : INK}" stroke-width="${opacity < 1 ? 2.2 : 1.4}" stroke-linejoin="round"/>`;
// which of two points is nearer to us: larger is nearer
const depth = (yaw, p) => p[2] * Math.cos(yaw * D) - p[0] * Math.sin(yaw * D);
const dumbbell3 = (see, yaw, c, axis) => { const a = norm(axis), ends = [plus(c, a, -9), plus(c, a, 9)].sort((p, q) => depth(yaw, p) - depth(yaw, q));
  return faces(see, ends[0], a, 7.5, 7, RED) + rod([see(ends[0]), see(ends[1])], 2.6) + faces(see, ends[1], a, 7.5, 7, RED); };
const floorAt = (see, x0, x1, z) => `<path d="${way([[x0, 0, -z], [x1, 0, -z], [x1, 0, z], [x0, 0, z]].map(see))}Z" fill="#2a303a" stroke="${EDGE}" stroke-width="1.2" stroke-linejoin="round"/>`;
const mix = (a, b, u) => a.map((v, i) => v + (b[i] - v) * u);
// standing, seen a little from the side. arms: [elbow, hand, what the hand holds] for the left and the right
const upright = (see, B, arms, shrug = 0) => {
  const P = [0, 96, 0], N = [0, 144, 0], leg = s => B.leg([s * 9, 94, 0], [s * 11, 51, 3], [s * 12, 9, 0], [s * 15, 4, 15], SKIN, SHOE, SUIT);
  const one = (s, [elb, hand, held]) => { const sho = [s * 17, 141 + shrug, 0]; return B.limbs(sho, elb, hand, UPARM, LOWARM, SKIN) + (held || '') + B.hand(hand); };
  return leg(-1) + leg(1) + B.trunk(P, N, SIDE, FRONT) + B.head(N, [0, 166, 1], SIDE, FRONT) + one(-1, arms[0]) + one(1, arms[1]);
};
// lateral raise: both arms go out to shoulder height
const lateralraise = turned(seq({ open: 9, hold: .4 }, [.9, { open: 88 }, .35, 'Shoulder height'], [1.1, { open: 9 }, .25], [.9, { open: 88 }, .35], [1.1, { open: 9 }, .4]), 'Shoulder height', '-92 -184 184 190', p => {
  const see = camera(-12, 7), B = space(see), a = p.open * D, b = a + 5 * D;
  const one = s => { const elb = [s * (17 + Math.sin(a) * UPPER), 141 - Math.cos(a) * UPPER, 4], hand = [elb[0] + s * Math.sin(b) * FORE, elb[1] - Math.cos(b) * FORE, 11]; return [elb, hand, dumbbell3(see, -12, hand, FRONT)]; };
  return upright(see, B, [one(-1), one(1)]);
}, { floor: false });
// cross-body hammer curl: the dumbbell goes up to the other shoulder, one arm after the other
const crossbodycurl = turned(seq({ r: 0, l: 0, hold: .35 }, [.8, { r: 1 }, .3, 'Top'], [.9, { r: 0 }, .15], [.8, { l: 1 }, .3], [.9, { l: 0 }, .35]), 'Top', '-56 -184 112 190', p => {
  const see = camera(-20, 8), B = space(see);
  const one = (s, u) => { const elb = [s * 19, 113, 2], down = [s * .08, -1, .1], out = [s * -.05, -.25, 1], top = [s * -.74, .56, .38];
    const dir = norm(mix(mix(down, out, u), mix(out, top, u), u)), hand = plus(elb, dir, FORE);
    const axis = norm(mix(FRONT, [s * .6, .8, 0], u)); return [elb, hand, dumbbell3(see, -20, hand, axis)]; };
  return upright(see, B, [one(-1, p.l), one(1, p.r)]);
}, { floor: false });
// rear delt fly: bent over, the arms open like wings
const reardeltfly = turned(seq({ open: 4, hold: .4 }, [.9, { open: 86 }, .4, 'Arms out'], [1.1, { open: 4 }, .25], [.9, { open: 86 }, .4], [1.1, { open: 4 }, .4]), 'Arms out', '-106 -136 204 146', p => {
  const yaw = -40, see = camera(yaw, 12), B = space(see), P = [0, 84, -14], N = [0, 101, 33], F = norm([0, -.94, .33]), a = p.open * D;
  const leg = s => B.leg([s * 9, 82, -14], [s * 12, 47, 3], [s * 13, 9, -9], [s * 15, 4, 8], SKIN, SHOE, SUIT);
  const one = s => { const sho = [s * 17, 101, 31], elb = [sho[0] + s * Math.sin(a) * UPPER, sho[1] - Math.cos(a) * UPPER, 34], hand = [elb[0] + s * Math.sin(a + 5 * D) * FORE, elb[1] - Math.cos(a + 5 * D) * FORE, 37];
    return B.limbs(sho, elb, hand, UPARM, LOWARM, SKIN) + dumbbell3(see, yaw, hand, FRONT) + B.hand(hand); };
  return leg(-1) + leg(1) + B.trunk(P, N, SIDE, F) + B.head(N, [0, 116, 53], SIDE, F) + one(-1) + one(1);
}, { floor: false });
// ---- the EZ bar and the narrow grip can't be seen from the side -------------------------------------------------------
// an EZ bar along the line from a to b (its middle at c): straight ends and a zigzag where the hands are. bend: which way it zigzags
const ezbar = (see, yaw, c, along, bend) => { const pt = ([x, o]) => plus(plus(c, along, x), bend, o), W = [[-34, 0], [-25, 0], [-18, -7], [-8, 2], [0, -5], [8, 2], [18, -7], [25, 0], [34, 0]].map(pt);
  return { far: plate3(see, yaw, pt([-31, 0]), along, -1), rod: rod(W.map(see), 3), near: plate3(see, yaw, pt([31, 0]), along, 1) }; };
const plate3 = (see, yaw, c, along, s, r = 13) => rod([see(plus(c, along, -s * 3)), see(plus(c, along, s * 8))], 3) + faces(see, c, along, r, 6, RED, .45) + faces(see, plus(c, along, s * 1), along, 3.4, 8, STEEL);
const ezcurl = turned(seq({ a: -78, hold: .4 }, [.8, { a: 62 }, .35, 'Top'], [1, { a: -78 }, .25], [.8, { a: 62 }, .35], [1, { a: -78 }, .4]), 'Top', '-72 -184 144 190', p => {
  const yaw = -40, see = camera(yaw, 9), B = space(see), elbow = s => [s * 18, 113, 1], hand = s => plus(elbow(s), [-s * .2, Math.sin(p.a * D), Math.cos(p.a * D)], FORE);
  const bend = [0, -Math.sin((p.a + 90) * D), -Math.cos((p.a + 90) * D)], c = plus(mix(hand(-1), hand(1), .5), bend, 1.8), bar = ezbar(see, yaw, c, SIDE, bend);
  const P = [0, 96, 0], N = [0, 144, 0], leg = s => B.leg([s * 9, 94, 0], [s * 11, 51, 3], [s * 12, 9, 0], [s * 15, 4, 15], SKIN, SHOE, SUIT);
  const one = s => B.limbs([s * 17, 141, 0], elbow(s), hand(s), UPARM, LOWARM, SKIN);
  return bar.far + leg(-1) + leg(1) + B.trunk(P, N, SIDE, FRONT) + B.head(N, [0, 166, 1], SIDE, FRONT) + one(-1) + one(1) + bar.rod + B.hand(hand(-1)) + B.hand(hand(1)) + bar.near;
}, { floor: false });
// on a flat bench along x, the head at the left. across the body is z
const lying = (see, B) => {
  const leg = (s, far) => B.leg([0, 52, s * 9], [31, 53, s * 17], [35, 9, s * 19], [50, 4, s * 21], far ? FAR : SKIN, far ? '#474f5c' : SHOE, far ? '#6f7888' : SUIT);
  const box = (x0, x1, y0, y1, z, fill) => `<path d="${hull([x0, x1].flatMap(x => [y0, y1].flatMap(y => [[x, y, -z], [x, y, z]])).map(see))}" fill="${fill}" stroke="${INK}" stroke-width="1.6" stroke-linejoin="round"/>`;
  const top = `<path d="${way([[-78, 42, -13], [10, 42, -13], [10, 42, 13], [-78, 42, 13]].map(see))}Z" fill="#68748a" stroke="${INK}" stroke-width="1"/>`;
  return { floor: floorAt(see, -96, 62, 34), bench: box(-70, -62, 0, 35, 9, DARK) + box(-4, 4, 0, 35, 9, DARK) + box(-78, 10, 35, 42, 13, PAD) + top,
    legFar: leg(-1, true), legNear: leg(1), body: B.trunk([0, 53, 0], [-50, 54, 0], [0, 0, 1], [0, 1, 0]) + B.head([-50, 54, 0], [-72, 54, 0], [0, 0, 1], [0, 1, 0]) };
};
const lyingArms = (see, B, elbow, hand) => [-1, 1].map(s => ({ arm: B.limbs([-48, 55, s * 17], elbow(s), hand(s), UPARM, LOWARM, SKIN), hand: B.hand(hand(s)) }));
const ezskull = turned(seq({ a: 93, hold: .4 }, [.55, { a: 150 }, 0, 'Halfway'], [.55, { a: 197 }, .3, 'Behind the head'], [.9, { a: 93 }, .4], [1.1, { a: 197 }, .3], [.9, { a: 93 }, .4]), 'Halfway', '-110 -146 186 172', p => {
  const yaw = 27, see = camera(yaw, 15), B = space(see), body = lying(see, B), elbow = s => [-56, 81, s * 15], hand = s => plus(elbow(s), [Math.cos(p.a * D), Math.sin(p.a * D), -s * .18], FORE - 1);
  const [f, n] = lyingArms(see, B, elbow, hand), c = hand(1).map((v, i) => i === 2 ? 0 : v), bar = ezbar(see, yaw, c, FRONT, [Math.sin(p.a * D), -Math.cos(p.a * D), 0]);
  return body.floor + bar.far + body.legFar + body.bench + body.body + f.arm + body.legNear + bar.rod + f.hand + n.arm + n.hand + bar.near;
}, { floor: false });
// the hands a shoulder's width apart or less, the elbows close to the sides
const closebench = turned(seq({ u: 0, hold: .5 }, [1, { u: 1 }, .35, 'Bottom'], [.7, { u: 0 }, .5, 'Lockout'], [1, { u: 1 }, .35], [.7, { u: 0 }, .4]), 'Lockout', '-104 -156 190 188', p => {
  const yaw = 46, see = camera(yaw, 24), B = space(see), body = lying(see, B);
  const elbow = s => mix([-49, 83, s * 14], [-24, 48, s * 23], p.u), hand = s => mix([-49, 112, s * 10], [-33, 74, s * 10], p.u);
  const [f, n] = lyingArms(see, B, elbow, hand), c = mix(hand(-1), hand(1), .5), at = z => plus(c, FRONT, z);
  return body.floor + plate3(see, yaw, at(-58), FRONT, -1, 21.3) + body.legFar + body.bench + body.legNear + body.body + f.arm + n.arm + rod([see(at(-66)), see(at(66))], 3) + f.hand + n.hand + plate3(see, yaw, at(58), FRONT, 1, 21.3);
}, { floor: false });

export const LIFTS = {
  backsquat, lowbarsquat, pausebacksquat, tempobacksquat, boxsquat, zerchersquat, overheadsquat: overhead(.15), pauseoverheadsquat: overhead(2),
  rdl, stiffleg, goodmorning, dbrdl, reverselunge, barbelllunge, walkinglunge, overheadwalk, stepup,
  bench, closebench, inclinebench, dbbench, inclinedbpress, dbshoulderpress, onedbpress, dbskull, ezskull,
  dbcurl, hammercurl, crossbodycurl, barbellcurl, ezcurl, concentrationcurl, inclinecurl, dbpreacher,
  onetriceps, dbtriceps, kickback, frontraise, lateralraise, reardeltfly, dbshrug, barbellrow, dbrow,
};
export const play = (box, id) => show(box, LIFTS[id]);
