// OIDC Authorization Code + PKCE for a public browser client (e.g. a Cognito app client
// with no secret). Tokens live in localStorage; the access token is sent as a Bearer token.
const KEY = 'klift.tokens', PK = 'klift.pkce';
const b64u = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const rnd = n => b64u(crypto.getRandomValues(new Uint8Array(n)));
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)); } catch { return null; } };
const save = t => { try { t ? localStorage.setItem(KEY, JSON.stringify(t)) : localStorage.removeItem(KEY); } catch { /* private mode */ } };
const redirectUri = () => location.origin + '/';

export async function createAuth(cfg) {
  if (cfg.auth_mode !== 'oidc') {
    return { mode: 'dev', token: async () => null, login() {}, logout() {} };
  }

  async function tokenRequest(params) {
    const r = await fetch(cfg.token_url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({ client_id: cfg.client_id, ...params }),
    });
    if (!r.ok) throw Object.assign(new Error('token endpoint ' + r.status), { status: r.status });
    const j = await r.json(), prev = load() || {};
    const t = {
      access_token: j.access_token,
      refresh_token: j.refresh_token || prev.refresh_token,
      expires_at: Date.now() + (j.expires_in || 3600) * 1000,
    };
    save(t);
    return t;
  }

  // Back from the identity provider?
  const q = new URLSearchParams(location.search);
  if (q.has('code') || q.has('error')) {
    let pk = null;
    try { pk = JSON.parse(sessionStorage.getItem(PK)); } catch { /* ignore */ }
    sessionStorage.removeItem(PK);
    history.replaceState(null, '', location.pathname + (pk?.hash || ''));
    if (q.has('code') && pk && pk.state === q.get('state')) {
      try {
        await tokenRequest({ grant_type: 'authorization_code', code: q.get('code'), redirect_uri: redirectUri(), code_verifier: pk.verifier });
      } catch { save(null); }
    }
  }

  let refreshing = null;
  async function token() {
    const t = load();
    if (!t) return null;
    if (Date.now() < t.expires_at - 60_000) return t.access_token;
    if (!t.refresh_token) { save(null); return null; }
    refreshing ??= tokenRequest({ grant_type: 'refresh_token', refresh_token: t.refresh_token })
      .catch(e => {  // only a refused refresh token signs you out: a bad connection or a server error must not
        if (e.status === 400 || e.status === 401) { save(null); return null; }
        throw new Error("Can't reach the sign-in server. Check your connection and try again.");
      })
      .finally(() => { refreshing = null; });
    const n = await refreshing;
    return n ? n.access_token : null;
  }

  async function login() {
    const verifier = rnd(48), state = rnd(16);
    sessionStorage.setItem(PK, JSON.stringify({ verifier, state, hash: location.hash }));
    const challenge = b64u(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier)));
    location.assign(cfg.authorize_url + '?' + new URLSearchParams({
      response_type: 'code', client_id: cfg.client_id, redirect_uri: redirectUri(), scope: cfg.scope,
      state, code_challenge: challenge, code_challenge_method: 'S256',
    }));
  }

  async function logout() {
    await refreshing?.catch(() => {}); // a refresh in flight would save new tokens after we clear them
    const t = load();
    save(null);
    // Cognito's /logout ends the sign-in session but leaves issued tokens valid, so revoke the
    // refresh token first (ADR 0017). A simple form POST: the browser sends it even if CORS then
    // hides the reply. Best effort: offline, the token stays valid until it expires.
    if (t?.refresh_token && cfg.revoke_url) {
      try {
        await fetch(cfg.revoke_url, {
          method: 'POST',
          headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
          body: new URLSearchParams({ token: t.refresh_token, client_id: cfg.client_id }),
          signal: AbortSignal.timeout?.(4000),
        });
      } catch { /* the local copy is gone either way */ }
    }
    if (cfg.logout_url) location.assign(cfg.logout_url + '?' + new URLSearchParams({ client_id: cfg.client_id, logout_uri: redirectUri() }));
    else location.reload();
  }

  return { mode: 'oidc', token, login, logout };
}
