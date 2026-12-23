// "A chat was saved": the background writes one small note to browser.storage.local after every save, and each open vault
// page listens for it (storage.onChanged) and refreshes only those chats. This replaces reading the whole vault every 5 s.
export const CHANGED_KEY = "vault.changed";
/** More ids than this in one note: the vault reloads everything instead. */
export const MAX_IDS = 200;
export interface ChangeNote { ids: string[]; all: boolean; at: number }

export function changeNote(ids: string[], now = Date.now()): Record<string, ChangeNote> {
  const uniq = [...new Set(ids)];
  return { [CHANGED_KEY]: { ids: uniq.length > MAX_IDS ? [] : uniq, all: uniq.length > MAX_IDS, at: now } };
}

/** The note inside a storage.onChanged event, or null when the event is about something else. */
export function readChange(changes: Record<string, { newValue?: unknown }>, area: string): ChangeNote | null {
  if (area !== "local") return null;
  const v = changes[CHANGED_KEY]?.newValue as Partial<ChangeNote> | undefined;
  if (!v || typeof v !== "object" || !Array.isArray(v.ids)) return null;
  const ids = v.ids.filter((x): x is string => typeof x === "string" && x.length > 0 && x.length < 300);
  return { ids, all: v.all === true, at: typeof v.at === "number" ? v.at : 0 };
}
