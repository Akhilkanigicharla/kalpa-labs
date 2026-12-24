// Gemini account sync, through the same batchexecute calls the Gemini web app makes, read 24 Dec 2026 from
// mvanhorn/agent-tincan (MIT; extension/ops.js and internal/history/gemini.go, a Chrome extension, commits to Dec 2026),
// and cross-checked against HanaokaYuzu/Gemini-API's chat_mixin.py (last changed 15 Aug 2026; AGPL, so only the facts
// were used, no code):
//   POST /_/BardChatUi/data/batchexecute?rpcids=MaZiqc  f.req=[[["MaZiqc","[13,token,[pinned,null,1]]",null,"generic"]]]
//        -> [_, nextToken, [["c_<id>", title, …, [seconds, nanos] at 5], …]]                          (chat list, paged)
//   POST /_/BardChatUi/data/batchexecute?rpcids=hNvQHb  f.req=[[["hNvQHb","[\"c_<id>\",n,null,1,[0],[4],null,1]",null,"generic"]]]
//        -> [[turn, …]] newest first; turn = [[c,r], _, [[prompt]], [[candidate…], _, _, "rc_<chosen>"], [seconds, nanos]]
// The form needs the page's own "at" value (SNlM0e), build label (cfb2h) and session id (FdrFJe), read from the open
// Gemini page; memory only. Chat ids are kept as the hex in the page address (/app/<id>); "c_" is added only here.
import { done, type Imported } from "../import-base";
import { makeMsg, type Msg } from "../model";
import { SignInNeeded, SiteChallenge } from "./rate";
import { arr, type Connector, type Ctx, type ListItem, s } from "./types";

const PAGE = 13;
const TURNS = 500;
const ID = /^(?:c_)?([0-9a-f]{8,64})$/i;
export const geminiId = (v: string) => ID.exec(v)?.[1]?.toLowerCase() ?? "";

/** Values the page carries in WIZ_global_data. */
export function pageTokens(html: string): { at: string; bl: string; sid: string } {
  return {
    at: /"SNlM0e":"([^"\\]{1,512})"/.exec(html)?.[1] ?? "",
    bl: /"cfb2h":"([^"\\]{1,256})"/.exec(html)?.[1] ?? "",
    sid: /"FdrFJe":"(-?\d{1,32})"/.exec(html)?.[1] ?? "",
  };
}

/** A batchexecute answer: ")]}'" then JSON lines; returns the call's inner body. An error row (no body) is code 5 for a
 *  missing chat (null), anything else means the site changed: the run stops rather than guess. */
export function rpcBody(text: string, rpcid: string): unknown {
  if (!/^\)\]\}'/.test(text)) throw new SiteChallenge("changed");
  for (const line of text.slice(4).split("\n")) {
    const t = line.trim();
    if (!t.startsWith("[")) continue;
    let frame: unknown;
    try { frame = JSON.parse(t); } catch { continue; }
    for (const part of arr(frame)) {
      const p = arr(part);
      if (p[0] !== "wrb.fr" || p[1] !== rpcid) continue;
      if (p[2] == null) { if (arr(p[5])[0] === 5 && rpcid === "hNvQHb") return null; throw new SiteChallenge("changed"); }
      if (typeof p[2] !== "string") throw new SiteChallenge("changed");
      try { return JSON.parse(p[2]); } catch { throw new SiteChallenge("changed"); }
    }
  }
  throw new SiteChallenge("changed");
}

async function call(ctx: Ctx, rpcid: string, payload: unknown[]): Promise<unknown> {
  let tok = ctx.memo.get("tok") as ReturnType<typeof pageTokens> | undefined;
  if (!tok) {
    tok = pageTokens(ctx.doc?.documentElement.innerHTML ?? "");
    if (!tok.at || !tok.bl) throw new SignInNeeded(401);   // the page has no "at" value when nobody is signed in
    ctx.memo.set("tok", tok);
  }
  const reqid = ((ctx.memo.get("reqid") as number | undefined) ?? 100000 + Math.floor(Math.random() * 800000)) + 100000;
  ctx.memo.set("reqid", reqid);
  const q = new URLSearchParams({ rpcids: rpcid, "source-path": "/app", bl: tok.bl, hl: "en", _reqid: String(reqid), rt: "c" });
  if (tok.sid) q.set("f.sid", tok.sid);
  const body = new URLSearchParams({ "f.req": JSON.stringify([[[rpcid, JSON.stringify(payload), null, "generic"]]]), at: tok.at });
  return rpcBody(await ctx.text(`/_/BardChatUi/data/batchexecute?${q}`, { method: "POST", body }), rpcid);
}

const secs = (v: unknown) => { const t = arr(v); return typeof t[0] === "number" ? Math.round(t[0] * 1000 + Number(t[1] ?? 0) / 1e6) : 0; };

/** Chat list body: [_, nextToken?, [[c_id, title, _, _, _, [seconds, nanos]], …]] */
export function mapGeminiList(body: unknown): { items: ListItem[]; next: string | null } {
  const b = arr(body);
  const items = arr(b[2]).map(arr).map((c) => ({ id: geminiId(s(c[0])), title: s(c[1]), updatedAt: secs(c[5]) })).filter((c) => c.id);
  return { items, next: typeof b[1] === "string" && b[1] ? b[1] : null };
}

// Gemini's text stands in for a generated image with a link like this; it isn't part of the answer.
const PLACEHOLDER = /https?:\/\/googleusercontent\.com\/[a-z_]+_content\/\d+(?:_\d+)*\s*/g;

/** One chat body, turns oldest first; the answer is the candidate the person kept (else the first). */
export function mapGeminiChat(id: string, title: string, body: unknown, updatedAt = 0): Imported | null {
  const turns = arr(arr(body)[0]).map(arr).map((t) => {
    const ans = arr(t[3]);
    const cands = arr(ans[0]).map(arr);
    const chosen = typeof ans[3] === "string" ? cands.find((c) => c[0] === ans[3]) : cands[0];
    return { at: secs(t[4]), user: s(arr(arr(t[2])[0])[0]), answer: s(arr(chosen?.[1])[0]).replace(PLACEHOLDER, "").trim() };
  }).sort((a, b) => a.at - b.at);
  const msgs: Msg[] = [];
  for (const t of turns) {
    if (t.user) msgs.push(makeMsg("user", t.user, t.at || undefined));
    if (t.answer) msgs.push(makeMsg("assistant", t.answer, t.at || undefined));
  }
  return done("gemini", id, title, `https://gemini.google.com/app/${id}`, msgs, 0, updatedAt);
}

export const gemini: Connector = {
  site: "gemini",
  verified: true,
  newestFirst: true,
  async *list(ctx) {
    // the web app asks for pinned chats and the rest separately; each list is paged by a token
    for (const pinned of [1, 0]) {
      let next: string | null = null;
      for (let guard = 0; guard < 500; guard++) {
        const page = mapGeminiList(await call(ctx, "MaZiqc", [PAGE, next, [pinned, null, 1]]));
        if (page.items.length) yield page.items;
        if (!page.next || page.next === next || !page.items.length) break;
        next = page.next;
      }
    }
  },
  async read(ctx, item) {
    const body = await call(ctx, "hNvQHb", [`c_${item.id}`, TURNS, null, 1, [0], [4], null, 1]);
    return body == null ? null : mapGeminiChat(item.id, item.title, body, item.updatedAt);
  },
};
