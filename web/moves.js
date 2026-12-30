// Moving drawings of lifts: a figure that Klift draws itself, in one smooth movement (ADR 0027 and 0071).
/** Lifts Klift draws itself, in one smooth movement (ADR 0027): built-in name -> lift in lifter.js.
 *  A lift is only listed after someone looked at the drawing: leave one out rather than show one that is nearly right. */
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
  'Front rack lunge': 'frontlunge', 'Hip thrust': 'hipthrust', 'Floor press': 'floorpress',
  'Single-leg RDL': 'singlelegrdl', 'Bulgarian split squat': 'bulgariansquat',
  'Close-grip DB floor press': 'closefloorpress', 'Arnold press': 'arnoldpress', 'DB snatch': 'dbsnatch',
  'DB hang clean & jerk': 'dbhangcleanjerk', 'DB thruster': 'dbthruster', 'Devil press': 'devilpress',
  'Farmer carry': 'farmercarry', 'Goblet squat': 'gobletsquat', 'Kettlebell swing (Russian)': 'russianswing',
  'Kettlebell swing (American)': 'americanswing', 'Kettlebell snatch': 'kbsnatch', 'Kettlebell clean': 'kbclean',
  'Turkish get-up': 'getup', 'KB reverse lunge with knee drive': 'kneedrive',
  'Reverse lunge with knee drive and side bend': 'kneedrivebend',
};
/** The other bar and dumbbell lifts: benches, curls, raises, back squats, lunges and the step-up: built-in name -> lift in weights.js. */
export const WEIGHTS = {
  'DB Romanian deadlift': 'dbrdl', 'Reverse lunge': 'reverselunge', 'Walking lunge': 'walkinglunge', 'Step-up': 'stepup',
  'DB bench press': 'dbbench', 'Incline DB press': 'inclinedbpress', 'DB shoulder press': 'dbshoulderpress', 'Single-arm DB press': 'onedbpress',
  'Single-arm DB row': 'dbrow', 'DB curl': 'dbcurl', 'Hammer curl': 'hammercurl', 'Concentration curl': 'concentrationcurl',
  'Incline DB curl': 'inclinecurl', 'DB preacher curl': 'dbpreacher', 'Cross-body hammer curl': 'crossbodycurl',
  '1-arm overhead triceps extension': 'onetriceps', 'DB overhead triceps extension': 'dbtriceps', 'DB skull crusher': 'dbskull',
  'DB kickback': 'kickback', 'DB lateral raise': 'lateralraise', 'DB front raise': 'frontraise', 'Rear delt fly': 'reardeltfly',
  'DB shrug': 'dbshrug',
  'Back squat': 'backsquat', 'Low-bar back squat': 'lowbarsquat', 'Pause back squat': 'pausebacksquat', 'Tempo back squat': 'tempobacksquat',
  'Overhead squat': 'overheadsquat', 'Pause overhead squat': 'pauseoverheadsquat', 'Box squat': 'boxsquat', 'Zercher squat': 'zerchersquat',
  'Romanian deadlift': 'rdl', 'Stiff-leg deadlift': 'stiffleg', 'Good morning': 'goodmorning',
  'Barbell reverse lunge': 'barbelllunge', 'Overhead walking lunge': 'overheadwalk',
  'Bench press': 'bench', 'Close-grip bench press': 'closebench', 'Incline bench press': 'inclinebench', 'Barbell row': 'barbellrow',
  'EZ-bar curl': 'ezcurl', 'Barbell curl': 'barbellcurl', 'EZ-bar skull crusher': 'ezskull',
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
const code = new Map([...Object.values(DRAWN).map(id => [id, './lifter.js']), ...Object.values(WEIGHTS).map(id => [id, './weights.js']), ...Object.values(GYM).map(id => [id, './gym.js'])]);
addEventListener('online', () => bad.clear());

/** The drawing for an exercise, or null when there is none (or it could not be loaded). */
export const moveOf = e => { const id = e && !e.custom && (DRAWN[e.name] || WEIGHTS[e.name] || GYM[e.name]); return id && !bad.has(id) ? id : null; };

/** Show a drawing in the box. The installed iPhone app calls this and moveOf too: keep their names and arguments (ADR 0032). */
export async function drawMove(box, id, name, onFail) {
  if (box.dataset.id === id) return;
  box.dataset.id = id; box.replaceChildren(); box.classList.remove('still');
  box.setAttribute('aria-label', `${name}: how it is done. Pause or play`);
  try {
    if (!files.has(id)) files.set(id, import(code.get(id)));
    const got = await files.get(id);
    if (box.dataset.id === id) got.play(box, id);
  } catch {
    files.delete(id); bad.add(id);
    if (box.dataset.id === id) { delete box.dataset.id; onFail(); }
  }
}
