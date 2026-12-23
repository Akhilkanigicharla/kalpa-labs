// Feature hooks. Each feature file in features/ registers what it adds here; the screens call these lists.
// One file per feature keeps the 15 features apart (they were built side by side).
import type { Chat, Folder, Msg } from "../../lib/model";

type Maybe<T> = T | null | undefined;
export interface NavItem { id: string; label: string; icon: string; pro?: boolean }

export const routes: Record<string, (arg: string) => void | Promise<void>> = {};
export const nav: NavItem[] = [];
/** Buttons in a chat's action row. */
export const chatActions: Array<(c: Chat) => Maybe<Node>> = [];
/** Blocks shown above a chat's messages (summary, versions note...). */
export const chatTop: Array<(c: Chat) => Maybe<Node> | Promise<Maybe<Node>>> = [];
/** Blocks shown after a chat's messages (related chats...). */
export const chatBottom: Array<(c: Chat) => Maybe<Node> | Promise<Maybe<Node>>> = [];
/** Extra content under one message (artifacts, images, sources, earlier versions...). */
export const msgExtras: Array<(c: Chat, m: Msg, i: number) => Maybe<Node>> = [];
/** Sections added to the Settings screen. */
export const settingsSections: Array<() => Maybe<Node> | Promise<Maybe<Node>>> = [];
/** Blocks added to the side bar under the folders (smart folders...). */
export const sidebar: Array<() => Maybe<Node> | Promise<Maybe<Node>>> = [];
/** Buttons on a folder's own page. */
export const folderActions: Array<(f: Folder) => Maybe<Node>> = [];
/** Runs once after the vault has loaded. */
export const onBoot: Array<() => void | Promise<void>> = [];

export async function each<T>(list: Array<(...a: never[]) => unknown>, ...args: unknown[]): Promise<Node[]> {
  const out: Node[] = [];
  for (const fn of list) {
    try { const n = await (fn as (...a: unknown[]) => unknown)(...args); if (n instanceof Node) out.push(n); }
    catch (e) { console.warn("feature hook failed", e); }   // one feature failing never breaks the screen
  }
  return out;
}
