// Muscle map: an original, simplified body drawing (ADR 0014). No third-party art.
// One half of the body is drawn (x < 100) and mirrored. Regions carry data-m="<muscle key>".
// Colours are set as SVG attributes, which the CSP allows (it blocks inline styles).

export const MUSCLES = [
  ['chest', 'Chest'], ['front_delts', 'Front delts'], ['side_delts', 'Side delts'], ['rear_delts', 'Rear delts'],
  ['traps', 'Traps'], ['lats', 'Lats'], ['upper_back', 'Upper back'], ['lower_back', 'Lower back'],
  ['biceps', 'Biceps'], ['triceps', 'Triceps'], ['forearms', 'Forearms'], ['abs', 'Abs'], ['obliques', 'Obliques'],
  ['glutes', 'Glutes'], ['quads', 'Quads'], ['hamstrings', 'Hamstrings'], ['adductors', 'Adductors'], ['calves', 'Calves'],
];
export const LABEL = Object.fromEntries(MUSCLES);

// Skin under the muscles: limbs as thick round-capped lines, torso as a shape. Left half only.
const SKIN_UP = '<path d="M92 44 L92 60 Q76 64 62 67 Q44 70 41 86 Q40 100 44 118 L62 110 Q66 150 68 204 Q62 216 62 232 L98 234 L98 44 Z"/>' +
  '<line x1="51" y1="96" x2="50" y2="164" stroke-width="20"/><line x1="49" y1="172" x2="47" y2="228" stroke-width="15"/>' +
  '<ellipse cx="47" cy="241" rx="6" ry="11"/>';
const SKIN_LOW = '<line x1="76" y1="226" x2="76" y2="318" stroke-width="30"/><line x1="76" y1="334" x2="76" y2="408" stroke-width="19"/>' +
  '<ellipse cx="76" cy="326" rx="10" ry="9"/><ellipse cx="74" cy="419" rx="10" ry="6"/>';
const HEAD = '<ellipse cx="100" cy="28" rx="16" ry="20"/><rect x="92" y="40" width="16" height="24" rx="4"/>';

// [muscle, path] for the left half. Shared shapes first.
const SIDE_DELT = 'M64 69 Q48 70 41 86 Q39 104 46 122 Q47 100 52 86 Q56 74 64 69 Z';
const FOREARM = 'M40 170 Q50 165 58 170 Q60 192 52 228 L43 229 Q34 200 40 170 Z';
const UPPER_ARM = 'M46 124 Q54 114 61 108 Q63 130 58 152 Q54 166 48 168 Q42 160 42 146 Q42 132 46 124 Z';

const FRONT = (sex) => [
  ['traps', 'M93 54 Q82 62 66 68 L76 71 Q88 68 95 62 Z'],
  ['side_delts', SIDE_DELT],
  ['front_delts', 'M64 69 Q74 70 77 78 Q67 90 62 104 Q54 112 46 122 Q47 100 52 86 Q56 74 64 69 Z'],
  ['chest', sex === 'female'
    ? 'M77 78 Q88 75 98 80 L98 112 Q92 128 80 126 Q66 122 62 104 Q67 90 77 78 Z'
    : 'M77 78 Q88 75 98 78 L98 116 Q86 124 72 118 Q64 112 62 104 Q67 90 77 78 Z'],
  ['biceps', UPPER_ARM],
  ['forearms', FOREARM],
  ['obliques', 'M72 122 Q80 126 85 130 L85 196 Q77 200 69 204 Q68 172 66 150 Q66 132 72 122 Z'],
  ['abs', 'M87 124 Q92 122 98 122 L98 202 Q92 204 87 199 Z'],
  ['quads', 'M68 212 Q78 218 87 226 Q91 262 86 300 Q83 316 76 320 Q67 316 63 300 Q58 262 62 232 Q63 220 68 212 Z'],
  ['adductors', 'M89 228 Q95 229 98 233 Q96 262 88 292 Q91 262 89 228 Z'],
  ['calves', 'M80 340 Q89 356 85 382 Q83 360 79 342 Z'],
  ['calves', 'M70 342 Q63 360 67 382 Q69 360 72 344 Z'],
];
const BACK = () => [
  ['traps', 'M95 46 Q93 60 64 69 Q72 72 75 80 Q84 100 93 140 L98 140 L98 46 Z'],
  ['side_delts', SIDE_DELT],
  ['rear_delts', 'M64 69 Q72 72 75 80 Q66 92 60 108 Q54 116 46 122 Q47 100 52 86 Q56 74 64 69 Z'],
  ['upper_back', 'M75 80 Q84 100 91 130 Q81 131 72 125 Q66 118 60 108 Q66 92 75 80 Z'],
  ['lats', 'M60 110 Q66 119 72 126 Q82 132 91 132 Q90 152 88 170 Q84 186 74 199 Q66 174 64 150 Q62 128 60 110 Z'],
  ['lower_back', 'M98 142 L98 210 Q88 210 80 205 Q86 190 90 172 Q93 156 94 142 Z'],
  ['triceps', UPPER_ARM],
  ['forearms', FOREARM],
  ['glutes', 'M68 207 Q84 206 98 212 L98 250 Q88 262 74 258 Q62 250 61 232 Q62 216 68 207 Z'],
  ['hamstrings', 'M62 258 Q72 263 86 261 Q90 290 86 314 L80 320 Q70 320 66 310 Q59 288 62 258 Z'],
  ['adductors', 'M89 260 Q94 256 98 254 Q96 280 88 300 Q91 280 89 260 Z'],
  ['calves', 'M66 338 Q61 356 68 380 Q73 390 77 384 Q74 360 76 338 Z'],
  ['calves', 'M78 338 Q89 352 86 378 Q82 390 78 384 Q80 360 78 338 Z'],
];

// Female: narrower shoulders and arms, wider hips. Applied as transforms around the centre line.
const UPPER_SET = new Set(['traps', 'side_delts', 'front_delts', 'rear_delts', 'chest', 'biceps', 'triceps', 'forearms',
  'obliques', 'abs', 'upper_back', 'lats', 'lower_back']);
const FIT = { male: { up: 'matrix(1 0 0 1 0 0)', low: 'matrix(1 0 0 1 0 0)' },
  female: { up: 'matrix(0.88 0 0 1 12 0)', low: 'matrix(1.05 0 0 1 -5 0)' } };
const MIRROR = 'matrix(-1 0 0 1 200 0)';

/** Draw the body into an <svg>. fill(key) gives a colour; label(key) the accessible name. */
export function drawBody(svg, { sex = 'male', view = 'front', fill, label }) {
  const fit = FIT[sex] || FIT.male, all = (view === 'back' ? BACK : FRONT)(sex);
  const focused = new Set(); // one focusable copy per muscle; mirrored copies are hidden from assistive tech
  const path = ([m, d], mirror) => {
    const a11y = !mirror && !focused.has(m) && focused.add(m) ? ` role="button" tabindex="0" aria-label="${label(m)}"` : '';
    return `<path d="${d}" data-m="${m}" fill="${fill(m)}" class="mus"${a11y}/>`;
  };
  const both = (list, tf) => `<g transform="${tf}">${list.map(r => path(r, false)).join('')}` +
    `<g transform="${MIRROR}" aria-hidden="true">${list.map(r => path(r, true)).join('')}</g></g>`;
  const skin = (tf, inner) => `<g transform="${tf}">${inner}<g transform="${MIRROR}">${inner}</g></g>`;
  svg.setAttribute('viewBox', '0 0 200 440');
  svg.innerHTML = `<g class="skin" aria-hidden="true">${HEAD}${skin(fit.up, SKIN_UP)}${skin(fit.low, SKIN_LOW)}</g>` +
    both(all.filter(r => UPPER_SET.has(r[0])), fit.up) + both(all.filter(r => !UPPER_SET.has(r[0])), fit.low) +
    (view === 'front' ? '<path class="seam" aria-hidden="true" d="M90 144h20M90 164h20M90 184h20M100 124v78"/>' : '');
}
