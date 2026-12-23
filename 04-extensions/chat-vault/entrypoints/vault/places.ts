// Shows or hides side-bar places as the vault fills up (rules in lib/places.ts). Folders and smart folders also wait
// until there is a chat to put in them.
import { db } from "../../lib/db";
import { countVault, showPlace } from "../../lib/places";
import { chats } from "./state";

const count = async (store: "prompts" | "cards") => { try { return await (await db()).count(store); } catch { return 0; } };

export async function updatePlaces() {
  const n = countVault(chats, await count("prompts"), await count("cards"));
  const current = location.hash.slice(1).split("/")[0] || "search";
  for (const a of document.querySelectorAll<HTMLAnchorElement>(".side > a[data-nav]")) a.hidden = !showPlace(a.dataset.nav ?? "", n, current === "chat" ? "chats" : current);
  for (const el of document.querySelectorAll<HTMLElement>("#folders, #sideExtra")) el.hidden = n.chats === 0;
}
