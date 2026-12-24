// Claude account sync, with the browser's own claude.ai cookies (credentials: include), read 24 Dec 2026 from:
// socketteer/Claude-Conversation-Exporter (content.js, last commit 29 Apr 2026), garrytan/gbrain
// (src/core/connectors/providers/claude.ts, MIT, checked 25 Aug 2026) and agent-tincan's extension/ops.js (MIT, Dec 2026):
//   GET /api/organizations                                         -> [{ uuid, capabilities }]   (chat-capable workspace)
//   GET /api/organizations/<org>/chat_conversations?limit&offset   -> [{ uuid, name, created_at, updated_at }]
//   GET /api/organizations/<org>/chat_conversations/<uuid>?tree=True&rendering_mode=messages&render_all_tools=true
//        -> { uuid, name, created_at, updated_at, current_leaf_message_uuid, chat_messages:[{uuid, parent_message_uuid, sender, text, content}] }
// The chat has the export file's shape; the branch shown on the site is the one ending at current_leaf_message_uuid.
import { mapClaude, toMs } from "../importers";
import { SignInNeeded } from "./rate";
import { arr, type Connector, type Ctx, type J, obj, s } from "./types";

const PAGE = 100;

async function org(ctx: Ctx): Promise<string> {
  const known = ctx.memo.get("org") as string | undefined;
  if (known) return known;
  const orgs = arr(await ctx.json("/api/organizations")).map(obj);
  // the person's own chat workspace: one that can chat (or says nothing about it)
  const pick = orgs.find((o) => !Array.isArray(o.capabilities) || o.capabilities.includes("chat"));
  const id = s(pick?.uuid);
  if (!id) throw new SignInNeeded(401);
  ctx.memo.set("org", id);
  return id;
}

export function mapClaudeList(list: unknown) {
  return arr(list).map(obj).filter((c) => s(c.uuid))
    .map((c) => ({ id: s(c.uuid), title: s(c.name), updatedAt: toMs(c.updated_at), createdAt: toMs(c.created_at) }));
}

/** The branch the person last saw: from current_leaf_message_uuid back to the first message. */
export function mapClaudeChat(conv: unknown) {
  const c = obj(conv);
  const msgs = arr(c.chat_messages).map(obj);
  const byId = new Map(msgs.map((m) => [s(m.uuid), m]));
  let chain: J[] = msgs;
  const leaf = byId.get(s(c.current_leaf_message_uuid));
  if (leaf) {
    chain = [];
    const seen = new Set<string>();
    for (let m: J | undefined = leaf; m && !seen.has(s(m.uuid)); m = byId.get(s(m.parent_message_uuid))) { seen.add(s(m.uuid)); chain.unshift(m); }
  }
  // the chain is already in order: drop the parent links so the export reader keeps it as it is
  const ordered = chain.map(({ parent_message_uuid: _p, ...m }) => m);
  return mapClaude([{ ...c, chat_messages: ordered }])[0] ?? null;
}

export const claude: Connector = {
  site: "claude",
  verified: true,
  newestFirst: false,   // the list's order isn't documented, so every page is read and sorted here
  async *list(ctx) {
    const all = new Map<string, ReturnType<typeof mapClaudeList>[number]>();
    for (let offset = 0, guard = 0; guard < 500; guard++) {
      const rows = mapClaudeList(await ctx.json(`/api/organizations/${await org(ctx)}/chat_conversations?limit=${PAGE}&offset=${offset}`));
      let fresh = 0;
      for (const r of rows) if (!all.has(r.id)) { all.set(r.id, r); fresh++; }
      // an empty page, or one with nothing new (an endpoint that ignores offset), ends the list
      if (!fresh || rows.length < PAGE) break;
      offset += rows.length;
    }
    const items = [...all.values()].sort((a, b) => b.updatedAt - a.updatedAt);
    for (let i = 0; i < items.length; i += 50) yield items.slice(i, i + 50);
  },
  async read(ctx, item) {
    return mapClaudeChat(await ctx.json(`/api/organizations/${await org(ctx)}/chat_conversations/${encodeURIComponent(item.id)}?tree=True&rendering_mode=messages&render_all_tools=true`));
  },
};
