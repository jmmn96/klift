// Competition plates: what to load, the drawn bar, and the small stack shown beside a weight.
// Colours and sizes live in styles.css (.p25, .p20, ...), so nothing here needs an inline style.
export const PLATES = [25, 20, 15, 10, 5, 2.5, 2, 1.5, 1.25, 1, 0.5];
export const pcls = p => 'p' + String(p).replace('.', '-');

/** Plates for one side, heaviest first. `left` is what these plates can't make up. Null: lighter than the bar. */
export function plates(total, bar) {
  let side = (total - bar) / 2;
  if (side < -1e-9) return null;
  const out = [];
  for (const p of PLATES) while (side >= p - 1e-9) { out.push(p); side -= p; }
  return { out, left: Math.round(side * 200) / 100 };
}

/** The loaded bar. Plates from index `from` outwards are new and slide on. */
export function barHtml(out = [], from = out.length) {
  const pl = (side) => (p, i) => `<i class="pl ${pcls(p)}${i >= from ? ` in ${side}` : ''}" data-p="${p}"></i>`;
  const l = out.map(pl('l')).reverse().join(''), r = out.map(pl('r')).join('');
  return `<i class="sl"></i>${l}<i class="co"></i><i class="sh"></i><i class="co"></i>${r}<i class="sl"></i>`;
}
/** How many plates next to the collar stay where they are when the load changes from a to b. */
export const samePlates = (a, b) => { let i = 0; while (i < a.length && i < b.length && a[i] === b[i]) i++; return i; };

/** One side of the bar in miniature, to read a weight at a glance. Empty when there is nothing to draw. */
export function stack(total, bar) {
  const r = plates(total, bar);
  return r && r.out.length ? `<span class="stk" aria-hidden="true">${r.out.map(p => `<i class="${pcls(p)}"></i>`).join('')}</span>` : '';
}
