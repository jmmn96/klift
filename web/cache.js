// A copy of the log on this device, so the app opens at once while the database wakes (ADR 0023).
// IndexedDB, not localStorage: a long log is larger than the 5 MB localStorage allows.
// One copy at a time, stamped with the user it belongs to. Every failure means "no copy".
const DB = 'klift', ST = 'log', KEY = 'copy', V = 10;

const req = r => new Promise((ok, no) => { r.onsuccess = () => ok(r.result); r.onerror = () => no(r.error); });
async function store(mode, fn) {
  const o = indexedDB.open(DB, 1);
  o.onupgradeneeded = () => o.result.createObjectStore(ST);
  const db = await req(o);
  try {
    const tx = db.transaction(ST, mode), done = new Promise((ok, no) => { tx.oncomplete = ok; tx.onabort = tx.onerror = () => no(tx.error); });
    const out = await req(fn(tx.objectStore(ST)));
    await done;
    return out;
  } finally { db.close(); }
}

/** The copy that belongs to `user`, or null. Another user's copy is deleted, never returned. */
export async function readLog(user) {
  try {
    const c = await store('readonly', s => s.get(KEY));
    if (!c) return null;
    if (c.user === user && c.v === V) return c.data;
    await clearLog();
  } catch { /* private mode, or no IndexedDB */ }
  return null;
}
/** True when the copy was written. */
export async function saveLog(user, data) {
  try { await store('readwrite', s => s.put({ user, v: V, data }, KEY)); return true; } catch { return false; /* full, or private mode */ }
}
export async function clearLog() {
  try { await store('readwrite', s => s.delete(KEY)); } catch { /* nothing to delete */ }
}
