import type { Incoming } from "../lib/db";
import type { Chat } from "../lib/model";
/** A sample chat as the vault would hold it after saving. */
export const saveable = (c: Incoming & { createdAt: number; updatedAt: number }): Chat => ({ ...c, id: `${c.site}:${c.siteChatId}`, savedAt: c.updatedAt, source: "demo", folderId: null, tags: [], pinned: false });
