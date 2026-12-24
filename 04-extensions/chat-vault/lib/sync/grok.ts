// Grok account sync. UNVERIFIED: the Grok exporters we could read on 23 Dec 2026 (iikoshteruu/enhanced-grok-export
// 2.4.3) read the page, not an API, so these paths follow grok.com's web app as widely described and must be checked on a
// real signed-in page. With the browser's own grok.com cookies:
//   GET  /rest/app-chat/conversations?pageSize=60[&pageToken=…] -> { conversations:[{conversationId,title,createTime,modifyTime}], nextPageToken }
//   GET  /rest/app-chat/conversations/<id>/response-node       -> { responseNodes:[{responseId,sender,parentResponseId}] }
//   POST /rest/app-chat/conversations/<id>/load-responses {responseIds} -> { responses:[{responseId,message,sender,createTime}] }
// The answer maps onto the export file's shape (prod-grok-backend.json), so the export reader cleans it the same way.
import type { Imported } from "../import-base";
import { mapGrok, toMs } from "../importers";
import { arr, type Connector, obj, s } from "./types";

export function mapGrokList(r: unknown) {
  const b = obj(r);
  const items = arr(b.conversations).map(obj).filter((c) => s(c.conversationId))
    .map((c) => ({ id: s(c.conversationId), title: s(c.title), updatedAt: toMs(c.modifyTime), createdAt: toMs(c.createTime) }));
  return { items, next: s(b.nextPageToken) };
}

/** The branch shown: the last node walked back through parentResponseId. */
export function grokBranch(nodes: unknown): string[] {
  const list = arr(obj(nodes).responseNodes).map(obj);
  const byId = new Map(list.map((n) => [s(n.responseId), n]));
  const ids: string[] = [];
  const seen = new Set<string>();
  for (let n = list.at(-1); n && !seen.has(s(n.responseId)); n = byId.get(s(n.parentResponseId))) { seen.add(s(n.responseId)); ids.unshift(s(n.responseId)); }
  return ids;
}

export function mapGrokChat(item: { id: string; title: string; createdAt?: number; updatedAt: number }, responses: unknown): Imported | null {
  const rs = arr(obj(responses).responses).map(obj).map((r) => ({ response: { sender: s(r.sender), message: s(r.message), create_time: s(r.createTime) } }));
  return mapGrok([{ conversation: { id: item.id, title: item.title, create_time: item.createdAt ?? 0, modify_time: item.updatedAt }, responses: rs }])[0] ?? null;
}

export const grok: Connector = {
  site: "grok",
  verified: false,
  newestFirst: true,
  async *list(ctx) {
    let token = "";
    for (let guard = 0; guard < 500; guard++) {
      const page = mapGrokList(await ctx.json(`/rest/app-chat/conversations?pageSize=60${token ? `&pageToken=${encodeURIComponent(token)}` : ""}`));
      if (page.items.length) yield page.items;
      if (!page.next || page.next === token || !page.items.length) return;
      token = page.next;
    }
  },
  async read(ctx, item) {
    const id = encodeURIComponent(item.id);
    const ids = grokBranch(await ctx.json(`/rest/app-chat/conversations/${id}/response-node`));
    if (!ids.length) return null;
    return mapGrokChat(item, await ctx.json(`/rest/app-chat/conversations/${id}/load-responses`, { method: "POST", body: JSON.stringify({ responseIds: ids }) }));
  },
};
