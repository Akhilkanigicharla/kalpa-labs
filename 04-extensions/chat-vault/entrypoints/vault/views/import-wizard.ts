// The import guide: "Which AIs do you use?" chips, then one card per chosen AI with the exact steps for its export today, a
// button to its own settings page, and where that export stands (kept on this computer, lib/import-wizard.ts). The cards
// are an accordion: only one AI's steps are open at a time (the one just picked, or the first not yet imported), the
// others show their name and status, so the page stays short.
import { GUIDES, guideFor } from "../../../lib/export-guides";
import { loadWizard, pick, reminder, saveWizard, setStatus, type Status, STATUS_LABEL, type WizardState } from "../../../lib/import-wizard";
import { SITE_IDS, SITE_NAMES, type SiteId } from "../../../lib/model";
import { h, siteBadge } from "../ui";

let state: WizardState | null = null;
/** The AI whose steps are open; undefined until the page decides (the first chosen AI not imported yet). */
let openSite: SiteId | null | undefined;
const listeners: Array<() => void> = [];
/** The guide redraws itself after an import marks AIs as imported (views/import-drop.ts). */
export async function wizardChanged(next: WizardState) { state = next; await saveWizard(next); for (const fn of listeners) fn(); }
export async function wizardState() { state ??= await loadWizard(); return state; }

function statusPill(st: Status) { return h("span", { class: `wz-pill s-${st}` }, STATUS_LABEL[st]); }

function card(site: SiteId, s: WizardState): HTMLElement {
  const g = guideFor(site), st = s.sites[site]?.status ?? "todo", name = SITE_NAMES[site];
  const set = (to: Status) => void wizardChanged(setStatus(s, site, to));
  const next: [Status, string] | null = st === "todo" ? (g.instant ? ["ready", "I've downloaded it"] : ["requested", "I've asked for it"])
    : st === "requested" ? ["ready", "The file is here"] : null;
  const select = h("select", { class: "wz-select", "aria-label": `Where your ${name} export stands`, onchange: (e: Event) => set((e.target as HTMLSelectElement).value as Status) },
    ...(Object.keys(STATUS_LABEL) as Status[]).map((k) => h("option", { value: k, selected: k === st }, STATUS_LABEL[k])));
  const body = h("div", { class: "wz-body stack" },
    h("ol", { class: "wz-steps" }, ...g.steps.map((t) => h("li", {}, t))),
    h("div", { class: "row" },
      h("a", { class: "btn primary tap", href: g.open, target: "_blank", rel: "noopener noreferrer", "data-open": site }, "Open export page"),
      next ? h("button", { class: "btn tap", type: "button", "data-next": site, onclick: () => set(next[0]) }, next[1]) : null,
      h("label", { class: "wz-status small" }, h("span", { class: "muted" }, "Status "), select)),
    h("p", { class: "wz-remind small", role: "status" }, reminder(site, s.sites[site])),
    h("p", { class: "small muted" }, g.links),
    g.honest ? h("p", { class: "small muted" }, g.honest) : null,
    h("p", { class: "small muted" }, "Steps checked 23 Dec 2026 · ", ...g.sources.flatMap((u, i) => [i ? " · " : "", h("a", { href: u, target: "_blank", rel: "noopener noreferrer" }, i ? "more" : "source")])),
  );
  const d = h("details", { class: "card wz-card", "data-site": site, name: "wz-ai", open: site === openSite },
    h("summary", {}, siteBadge(site), h("span", { class: "wz-name" }, name), statusPill(st), h("span", { class: "wz-hint small muted" }, site === openSite ? "" : "Show steps")), body);
  d.addEventListener("toggle", () => {
    if (d.open) openSite = site; else if (openSite === site) openSite = null;
    const hint = d.querySelector(".wz-hint");
    if (hint) hint.textContent = d.open ? "" : "Show steps";
  });
  return d;
}

/** "1. Which AIs do you use?" and "2. Ask each AI for your file". */
export async function wizard(): Promise<HTMLElement> {
  const s0 = await wizardState();
  const host = h("div", { class: "stack", id: "wizard" });
  const draw = () => {
    const s = state ?? s0;
    const was = document.activeElement as HTMLElement | null;   // keep keyboard focus on the same control after a redraw
    const focusSel = was && host.contains(was) ? (was.dataset.site ? `.wz-chip[data-site="${was.dataset.site}"]` : was.dataset.next ? `[data-site="${was.dataset.next}"] select` : was.closest("[data-site]") && was.tagName === "SELECT" ? `[data-site="${(was.closest("[data-site]") as HTMLElement).dataset.site}"] select` : "") : "";
    const chips = h("div", { class: "wz-chips", role: "group", "aria-label": "AIs you use" },
      ...SITE_IDS.map((site) => {
        const on = s.picked.includes(site);
        return h("button", { type: "button", class: "wz-chip tap", "aria-pressed": String(on), "data-site": site,
          onclick: () => { if (!on) openSite = site; else if (openSite === site) openSite = null; void wizardChanged(pick(s, site, !on)); } }, h("span", { class: "dot", "data-s": site, "aria-hidden": "true" }), SITE_NAMES[site]);
      }));
    const picked = GUIDES.filter((g) => s.picked.includes(g.site));
    if (openSite === undefined) openSite = picked.find((g) => s.sites[g.site]?.status !== "imported")?.site ?? null;
    const done = picked.filter((g) => s.sites[g.site]?.status === "imported").length;
    host.replaceChildren(
      h("section", { class: "card stack" },
        h("h2", {}, h("span", { class: "wz-num" }, "1"), "Which AIs do you use?"),
        h("p", { class: "small muted" }, "Pick each one. We'll show the exact steps to get your history from it."), chips),
      h("section", { class: "stack", "aria-labelledby": "wzAsk" },
        h("h2", { id: "wzAsk" }, h("span", { class: "wz-num" }, "2"), "Get your file from each",
          picked.length ? h("span", { class: "small muted wz-count" }, ` ${done} of ${picked.length} imported`) : ""),
        picked.length
          ? h("p", { class: "small muted" }, "Most AIs email the file later, so ask them all now. Open one at a time; we remember where each stands.")
          : h("div", { class: "card wz-empty" }, h("p", {}, "Pick the AIs you use above and the steps for each appear here.")),
        ...picked.map((g) => card(g.site, s))),
    );
    if (focusSel) host.querySelector<HTMLElement>(focusSel)?.focus();
  };
  listeners.length = 0;
  listeners.push(draw);
  draw();
  return host;
}
