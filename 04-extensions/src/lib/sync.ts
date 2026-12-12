// v2.2: saved sessions follow you between computers (research #8: Session Buddy, 1M users, says in its FAQ it has no
// sync; Toby and Workona sync through their own servers and accounts). Tab Lifeboat syncs through the backups that are
// already in the person's own Google Drive app folder: every computer uploads its backup there, and every computer
// adds the saved sessions it finds in the other computers' newest backups. No Kalpa Labs server, no account.
// Merging uses restoreAll (A357), so an edit is never overwritten by an older copy and nothing is doubled.
// Automatic snapshots stay on the computer that took them; deleting a session stays on the computer where you delete it.
import type { DriveFile } from "./drive";
import type { Session } from "./model";

export const newDeviceId = () => [...crypto.getRandomValues(new Uint8Array(12))].map((b) => b.toString(16).padStart(2, "0")).join("");
const okId = (s: unknown): s is string => typeof s === "string" && /^[a-f0-9]{24}$/.test(s);

/** The newest backup of each OTHER computer that is newer than the last one taken from it. */
export function toPull(files: DriveFile[], myId: string, pulled: Record<string, string>): DriveFile[] {
  const newest = new Map<string, DriveFile>();
  for (const f of files) {
    const id = f.appProperties.deviceId; if (!okId(id) || id === myId || !Number.isFinite(Date.parse(f.createdTime))) continue;
    const cur = newest.get(id); if (!cur || Date.parse(f.createdTime) > Date.parse(cur.createdTime)) newest.set(id, f);
  }
  return [...newest.entries()].filter(([id, f]) => !(Date.parse(pulled[id] ?? "") >= Date.parse(f.createdTime))).map(([, f]) => f);
}

/** What travels between computers: everything except automatic snapshots. */
export const syncable = (sessions: Session[]) => sessions.filter((s) => s.kind !== "auto");

/** Storage is untrusted: keep only device-id → ISO-time pairs. */
export function cleanPulled(x: unknown): Record<string, string> {
  const out: Record<string, string> = {};
  if (x && typeof x === "object" && !Array.isArray(x)) for (const [k, v] of Object.entries(x)) if (okId(k) && typeof v === "string" && Number.isFinite(Date.parse(v))) out[k] = v;
  return out;
}
export const isDeviceId = okId;
