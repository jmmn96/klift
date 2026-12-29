// OIDC Authorization Code + PKCE for a public browser client (e.g. a Cognito app client
// with no secret). Tokens live in localStorage; the access token is sent as a Bearer token.
const KEY = 'klift.tokens', PK = 'klift.pkce', LEAVING = 'klift.leaving';
const b64u = b => btoa(String.fromCharCode(...new Uint8Array(b))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
const rnd = n => b64u(crypto.getRandomValues(new Uint8Array(n)));
const load = () => { try { return JSON.parse(localStorage.getItem(KEY)); } catch { return null; } };
const save = t => { try { t ? localStorage.setItem(KEY, JSON.stringify(t)) : localStorage.removeItem(KEY); } catch { /* private mode */ } };
const redirectUri = () => location.origin + '/';
/** What a token says. Only to compare and to label: the API and Cognito check it. */
export const claims = t => { try { return JSON.parse(atob(t.split('.')[1].replace(/-/g, '+').replace(/_/g, '/'))); } catch { return {}; } };
/** Cognito names someone from Sign in with Apple after it (ADR 0062). */
export const withApple = t => /^signinwithapple_/i.test(claims(t).username || '');

export async function createAuth(cfg) {
  if (cfg.auth_mode !== 'oidc') {
    return { mode: 'dev', token: async () => null, login() {}, logout() {} };
  }

  async function ask(params) {
    const r = await fetch(cfg.token_url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-www-form-urlencoded' },
      body: new URLSearchParams({ client_id: cfg.client_id, ...params }),
    });
    if (!r.ok) throw Object.assign(new Error('token endpoint ' + r.status), { status: r.status });
    return r.json();
  }
  async function tokenRequest(params) {
    const j = await ask(params), prev = load() || {};
    const t = {
      access_token: j.access_token,
      refresh_token: j.refresh_token || prev.refresh_token,
      expires_at: Date.now() + (j.expires_in || 3600) * 1000,
    };
    save(t);
    return t;
  }

  // On the way to delete the account (ADR 0061)? Cognito has just signed this browser out, so now it really asks who it is.
  const del = cfg.delete_sign_in, q0 = new URLSearchParams(location.search);
  let leaving = null;
  try { leaving = sessionStorage.getItem(LEAVING); sessionStorage.removeItem(LEAVING); } catch { /* private mode */ }
  if (leaving && del && !q0.has('code') && !q0.has('error') && load()) {
    await authorize({ client_id: del.client_id, scope: del.scope, identity_provider: leaving }, { leaving: true });
    return new Promise(() => {});  // the page is on its way out
  }

  // Back from the identity provider?
  let leave = null;
  const q = new URLSearchParams(location.search);
  if (q.has('code') || q.has('error')) {
    let pk = null;
    try { pk = JSON.parse(sessionStorage.getItem(PK)); } catch { /* ignore */ }
    sessionStorage.removeItem(PK);
    history.replaceState(null, '', location.pathname + (pk?.hash || ''));
    if (q.has('code') && pk && pk.state === q.get('state')) {
      const back = { grant_type: 'authorization_code', code: q.get('code'), redirect_uri: redirectUri(), code_verifier: pk.verifier };
      if (pk.leaving) {  // this token is never stored: it can delete the sign-in
        try { leave = { token: (await ask({ ...back, client_id: del.client_id })).access_token }; }
        catch { leave = { error: "Klift couldn't check your sign-in. Nothing was deleted." }; }
      } else {
        try { await tokenRequest(back); } catch { save(null); }
      }
    } else if (pk?.leaving) leave = { error: 'You did not sign in again. Nothing was deleted.' };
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

  const login = () => authorize({ client_id: cfg.client_id, scope: cfg.scope });
  async function authorize(params, extra) {
    const verifier = rnd(48), state = rnd(16);
    sessionStorage.setItem(PK, JSON.stringify({ verifier, state, hash: location.hash, ...extra }));
    const challenge = b64u(await crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier)));
    location.assign(cfg.authorize_url + '?' + new URLSearchParams({
      ...params, response_type: 'code', redirect_uri: redirectUri(), state, code_challenge: challenge, code_challenge_method: 'S256',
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

  /** Deletes nothing yet: signs this browser out at Cognito, and then asks to sign in again. Without that Cognito would remember who it is. */
  async function startLeaving() {
    sessionStorage.setItem(LEAVING, withApple(await token()) ? 'SignInWithApple' : 'COGNITO');
    location.assign(cfg.logout_url + '?' + new URLSearchParams({ client_id: cfg.client_id, logout_uri: redirectUri() }));
  }
  /** Why the sign-in that came back can't delete this account, or null. */
  function whyNot(everyday) {
    if (leave.error) return leave.error;
    const now = claims(leave.token), me = claims(everyday);
    if (!me.sub || now.sub !== me.sub) return 'That was another account. Nothing was deleted.';
    if (!(now.iat - now.auth_time < 300)) return 'Klift needs a new sign-in for this. Nothing was deleted. Try again.';
    return null;
  }
  /** The last step, after the rows: the sign-in itself, at Cognito, with the user's own token. */
  async function deleteSignIn() {
    const r = await fetch(del.url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/x-amz-json-1.1', 'X-Amz-Target': 'AWSCognitoIdentityProviderService.DeleteUser' },
      body: JSON.stringify({ AccessToken: leave.token }),
    });
    if (!r.ok) throw new Error('Cognito answered ' + r.status);
  }

  return { mode: 'oidc', token, login, logout, canLeave: !!(del && cfg.logout_url), leaving: !!leave, startLeaving, whyNot, deleteSignIn };
}
