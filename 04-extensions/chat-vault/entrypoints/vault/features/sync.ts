// Features 8 (Obsidian live sync), 9 (summaries and better titles), 11 (encrypted Google Drive backup).
import "../../../assets/f-sync.css";
import { nav, onBoot, routes } from "../hooks";
import { onReload } from "../state";
import { h, put } from "../ui";
import { obsidianSection, scheduleAutoSync } from "../views/sync-obsidian";

nav.push({ id: "sync", label: "Sync & backup", icon: '<path d="M4 12a8 8 0 0 1 14-5.3L20 9"/><path d="M20 4v5h-5"/><path d="M20 12a8 8 0 0 1-14 5.3L4 15"/><path d="M4 20v-5h5"/>', pro: true });
export const syncSections: Array<() => Promise<HTMLElement | null>> = [obsidianSection];
routes.sync = async () => {
  put(h("h1", {}, "Sync & backup"), h("p", { class: "muted" }, "Keep your chats as notes in Obsidian, and keep a backup only you can open."));
  for (const s of syncSections) { const el = await s().catch(() => null); if (el) put(el); }
};
onBoot.push(() => { onReload(scheduleAutoSync); scheduleAutoSync(); });
