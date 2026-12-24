// DeepSeek account sync. UNVERIFIED: the open-source DeepSeek exporters we found (agoramachina/deepseek-exporter and
// several userscripts) say they read the site's API but their source could not be read on 23 Dec 2026, so these paths
// follow DeepSeek's web app as widely described and must be checked on a real signed-in page:
//   GET /api/v0/chat_session/fetch_page?count=100[&lte_cursor.updated_at=<s>] -> { data:{ biz_data:{ chat_sessions:[{id,title,updated_at,inserted_at}], has_more } } }
//   GET /api/v0/chat/history_messages?chat_session_id=<id> -> { data:{ biz_data:{ chat_session:{…}, chat_messages:[{message_id,parent_id,role,content,inserted_at,fragments?}] } } }
// The site's app sends its own token from localStorage "userToken" as a Bearer header; read at run time, memory only.
import { done, type Imported } from "../import-base";
import { toMs } from "../importers";
import { makeMsg, type Msg } from "../model";
import { SignInNeeded } from "./rate";
import { arr, type Connector, type Ctx, obj, s } from "./types";

function auth(ctx: Ctx): Record<string, string> {
  let token = ctx.memo.get("token") as string | undefined;
  if (!token) {
    const raw = ctx.local?.getItem("userToken") ?? "";
    try { token = s(obj(JSON.parse(raw)).value); } catch { token = raw; }
    if (!token) throw new SignInNeeded(401);
    ctx.memo.set("token", token);
  }
  return { authorization: `Bearer ${token}` };
}
const biz = (r: unknown) => obj(obj(obj(r).data).biz_data);

export function mapDeepSeekList(r: unknown) {
  const b = biz(r);
  const items = arr(b.chat_sessions).map(obj).filter((c) => s(c.id))
    .map((c) => ({ id: s(c.id), title: s(c.title), updatedAt: toMs(c.updated_at), createdAt: toMs(c.inserted_at) }));
  return { items, more: b.has_more === true };
}

/** Messages in order: the newest message walked back by parent_id (the branch shown), else as listed. */
export function mapDeepSeekChat(id: string, r: unknown): Imported | null {
  const b = biz(r);
  const session = obj(b.chat_session);
  const list = arr(b.chat_messages).map(obj);
  const byId = new Map(list.map((m) => [s(m.message_id), m]));
  let chain = list;
  const last = [...list].sort((a, z) => toMs(a.inserted_at) - toMs(z.inserted_at)).at(-1);
  if (last && list.some((m) => m.parent_id != null)) {
    chain = [];
    const seen = new Set<string>();
    for (let m = last as typeof last | undefined; m && !seen.has(s(m.message_id)); m = byId.get(s(m.parent_id))) { seen.add(s(m.message_id)); chain.unshift(m); }
  }
  const msgs: Msg[] = [];
  for (const m of chain) {
    const at = toMs(m.inserted_at) || undefined;
    const frags = arr(m.fragments).map(obj);
    if (frags.length) {
      for (const f of frags) {
        const t = s(f.type).toUpperCase();
        if (t === "REQUEST") msgs.push(makeMsg("user", s(f.content), at));
        else if (t === "RESPONSE") msgs.push(makeMsg("assistant", s(f.content), at));   // THINK and SEARCH are not the answer
      }
    } else if (s(m.content)) msgs.push(makeMsg(s(m.role).toUpperCase() === "USER" ? "user" : "assistant", s(m.content), at));
  }
  return done("deepseek", id, s(session.title), `https://chat.deepseek.com/a/chat/s/${id}`, msgs, toMs(session.inserted_at), toMs(session.updated_at));
}

export const deepseek: Connector = {
  site: "deepseek",
  verified: false,
  newestFirst: true,
  async *list(ctx) {
    let cursor = "";
    for (let guard = 0; guard < 500; guard++) {
      const page = mapDeepSeekList(await ctx.json(`/api/v0/chat_session/fetch_page?count=100${cursor}`, { headers: auth(ctx) }));
      if (page.items.length) yield page.items;
      const oldest = page.items.at(-1);
      if (!page.more || !oldest) return;
      cursor = `&lte_cursor.updated_at=${oldest.updatedAt / 1000}`;
    }
  },
  async read(ctx, item) {
    return mapDeepSeekChat(item.id, await ctx.json(`/api/v0/chat/history_messages?chat_session_id=${encodeURIComponent(item.id)}`, { headers: auth(ctx) }));
  },
};
