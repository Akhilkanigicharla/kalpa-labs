// "Find chats I've opened" (lib/history.ts): the link-only chats it finds, how a link-only chat looks, and a quiet refresh
// each time the vault opens (at most every 10 minutes) once the person has allowed it.
import * as db from "../../../lib/db";
import { findInHistory } from "../../../lib/history";
import { SITE_NAMES } from "../../../lib/model";
import { chatTop, nav, onBoot, routes } from "../hooks";
import { reload } from "../state";
import { h } from "../ui";
import { viewRecent } from "../views/recent";

const LAST = "history.scannedAt";

// "Continue where I left off" lives at #recent, first among the feature links in the side bar.
routes.recent = viewRecent;
nav.unshift({ id: "recent", label: "Recent", icon: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>' });
export const hasHistory = () => browser.permissions.contains({ permissions: ["history"] }).catch(() => false);

/** Reads the browser's history for AI chat pages and keeps them as links. Needs the history permission already granted. */
export async function scanHistory() {
  const found = await findInHistory(browser.history as never);
  const r = await db.saveLinks(found);
  await db.kvSet(LAST, Date.now());
  return r;
}

/** Asks Chrome for the history permission (Chrome shows its own "Allow" box), then scans. Must run from a button press. */
export async function allowAndScan(): Promise<{ found: number; added: number } | null> {
  const ok = await browser.permissions.request({ permissions: ["history"] }).catch(() => false);
  if (!ok) return null;
  const r = await scanHistory();
  await reload();
  return r;
}

/** Removes every link that came only from history, and gives the permission back to Chrome. */
export async function stopHistory() {
  const n = await db.removeLinks();
  await browser.permissions.remove({ permissions: ["history"] }).catch(() => false);
  await db.kvSet(LAST, 0);
  await reload();
  return n;
}

onBoot.push(async () => {
  if (!(await hasHistory())) return;
  const last = (await db.kvGet<number>(LAST)) ?? 0;
  if (Date.now() - last < 10 * 60e3) return;
  const r = await scanHistory();
  if (r.added) await reload();
});

chatTop.push((c) => {
  if (c.messages.length || c.source !== "history") return null;
  const name = SITE_NAMES[c.site];
  return h("section", { class: "card stack", "data-link-only": "" },
    h("p", {}, `Only this chat's title and link are in your vault (found in this browser's history, not the words), so its words aren't searchable yet.`),
    h("div", { class: "row" },
      h("a", { class: "btn primary", href: c.url, target: "_blank", rel: "noopener noreferrer" }, `Open it on ${name}`),
      h("a", { class: "btn", href: "#import" }, `Bring in your ${name} export`)),
    h("p", { class: "small muted" }, `On ${name}, press Save (or Alt+Shift+S) to keep the whole chat here.`),
  );
});
