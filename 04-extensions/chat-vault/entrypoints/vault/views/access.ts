// The "What this extension can see" panel, shown in Settings and on the Privacy screen. Every line comes from the
// extension's own manifest and from what Chrome says is allowed right now (lib/access.ts), never from fixed text.
import { describeAccess, type ManifestLike } from "../../../lib/access";
import { BRAND } from "../../../lib/brand";
import { h } from "../ui";

async function granted() {
  try { return await browser.permissions.getAll(); } catch { return {}; }
}

export async function accessPanel(id = "privacy"): Promise<HTMLElement> {
  const r = describeAccess(browser.runtime.getManifest() as ManifestLike, await granted());
  return h("section", { class: "card stack access", id, "aria-labelledby": `${id}-h` },
    h("h2", { id: `${id}-h` }, `What ${BRAND.name} can see`),
    h("p", { class: "small muted" }, "Read live from the extension's own permissions in Chrome, so it is always exact."),
    h("h3", {}, "Always"),
    h("ul", { class: "ticks" }, ...r.always.map((t) => h("li", {}, t)),
      r.sites.length ? h("li", {}, `Read the chat pages on these AI sites, to save the chats you choose, and add its small Save button there: ${r.sites.join(", ")}.`) : null),
    r.optional.length ? h("h3", {}, "Only if you turn on a feature that needs it") : null,
    r.optional.length ? h("ul", { class: "access-opt" }, ...r.optional.map((o) => h("li", {},
      h("span", { class: `pill ${o.granted ? "on" : "off"}` }, o.granted ? "Allowed" : "Not allowed"), " ", o.text))) : null,
    h("h3", {}, "What it can't do"),
    h("ul", { class: "nots" }, ...r.cannot.map((t) => h("li", {}, t))),
    h("p", { class: "small muted" }, "Your chats are stored in this browser for this extension. Clearing browsing data doesn't remove them; uninstalling the extension does, so keep a backup file (Settings, Backup)."),
  );
}
