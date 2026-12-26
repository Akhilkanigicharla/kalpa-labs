// settings screen of the vault.
import * as db from "../../../lib/db";
import { SITE_IDS, SITE_NAMES, } from "../../../lib/model";
import { chats, reload, render, settings, updateSettings } from "../state";
import { h, put, safely, toast, } from "../ui";
import type { Settings } from "../../../lib/settings";
import { applyTheme } from "../theme";
import { each, settingsSections } from "../hooks";

// ---------- settings and privacy proof
export async function viewSettings() {
  const pageBtn = h("input", { type: "checkbox", checked: settings.pageButton }) as HTMLInputElement;
  pageBtn.addEventListener("change", async () => { await updateSettings({ pageButton: pageBtn.checked }); toast("Saved."); });
  const autos = SITE_IDS.map((s) => {
    const b = h("input", { type: "checkbox", checked: settings.autoSave.includes(s) }) as HTMLInputElement;
    b.addEventListener("change", async () => {
      // Six of the seven sites' terms ban copying their pages automatically (CLAIMS-AUDIT.md, 23 Dec 2026): say so before it goes on.
      if (b.checked && s !== "gemini" && !window.confirm(`Turn on auto-save for ${SITE_NAMES[s]}? ${SITE_NAMES[s]}'s terms of use ban copying its pages automatically. Saving with a click, the history list and its export file are the safer ways.`)) { b.checked = false; return; }
      const set = new Set(settings.autoSave); b.checked ? set.add(s) : set.delete(s); await updateSettings({ autoSave: [...set] }); toast(b.checked ? `Auto-save on for ${SITE_NAMES[s]}.` : `Auto-save off for ${SITE_NAMES[s]}.`); });
    return h("label", { class: "check" }, b, h("span", {}, SITE_NAMES[s]));
  });
  const theme = h("select", { "aria-label": "Theme" }, ...(["system", "light", "dark"] as const).map((t) => h("option", { value: t, selected: settings.theme === t }, t === "system" ? "Match my computer" : t === "light" ? "Light" : "Dark")));
  theme.addEventListener("change", async () => { await updateSettings({ theme: theme.value as Settings["theme"] }); applyTheme(); });
  const perms = browser.runtime.getManifest();
  const confirmBox = h("input", { type: "text", placeholder: "Type DELETE", "aria-label": "Type DELETE to confirm" }) as HTMLInputElement;
  const wipe = h("button", { class: "btn danger", type: "button", disabled: true }, "Delete my whole vault");
  confirmBox.addEventListener("input", () => wipe.toggleAttribute("disabled", confirmBox.value.trim() !== "DELETE"));
  wipe.addEventListener("click", async () => {
    await safely("delete the vault", async () => { await db.trashChats(chats.map((c) => c.id)); await reload(); });
    toast("Everything was moved to the trash. It's emptied after 30 days.", { undo: async () => { const d = await db.db(); const ids = (await d.getAllKeys("trash")).map(String); await db.undoTrash(ids); await reload(); render(); } });
    render();
  });
  put(
    h("h1", {}, "Settings"),
    h("section", { class: "card stack" }, h("h2", {}, "Saving"),
      h("label", { class: "check" }, pageBtn, h("span", {}, "Show the small Save button on AI chat pages")),
      h("p", { class: "small muted" }, "Auto-save: save the chats you open on these sites by themselves, a few seconds after the reply finishes. Off until you turn a site on."), ...autos),
    h("section", { class: "card stack", style: "margin-top:16px" }, h("h2", {}, "Look"), theme),
    h("section", { class: "card stack", style: "margin-top:16px", id: "privacy" }, h("h2", {}, "Privacy, checked"),
      h("p", {}, "What this extension is allowed to do, read straight from its own manifest:"),
      h("ul", { class: "small" },
        h("li", {}, `Read pages only on: ${(perms.host_permissions ?? []).map((p: string) => p.replace(/^https:\/\/|\/\*$/g, "")).join(", ")}.`),
        h("li", {}, `Other permissions: ${(perms.permissions ?? []).join(", ")}. No "all websites", no "tabs", no history.`),
        h("li", {}, "Network: none, except Kalpa Labs' licence check, used only if you restore a Pro payment and allow it. It receives your payment ID, never a chat."),
        h("li", {}, "No analytics, no ads, no newsletter, no remote code."),
      ),
      h("p", { class: "small muted" }, "Your chats are saved in this browser's storage for this extension. Clearing browsing data doesn't remove them; uninstalling the extension does, so keep a backup.")),
    h("section", { class: "card stack", style: "margin-top:16px" }, h("h2", {}, "Delete everything"),
      h("p", { class: "small" }, "Moves every chat to the trash (kept 30 days, then gone for good)."), h("div", { class: "row" }, confirmBox, wipe),
      chats.some((c) => c.source === "demo") ? h("button", { class: "btn small", type: "button", onclick: async () => { const ids = chats.filter((c) => c.source === "demo").map((c) => c.id); await db.trashChats(ids); await reload(); render(); toast("Sample chats removed.", { undo: async () => { await db.undoTrash(ids); await reload(); render(); } }); } }, "Remove the 6 sample chats") : null),
  );
  put(...(await each(settingsSections)));
}

