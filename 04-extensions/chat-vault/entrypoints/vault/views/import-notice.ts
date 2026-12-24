// The plain notice a person must accept before account sync is turned on for a site, the first time (and again if its
// words change, lib/sync/store.ts NOTICE_VERSION). Words from the legal read (sync-terms-2026-12-23, section 6.2): short,
// plain, worldwide English. "Not now" is the safe default and has the focus; Esc is "Not now".
import { BRAND } from "../../../lib/brand";
import { h } from "../ui";

export function askNotice(site: string, company?: string): Promise<boolean> {
  return new Promise((resolve) => {
    const no = h("button", { class: "btn tap", type: "button", value: "no" }, "Not now");
    const yes = h("button", { class: "btn primary tap", type: "button", value: "yes", id: "syncNoticeYes" }, "Turn on");
    const dlg = h("dialog", { class: "as-notice", "aria-labelledby": "asNoticeT", "aria-describedby": "asNoticeB" },
      h("h2", { id: "asNoticeT" }, `Sync your ${site} chats to this device?`),
      h("ul", { class: "as-notice-list stack", id: "asNoticeB" },
        h("li", {}, `${BRAND.name} will read your own chat history from ${site} while you are signed in, the same way the ${site} page loads it, and save a copy only on this device so you can search it. It reads only when you press Sync now.`),
        h("li", {}, "Nothing is sent to us. We have no account system and cannot see your chats."),
        h("li", {}, `${site}'s terms limit automated access to their service, so ${site} could object or limit your account. Syncing is your choice. If you prefer, use ${site}'s own export file instead; it works just as well.`),
        h("li", {}, "You can turn sync off at any time. Chats already saved stay in your vault until you delete them.")),
      company ? h("p", { class: "small muted as-notice-fine" }, `Not affiliated with or endorsed by ${company}.`) : null,
      h("div", { class: "row as-notice-btns" }, no, yes)) as HTMLDialogElement;
    let answered = false;
    const close = (ok: boolean) => { if (answered) return; answered = true; dlg.close(); dlg.remove(); resolve(ok); };
    no.addEventListener("click", () => close(false));
    yes.addEventListener("click", () => close(true));
    dlg.addEventListener("cancel", (e) => { e.preventDefault(); close(false); });
    document.body.append(dlg);
    dlg.showModal();
    no.focus();
  });
}
