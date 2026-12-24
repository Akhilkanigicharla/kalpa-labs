// ChatGPT account sync. Endpoints as pionxzh/chatgpt-exporter reads them (MIT; src/api.ts, last changed 13 Dec 2026) and
// agent-tincan's extension/ops.js (MIT, Dec 2026), both read 24 Dec 2026:
//   GET /api/auth/session                                     -> { accessToken }   (the page's own session token; memory only)
//   GET /backend-api/conversations?offset&limit&order=updated -> { items:[{id,title,create_time,update_time}], total }
//   GET /backend-api/conversation/<id>                        -> { title, create_time, update_time, mapping, current_node }
// The conversation has the export file's conversations.json shape, so the export reader maps it. Team workspaces: only
// the personal space is read (a workspace needs its account id header, which we don't send).
import { mapChatGPT, toMs } from "../importers";
import { SignInNeeded } from "./rate";
import { arr, type Connector, type Ctx, type J, obj, s } from "./types";

const PAGE = 50;

async function auth(ctx: Ctx): Promise<Record<string, string>> {
  let token = ctx.memo.get("token") as string | undefined;
  if (!token) {
    token = s(obj(await ctx.json("/api/auth/session")).accessToken);
    if (!token) throw new SignInNeeded(401);   // signed out: the session answer has no token
    ctx.memo.set("token", token);
  }
  return { authorization: `Bearer ${token}` };
}

export function mapChatGPTList(page: unknown) {
  const p = obj(page);
  const items = arr(p.items).map(obj).filter((i) => s(i.id)).map((i) => ({ id: s(i.id), title: s(i.title), updatedAt: toMs(i.update_time), createdAt: toMs(i.create_time) }));
  const total = typeof p.total === "number" && Number.isSafeInteger(p.total) && p.total >= 0 ? p.total : null;
  return { items, total };
}

export function mapChatGPTChat(id: string, conv: unknown) {
  return mapChatGPT([{ ...obj(conv), conversation_id: id } as J])[0] ?? null;
}

export const chatgpt: Connector = {
  site: "chatgpt",
  verified: true,
  newestFirst: true,
  async *list(ctx) {
    const known = new Set<string>();
    for (let offset = 0, guard = 0; guard < 400; guard++) {
      const { items, total } = mapChatGPTList(await ctx.json(`/backend-api/conversations?offset=${offset}&limit=${PAGE}&order=updated`, { headers: await auth(ctx) }));
      const fresh = items.filter((i) => !known.has(i.id));
      for (const i of fresh) known.add(i.id);
      if (fresh.length) yield fresh;
      offset += items.length;
      // stop on an empty page, a page with nothing new (an endpoint that ignores offset), or the end of the total
      if (!fresh.length || (total !== null ? offset >= total : items.length < PAGE)) return;
    }
  },
  async read(ctx, item) {
    return mapChatGPTChat(item.id, await ctx.json(`/backend-api/conversation/${encodeURIComponent(item.id)}`, { headers: await auth(ctx) }));
  },
};
