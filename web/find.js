// Finding exercises by the muscle they work (#123). No page code here. The same words and order as `MuscleSearch.swift` in klift-ios.
import { MUSCLES } from './body.js';

// Parts of the body, as in "Your week" on the iPhone: [name, muscles, other words]. Other words count only whole: "but" is on the way to "butterfly".
const PARTS = [
  ['Legs', ['quads', 'hamstrings', 'glutes', 'adductors', 'calves'], ['leg', 'thighs']], ['Back', ['lats', 'upper_back', 'lower_back', 'traps'], []],
  ['Chest', ['chest'], ['pecs', 'pec']], ['Shoulders', ['front_delts', 'side_delts', 'rear_delts'], ['delts', 'delt']],
  ['Arms', ['biceps', 'triceps', 'forearms'], []], ['Core', ['abs', 'obliques'], ['stomach', 'six pack']],
];
const OTHER = { glutes: ['butt', 'bum'], quads: ['quadriceps'], hamstrings: ['hams'], calves: ['calf'] };
export const CHOICES = [...PARTS, ...MUSCLES.filter(([k]) => k !== 'chest').map(([k, l]) => [l, [k], OTHER[k] || []])]
  .map(([name, keys, words]) => ({ name, keys, words }));

/** What someone means by "hams", "biceps" or "upper back". Null for anything else, and for less than three letters. */
export function muscleIn(text) {
  const t = String(text).toLowerCase().replace(/[^a-z0-9]+/g, ' ').trim();
  return t.length < 3 ? null : CHOICES.find(c => c.name.toLowerCase().startsWith(t) || c.words.includes(t)) || null;
}

/** The exercises for a choice: what mainly works it, then what also does. First what works little else (a hip thrust before a
 *  snatch), then what you do most. `skip` holds the ids that are on the screen already. */
export function byMuscle(exercises, choice, uses, skip = new Set()) {
  const hit = l => (l || []).some(k => choice.keys.includes(k)), rest = e => e.primary_muscles.filter(k => !choice.keys.includes(k)).length;
  const sorted = l => l.sort((a, b) => rest(a) - rest(b) || (uses.get(b.id) || 0) - (uses.get(a.id) || 0) || (a.name < b.name ? -1 : 1));
  const left = exercises.filter(e => !skip.has(e.id)), main = left.filter(e => hit(e.primary_muscles));
  return { main: sorted(main), also: sorted(left.filter(e => !hit(e.primary_muscles) && hit(e.secondary_muscles))) };
}
