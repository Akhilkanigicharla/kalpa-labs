// v2.0: Google sign-in for Drive backup on browsers without chrome.identity.getAuthToken (Edge, Brave, Opera, Vivaldi).
// Microsoft's docs send extensions to identity.launchWebAuthFlow instead (research, 12 Dec 2026). That flow needs a
// "Web application" OAuth client whose redirect URI is this extension's https://<id>.chromiumapp.org/ address; its id
// is public (not a secret) and comes from the build setting WXT_GOOGLE_WEB_CLIENT_ID. Pure helpers, unit-tested.

export const AUTH = "https://accounts.google.com/o/oauth2/v2/auth";

/** Chrome itself signs in through getAuthToken; every other Chromium browser uses the web flow. */
export const needsWebFlow = (ua = globalThis.navigator?.userAgent ?? "", brave = false) =>
  brave || /Edg\/|OPR\/|Vivaldi|YaBrowser/.test(ua) || !/Chrome\//.test(ua);

export function authUrl(o: { clientId: string; redirectUri: string; scope: string; state: string; interactive: boolean; hint?: string }): string {
  const q = new URLSearchParams({ client_id: o.clientId, redirect_uri: o.redirectUri, response_type: "token", scope: o.scope, state: o.state, include_granted_scopes: "true" });
  q.set("prompt", o.interactive ? "select_account" : "none");   // "none": never shows a window during an hourly backup
  if (o.hint) q.set("login_hint", o.hint);
  return `${AUTH}?${q}`;
}

export interface WebToken { token: string; exp: number }

/** Reads Google's redirect. Only our own redirect address with the state we sent is accepted. */
export function parseRedirect(url: string, o: { redirectUri: string; state: string; now?: number }): WebToken {
  let u: URL;
  try { u = new URL(url); } catch { throw new Error("Google sign-in didn't finish. Press Connect again."); }
  if (u.origin !== new URL(o.redirectUri).origin) throw new Error("Google sign-in didn't finish. Press Connect again.");
  const p = new URLSearchParams(u.hash.replace(/^#/, ""));
  if (p.get("state") !== o.state) throw new Error("Google sign-in didn't finish. Press Connect again.");
  if (p.get("error")) throw new Error(p.get("error") === "access_denied" ? "Google sign-in was cancelled. Press Connect again when you're ready." : "Google sign-in needed. Press Connect Google Drive again.");
  const token = p.get("access_token") ?? "";
  if (!/^[\w.~+/-]{10,4096}$/.test(token)) throw new Error("Google sign-in didn't finish. Press Connect again.");
  const secs = Number(p.get("expires_in"));
  // a minute early, so a backup never starts with a token about to run out; 1 hour if Google leaves it out
  return { token, exp: (o.now ?? Date.now()) + (Number.isFinite(secs) && secs > 60 ? secs - 60 : 3540) * 1000 };
}

export const randomState = () => [...crypto.getRandomValues(new Uint8Array(16))].map((b) => b.toString(16).padStart(2, "0")).join("");
