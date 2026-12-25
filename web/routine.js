// Routines (ADR 0024): from a plan to the sets to do, and from done sets to a plan. No page code here.
// A line is { sets, reps, weight_kg | null, is_warmup }: "3 sets of 5 at 100 kg".

/** The sets a plan asks for. A line without a weight takes it from last time: the first working set
 *  from the first working set, and so on; past the end, from the last one. Warm-ups the same way.
 *  A working set only when it had about as many reps: no more than 2 fewer, or 10 seconds.
 *  One-sided lifts get a left and a right set, unless last time was logged without sides. */
export function planSets(lines, ex, last = []) {
  const sided = !!ex.unilateral && (!last.length || last.some(s => s.side)), n = { true: 0, false: 0 }, out = [];
  for (const l of lines) {
    const wu = !!l.is_warmup, from = last.filter(s => s.is_warmup === wu && (!sided || s.side !== 'R'));
    for (let i = 0; i < l.sets; i++) {
      const src = from[Math.min(n[wu], from.length - 1)];
      // 120 kg × 3 says nothing about 10 reps: then the weight stays empty (ADR 0047)
      const w = l.weight_kg ?? (src && (wu || src.reps >= l.reps - (ex.timed ? 10 : 2)) ? src.weight_kg : null);
      n[wu]++;
      for (const side of sided ? ['L', 'R'] : [null]) out.push({ w, r: l.reps, side, wu });
    }
  }
  return out;
}

/** Done sets as lines, without weights: next time follows the last time. A left and a right set are one. */
export function linesOf(sets) {
  const one = sets.some(s => s.side === 'L') ? sets.filter(s => s.side !== 'R') : sets, out = [];
  for (const s of one) {
    const l = out[out.length - 1];
    if (l && l.reps === s.reps && l.is_warmup === s.is_warmup && l.sets < 20) l.sets++;
    else out.push({ sets: 1, reps: s.reps, weight_kg: null, is_warmup: s.is_warmup });
  }
  return out.slice(0, 20);
}

export const lineTxt = (l, ex) => `${l.sets} × ${l.reps}${ex?.timed ? ' s' : ''}${l.weight_kg ? ` at ${Math.round(l.weight_kg * 100) / 100} kg` : ''}${l.is_warmup ? ' warm-up' : ''}`;
