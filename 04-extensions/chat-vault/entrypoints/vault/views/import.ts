// The import screen, short: the drop zone for every file stays on top (views/import-drop.ts), then the AIs you use as
// chips with only the chosen AI's steps open (views/import-wizard.ts), then the optional account sync, off until the person
// turns it on per site (views/import-account.ts), then the browser-history link list.
// Backups live in Settings (views/backup.ts).
import "../../../assets/import.css";
import { chats, reload } from "../state";
import { h, plural, put, toast } from "../ui";
import { allowAndScan, hasHistory, scanHistory, stopHistory } from "../features/history";
import { accountCard } from "./import-account";
import { dropZone } from "./import-drop";
import { wizard } from "./import-wizard";

function historyCard(): HTMLElement {
  const out = h("div", { class: "stack", "aria-live": "polite", id: "historyOut" });
  const card = h("section", { class: "card stack", id: "historyCard" },
    h("h2", {}, "Waiting for an export? Find chats you've opened"),
    h("p", { class: "small" }, h("strong", {}, "Titles and links only, not the words. "), "Lists the AI chats you've opened in this browser, each with a link straight back to it. Nothing leaves this computer."),
    out,
    h("details", { class: "small muted imp-more" }, h("summary", {}, "What it reads"),
      h("p", {}, "Only your browser's history (addresses and tab titles), never the chats. Chrome keeps about 90 days of history; links found here stay in your vault after that. Gemini and Copilot don't show a chat's name in the tab, so theirs are named by date until their export arrives. To keep a chat's words now, open it and press Save. Chrome will ask you to allow reading your history.")),
  );
  const draw = async () => {
    const on = await hasHistory();
    const n = chats.filter((c) => c.source === "history" && !c.messages.length).length;
    out.replaceChildren(
      on ? h("p", { class: "notice" }, `${plural(n, "chat")} from your history are in the vault as links.`) : "",
      h("div", { class: "row" },
        h("button", { class: on ? "btn" : "btn primary", type: "button", id: "historyFind", onclick: async () => {
          const r = on ? await scanHistory().then(async (x) => { await reload(); return x; }) : await allowAndScan();
          if (!r) { toast("Chrome didn't allow it, so nothing was read."); return; }
          toast(`Found ${plural(r.found, "chat")} in your history (${r.added} new).`);
          await draw();
        } }, on ? "Look again" : "Find chats I've opened"),
        on ? h("button", { class: "btn", type: "button", id: "historyStop", onclick: async () => {
          if (!window.confirm("Remove the chats that came only from your history, and stop reading it? Chats you saved or imported stay.")) return;
          toast(`Removed ${plural(await stopHistory(), "link")}. Your history isn't read any more.`);
          await draw();
        } }, "Stop and remove these links") : "",
      ),
    );
  };
  void draw();
  return card;
}

export async function viewImport() {
  const steps = await wizard();
  put(
    h("h1", {}, "Bring in your chat history"),
    h("p", { class: "muted imp-lead" }, "Drop the export files from any AI here. Every chat comes in with its words and a link back to where it lives, and nothing leaves this computer."),
    h("div", { class: "imp-flow stack" }, dropZone(), steps),
    accountCard(),
    historyCard(),
    h("p", { class: "small muted imp-backup-note" }, "Looking for backups? They are in ", h("a", { href: "#settings" }, "Settings"), "."),
  );
}
