// Encrypted backup to the person's own Google Drive (feature 11, Pro). The backup is locked with their passphrase on this
// computer first (lib/crypto.ts, AES-256-GCM), then stored in Drive's hidden app folder (scope drive.appdata: this
// extension can see only its own backup files, never the person's other files). The last 3 backups are kept.
// Switched on only once Kalpa Labs adds its Google OAuth client ID below.
import { lock, type Locked, unlock } from "./crypto";
import { type Dump, dump, restoreDump } from "./db";
import { netFetch } from "./net";

export const DRIVE_CLIENT_ID = "";
export const SCOPE = "https://www.googleapis.com/auth/drive.appdata";
export const KEEP = 3;
const API = "https://www.googleapis.com";
export const FILE_PREFIX = "chat-vault-backup-";
export const driveReady = () => DRIVE_CLIENT_ID.length > 0;

export function authUrl(clientId: string, redirect: string, state: string): string {
  const u = new URL("https://accounts.google.com/o/oauth2/v2/auth");
  for (const [k, v] of Object.entries({ client_id: clientId, response_type: "token", redirect_uri: redirect, scope: SCOPE, state, prompt: "select_account", include_granted_scopes: "false" })) u.searchParams.set(k, v);
  return u.href;
}
/** The access token from the address Google sends back, after checking it answers our own request. */
export function tokenFrom(redirected: string, state: string): string {
  const h = new URLSearchParams(new URL(redirected).hash.slice(1));
  if (h.get("state") !== state) throw new Error("bad-state");
  const t = h.get("access_token");
  if (!t) throw new Error(h.get("error") ?? "no-token");
  return t;
}
export async function signIn(): Promise<string> {
  if (!driveReady()) throw new Error("not-set-up");
  const ok = await browser.permissions.request({ permissions: ["identity"], origins: [`${API}/*`] });
  if (!ok) throw new Error("not-allowed");
  const state = crypto.randomUUID();
  const back = await browser.identity.launchWebAuthFlow({ url: authUrl(DRIVE_CLIENT_ID, browser.identity.getRedirectURL(), state), interactive: true });
  return tokenFrom(back ?? "", state);
}

/** Body of a Drive multipart upload: JSON metadata, then the file. */
export function multipart(name: string, content: string, boundary = `cv${crypto.randomUUID().replace(/-/g, "")}`): { body: string; type: string } {
  const meta = JSON.stringify({ name, parents: ["appDataFolder"], mimeType: "application/json" });
  const body = `--${boundary}\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n${meta}\r\n--${boundary}\r\nContent-Type: application/json\r\n\r\n${content}\r\n--${boundary}--`;
  return { body, type: `multipart/related; boundary=${boundary}` };
}
export interface DriveFile { id: string; name: string; createdTime: string; size?: string }
/** Which backups to delete so only the newest `keep` remain. */
export const toPrune = (files: DriveFile[], keep = KEEP) => [...files].filter((f) => f.name.startsWith(FILE_PREFIX)).sort((a, b) => b.createdTime.localeCompare(a.createdTime)).slice(keep);

type F = typeof netFetch;
const auth = (t: string) => ({ Authorization: `Bearer ${t}` });
export async function listBackups(token: string, f: F = netFetch): Promise<DriveFile[]> {
  const r = await f(`${API}/drive/v3/files?spaces=appDataFolder&orderBy=createdTime%20desc&fields=files(id,name,createdTime,size)&pageSize=50`, { headers: auth(token), purpose: "List your backups in your Google Drive" });
  if (!r.ok) throw new Error(`drive-${r.status}`);
  return ((await r.json()) as { files?: DriveFile[] }).files ?? [];
}
export async function upload(token: string, pass: string, now = new Date(), f: F = netFetch): Promise<{ file: DriveFile; pruned: number }> {
  const locked = await lock(JSON.stringify(await dump()), pass);
  const { body, type } = multipart(`${FILE_PREFIX}${now.toISOString().replace(/[:.]/g, "-")}.json`, JSON.stringify(locked));
  const r = await f(`${API}/upload/drive/v3/files?uploadType=multipart&fields=id,name,createdTime,size`, { method: "POST", headers: { ...auth(token), "Content-Type": type }, body, purpose: "Upload your encrypted backup to your Google Drive (locked before it leaves)" });
  if (!r.ok) throw new Error(`drive-${r.status}`);
  const file = (await r.json()) as DriveFile;
  let pruned = 0;
  for (const old of toPrune(await listBackups(token, f))) {
    const d = await f(`${API}/drive/v3/files/${encodeURIComponent(old.id)}`, { method: "DELETE", headers: auth(token), purpose: "Remove an old backup (the newest 3 are kept)" });
    if (d.ok) pruned++;
  }
  return { file, pruned };
}
export async function restore(token: string, id: string, pass: string, f: F = netFetch) {
  const r = await f(`${API}/drive/v3/files/${encodeURIComponent(id)}?alt=media`, { headers: auth(token), purpose: "Download your encrypted backup from your Google Drive" });
  if (!r.ok) throw new Error(`drive-${r.status}`);
  const plain = await unlock((await r.json()) as Locked, pass);
  return restoreDump(JSON.parse(plain) as Dump);
}
