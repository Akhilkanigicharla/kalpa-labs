// Reads and saves. Stored rows are already JSON text, so answers are joined, not parsed: the free plan gives 10 ms of CPU a request.
const COLLS = ["status", "builds", "reports", "launch", "company", "map", "ready"];
const q = s => JSON.stringify(s);
export const json = (text, status = 200) => new Response(text, { status, headers: { "content-type": "application/json; charset=utf-8" } });

export async function gameJson(env, quests) {
  const { results } = await env.DB.prepare("SELECT coll,id,body FROM office_docs ORDER BY coll,id").all();
  const out = Object.fromEntries(COLLS.map(c => [c, []]));
  for (const r of results) if (out[r.coll]) out[r.coll].push(`{"id":${q(r.id)},"data":${r.body}}`);
  return `{${COLLS.map(c => `${q(c)}:[${out[c].join(",")}]`).join(",")},"quests":${quests}}`;
}

export async function dataJson(env, quests) {
  const [{ results }, game] = await Promise.all([env.DB.prepare("SELECT id,at,body FROM office_datasets").all(), gameJson(env, quests)]);
  return `{"sets":[${results.map(r => `{"id":${q(r.id)},"at":${q(r.at)},"rows":${r.body}}`).join(",")}],"game":${game}}`;
}

export const put = (env, coll, id, value) => env.DB.prepare("INSERT INTO office_docs(coll,id,body,at) VALUES(?,?,?,?) ON CONFLICT(coll,id) DO UPDATE SET body=excluded.body,at=excluded.at")
  .bind(coll, id, JSON.stringify(value), value.at || new Date().toISOString()).run();
export const get = async (env, coll, id) => { const r = await env.DB.prepare("SELECT body FROM office_docs WHERE coll=? AND id=?").bind(coll, id).first(); return r ? JSON.parse(r.body) : null; };
