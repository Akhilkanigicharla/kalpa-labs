// "Continue where I left off" (#recent): the 10 chats touched most recently, across every AI, each with its last message,
// a button back to the chat on its own site (or the site's home page, said plainly, when the export had no chat link)
// and "Copy last answer". recentSection() is the same list for the top of the vault's home screen.
import "../../../assets/import.css";
import { type RecentItem, recentChats, when } from "../../../lib/recent";
import { SITE_NAMES } from "../../../lib/model";
import { chats } from "../state";
import { h, put, siteBadge, toast } from "../ui";

async function copy(text: string, btn: HTMLButtonElement) {
  try {
    await navigator.clipboard.writeText(text);
    btn.textContent = "Copied";
    btn.classList.add("done");
    setTimeout(() => { btn.textContent = "Copy last answer"; btn.classList.remove("done"); }, 1600);
  } catch { toast("Couldn't copy here. Open the chat and copy from there.", { bad: true }); }
}

function row(it: RecentItem): HTMLElement {
  const c = it.chat, name = SITE_NAMES[c.site];
  const copyBtn = h("button", { class: "btn small tap", type: "button", disabled: !it.lastAnswer, title: it.lastAnswer ? undefined : "No answer saved in this chat yet" }, "Copy last answer") as HTMLButtonElement;
  copyBtn.addEventListener("click", () => void copy(it.lastAnswer, copyBtn));
  return h("li", { class: "card rc-item", "data-chat": c.id },
    h("div", { class: "rc-top" }, siteBadge(c.site), h("a", { class: "rc-title", href: `#chat/${encodeURIComponent(c.id)}` }, c.title || "Untitled chat"),
      h("time", { class: "small muted rc-when", datetime: new Date(it.when).toISOString() }, when(it.when))),
    h("p", { class: "rc-prev small" }, it.who ? h("span", { class: "rc-who" }, `${it.who}: `) : null, it.preview),
    h("div", { class: "row" },
      h("a", { class: "btn primary small tap", href: it.open, target: "_blank", rel: "noopener noreferrer", "data-exact": String(it.exact) }, it.exact ? "Open original chat" : `Open ${name}`),
      copyBtn),
    it.note ? h("p", { class: "small muted rc-note" }, it.note) : null,
  );
}

/** The list by itself (for the home screen's first section). */
export function recentSection(n = 10, heading = true): HTMLElement {
  const items = recentChats(chats, n);
  return h("section", { class: "stack rc", "aria-label": "Continue where I left off", id: "recentList" },
    heading ? h("h2", {}, "Continue where I left off") : null,
    items.length
      ? h("ul", { class: "rc-list" }, ...items.map(row))
      : h("div", { class: "card wz-empty" },
        h("p", {}, "Your most recent chats show up here, from every AI, with a button straight back to each one."),
        h("a", { class: "btn primary tap", href: "#import" }, "Bring in your chat history")));
}

export function viewRecent() {
  put(h("h1", {}, "Continue where I left off"),
    h("p", { class: "muted" }, "Your 10 most recent chats from every AI. Pick up where you stopped: open the chat on its own site, or copy the last answer."),
    recentSection(10, false));
}
