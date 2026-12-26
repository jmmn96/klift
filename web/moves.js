// Moving drawings of lifts: the start and the end pose, shown in turn (ADR 0025).
// Built-in exercise name -> file in moves/. A lift is only listed after someone looked at the drawing and it shows
// that lift; leave out a lift rather than show one that is nearly right. Credit and licence: moves/LICENSE.txt.
export const MOVES = {
  'DB Romanian deadlift': '0107', 'Reverse lunge': '0129', 'Walking lunge': '0121', 'Step-up': '0137',
  'DB bench press': '0055', 'Incline DB press': '0061', 'DB shoulder press': '0012', 'Single-arm DB press': '0038',
  'Single-arm DB row': '0024', 'DB curl': '0224', 'Hammer curl': '0227', 'Concentration curl': '0220',
  'Incline DB curl': '0214', 'DB preacher curl': '0237', 'Cross-body hammer curl': '0221',
  '1-arm overhead triceps extension': '0173', 'DB overhead triceps extension': '0198', 'DB skull crusher': '0184',
  'DB kickback': '0204', 'DB lateral raise': '0018', 'DB front raise': '0033', 'Rear delt fly': '0023',
  'DB shrug': '0005',
  'Back squat': '0122', 'Low-bar back squat': '0122', 'Pause back squat': '0122', 'Tempo back squat': '0122',
  'Overhead squat': '0151',
  'Pause overhead squat': '0151', 'Box squat': '0133', 'Zercher squat': '0161', 'Romanian deadlift': '0118',
  'Stiff-leg deadlift': '0099', 'Good morning': '0101', 'Barbell reverse lunge': '0128', 'Bench press': '0042',
  'Close-grip bench press': '0049', 'Incline bench press': '0043', 'Barbell row': '0028', 'EZ-bar curl': '0226',
  'Barbell curl': '0211', 'EZ-bar skull crusher': '0183',
};
/** Lifts Klift draws itself, in one smooth movement (ADR 0027): built-in name -> lift in lifter.js. Same rule: checked by eye. */
export const DRAWN = {
  'Snatch': 'snatch', 'Clean': 'clean', 'Split jerk': 'jerk', 'Clean & jerk': 'cleanjerk', 'Deadlift': 'deadlift',
  'Power snatch': 'powersnatch', 'Hang snatch': 'hangsnatch', 'Hang snatch (knee)': 'hangkneesnatch', 'Hang snatch (below knee)': 'hangbelowsnatch',
  'High-hang snatch': 'highhangsnatch', 'Hang power snatch': 'hangpowersnatch', 'Hang power snatch (below knee)': 'hangbelowpowersnatch',
  'High-hang power snatch': 'highhangpowersnatch',
  'Power clean': 'powerclean', 'Hang clean': 'hangclean', 'Hang clean (knee)': 'hangkneeclean', 'Hang clean (below knee)': 'hangbelowclean',
  'High-hang clean': 'highhangclean', 'Hang power clean': 'hangpowerclean', 'Hang power clean (below knee)': 'hangbelowpowerclean',
  'High-hang power clean': 'highhangpowerclean',
  'Snatch pull': 'snatchpull', 'Snatch high pull': 'snatchhighpull', 'Snatch deadlift': 'snatchdeadlift',
  'Clean pull': 'cleanpull', 'Clean high pull': 'cleanhighpull', 'Clean deadlift': 'cleandeadlift',
  'Push press': 'pushpress', 'Push jerk': 'pushjerk', 'Power jerk': 'powerjerk',
  'Front squat': 'frontsquat', 'Pause front squat': 'pausefrontsquat', 'Tempo front squat': 'tempofrontsquat',
  'Clean & push jerk': 'cleanpushjerk', 'Power clean & jerk': 'powercleanjerk', 'Hang clean & jerk': 'hangcleanjerk',
  'Clean + front squat + jerk': 'cleansquatjerk', 'Thruster': 'thruster', 'Cluster': 'cluster',
  'Block snatch (above knee)': 'blocksnatch', 'Block snatch (below knee)': 'blockbelowsnatch', 'Block power snatch': 'blockpowersnatch',
  'Pause snatch (at knee)': 'pausesnatch',
  'Block clean (above knee)': 'blockclean', 'Block clean (below knee)': 'blockbelowclean', 'Block power clean': 'blockpowerclean',
  'Pause clean (at knee)': 'pauseclean',
  'Strict press': 'strictpress', 'Behind-the-neck press': 'neckpress', 'Behind-the-neck push press': 'neckpushpress',
  'Behind-the-neck push jerk': 'neckpushjerk', 'Behind-the-neck power jerk': 'neckpowerjerk',
  'Behind-the-neck split jerk': 'necksplitjerk',
  'Snatch balance': 'snatchbalance', 'Heaving snatch balance': 'heavingbalance', 'Pressing snatch balance': 'pressingbalance',
  'Drop snatch': 'dropsnatch', 'Sots press': 'sotspress', 'Snatch-grip push press': 'snatchpushpress',
  'Snatch-grip behind-the-neck press': 'snatchneckpress',
  'Muscle snatch': 'musclesnatch', 'Muscle clean': 'muscleclean', 'Tall snatch': 'tallsnatch', 'Tall clean': 'tallclean',
  'Squat jerk': 'squatjerk', 'Jerk from blocks': 'blockjerk', 'Pause jerk (in dip)': 'pausejerk', 'Jerk dip squat': 'jerkdip',
  'Jerk drive': 'jerkdrive', 'Jerk balance': 'jerkbalance', 'Jerk recovery': 'jerkrecovery',
  'Deficit snatch': 'deficitsnatch', 'Deficit clean': 'deficitclean', 'Deficit snatch pull': 'deficitsnatchpull',
  'Deficit clean pull': 'deficitcleanpull', 'Deficit deadlift': 'deficitdeadlift', 'No-feet snatch': 'nofeetsnatch',
  'Snatch-grip RDL': 'snatchrdl', 'Halting snatch deadlift': 'haltingsnatch', 'Halting clean deadlift': 'haltingclean',
  'Split snatch': 'splitsnatch', 'Split clean': 'splitclean', 'Sumo deadlift': 'sumodeadlift',
  'Sumo deadlift high pull': 'sumohighpull', 'Trap bar deadlift': 'trapdeadlift', 'Pendlay row': 'pendlayrow',
  'Reverse curl': 'reversecurl', 'Safety bar squat': 'safetysquat', 'Barbell split squat': 'splitsquat',
  'Front rack lunge': 'frontlunge', 'Overhead walking lunge': 'overheadlunge', 'Hip thrust': 'hipthrust', 'Floor press': 'floorpress',
  'Single-leg RDL': 'singlelegrdl', 'Bulgarian split squat': 'bulgariansquat',
  'Close-grip DB floor press': 'closefloorpress', 'Arnold press': 'arnoldpress', 'DB snatch': 'dbsnatch',
  'DB hang clean & jerk': 'dbhangcleanjerk', 'DB thruster': 'dbthruster', 'Devil press': 'devilpress',
  'Farmer carry': 'farmercarry', 'Goblet squat': 'gobletsquat', 'Kettlebell swing (Russian)': 'russianswing',
  'Kettlebell swing (American)': 'americanswing', 'Kettlebell snatch': 'kbsnatch', 'Kettlebell clean': 'kbclean',
  'Turkish get-up': 'getup', 'KB reverse lunge with knee drive': 'kneedrive',
  'Reverse lunge with knee drive and side bend': 'kneedrivebend',
};
/** Also drawn by Klift: bodyweight, machines, cables and the medicine ball: built-in name -> exercise in gym.js. */
export const GYM = {
  'Air squat': 'airsquat', 'Pistol squat': 'pistol', 'Wall ball': 'wallball', 'Back extension': 'backext', 'Fire hydrant': 'hydrant',
  'Clamshell': 'clamshell', 'Glute bridge': 'glutebridge', 'Single-leg glute bridge': 'bridgeone',
  'Leg press': 'legpress', 'Leg extension': 'legextension', 'Leg curl': 'legcurl', 'Calf raise': 'calfraise',
  'Push-up': 'pushup', 'Close-grip push-up': 'closepushup', 'Handstand push-up': 'hspu', 'Strict handstand push-up': 'hspustrict',
  'Dip': 'dip', 'Ring dip': 'ringdip', 'Machine chest press': 'chestpress', 'Iso-lateral chest press': 'isochest',
  'Iso-lateral incline chest press': 'isoincline',
  'Pull-up': 'pullup', 'Kipping pull-up': 'kippingpullup', 'Butterfly pull-up': 'butterflypullup', 'Chest-to-bar pull-up': 'chesttobar',
  'Weighted pull-up': 'weightedpullup', 'Chin-up': 'chinup', 'Bar muscle-up': 'barmuscleup', 'Ring muscle-up': 'ringmuscleup',
  'Rope climb': 'ropeclimb', 'Ring row': 'ringrow', 'Lat pulldown': 'latpulldown', 'Single-arm lat pulldown': 'latone',
  'Seated cable row': 'cablerow', 'Face pull': 'facepull',
  'Cable curl': 'cablecurl', 'Machine preacher curl': 'preachermachine', 'Machine curl': 'curlmachine',
  'Behind-the-back cable curl': 'behindcurl', 'Triceps pushdown': 'pushdown', 'Single-arm triceps pushdown': 'pushone',
  'Cable overhead triceps extension': 'overheadext', 'Machine triceps extension': 'tricepsmachine', 'Cable lateral raise': 'cablelateral',
  'Toes-to-bar': 'toestobar', 'Knees-to-elbows': 'kneestoelbows', 'GHD sit-up': 'ghdsitup', 'Sit-up': 'situp', 'Hollow rock': 'hollowrock',
  'Plank': 'plank', 'Dead bug': 'deadbug', 'Hanging knee raise': 'kneeraise', 'Cable crunch': 'cablecrunch',
  'Burpee': 'burpee', 'Bar-facing burpee': 'barburpee', 'Box jump': 'boxjump', 'Box jump-over': 'boxover', 'Double-under': 'doubleunder',
  'Wall walk': 'wallwalk',
};
const files = new Map(), bad = new Set();
const code = new Map([...Object.values(DRAWN).map(id => [id, './lifter.js']), ...Object.values(GYM).map(id => [id, './gym.js'])]);
addEventListener('online', () => bad.clear());

/** The drawing for an exercise, or null when there is none (or it could not be loaded). */
export const moveOf = e => { const id = e && !e.custom && (MOVES[e.name] || DRAWN[e.name] || GYM[e.name]); return id && !bad.has(id) ? id : null; };

const load = async id => {
  const r = await fetch(`moves/${id}.svg`);
  if (!r.ok) throw new Error('no drawing');
  const a = new DOMParser().parseFromString(await r.text(), 'image/svg+xml').documentElement, b = a.cloneNode(true);
  if (a.nodeName !== 'svg' || a.children.length !== 2) throw new Error('not a drawing');
  a.lastElementChild.remove(); b.firstElementChild.remove();
  return [a, b];
};
/** Show a drawing in the box. The two poses are separate pictures, so the phone only has to fade them. */
export async function drawMove(box, id, name, onFail) {
  if (box.dataset.id === id) return;
  box.dataset.id = id; box.replaceChildren(); box.classList.remove('still');
  box.setAttribute('aria-label', `${name}: how it is done. Pause or play`);
  try {
    if (!files.has(id)) files.set(id, code.has(id) ? import(code.get(id)) : load(id));
    const got = await files.get(id);
    if (box.dataset.id !== id) return;
    if (code.has(id)) got.play(box, id); else box.replaceChildren(...got.map(n => n.cloneNode(true)));  // copies: two screens can show the same lift
  } catch {
    files.delete(id); bad.add(id);
    if (box.dataset.id === id) { delete box.dataset.id; onFail(); }
  }
}
