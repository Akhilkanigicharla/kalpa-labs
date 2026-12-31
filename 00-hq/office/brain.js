// The company brain's part of the game: read the quests, start the ones that are its own, and mark one only with proof this Worker
// has checked itself. It never touches Akhil's quests, locked or parked ones, or anything already won.
import { get, put } from "./data.js";
import { log } from "./auth.js";

const HOSTS = ["kalpalabs.dpdns.org", "chromewebstore.google.com"];
const no = (status, why) => ({ status, body: { ok: false, why } });

export async function questList(env, quests) {
  const { results } = await env.DB.prepare("SELECT coll,id,body FROM office_docs WHERE coll IN ('status','ready')").all();
  const st = {}, ready = {}; for (const r of results) (r.coll === "status" ? st : ready)[r.id] = JSON.parse(r.body);
  return quests.map(({ id, data }) => ({ id, ...data, state: ready[id] && (st[id] || {}).s !== "done" ? "waits for Akhil's tap" : (st[id] || {}).s || "todo" }))
    .filter(x => x.who === "brain" && x.state !== "done").sort((a, b) => a.order - b.order);
}

// Each quest names the one kind of proof that fits it, so any merged change or any page can't pass for the real thing.
export async function check(rule, proof, id, env, ask = fetch) {
  const text = async url => { const r = await ask(url, { headers: { "user-agent": "kalpa-office" }, redirect: "manual", signal: AbortSignal.timeout(8000) }); if (!r.ok) throw new Error(`it answered ${r.status}`); return r.text(); };
  const says = (body, words) => typeof words === "string" && words.trim().length >= 12 && body.replace(/\s+/g, " ").includes(words.trim().replace(/\s+/g, " "));
  try {
    if (rule.kind === "pr") {
      if (!Number.isInteger(proof.number) || proof.number < 1) return "give the pull request number";
      const p = JSON.parse(await text(`https://api.github.com/repos/${env.REPO}/pulls/${proof.number}`));
      if (!p.merged) return "that pull request isn't merged";
      if (p.base.ref !== "main") return "it wasn't merged into main";
      if (!new RegExp(`\\bquest ${id}\\b`, "i").test(`${p.title}\n${p.body}`)) return `the pull request must say "quest ${id}"`;
      return { text: `Merged change ${proof.number}`, url: `https://github.com/${env.REPO}/pull/${proof.number}` };
    }
    if (rule.kind === "file") {
      if (typeof proof.path !== "string" || !proof.path.startsWith(rule.folder) || !/^[\w./-]+$/.test(proof.path) || proof.path.includes("..")) return `the file must be inside ${rule.folder}`;
      if (!says(await text(`https://raw.githubusercontent.com/${env.REPO}/main/${proof.path}`), proof.words)) return "the file on main doesn't hold those words (12 letters or more)";
      return { text: proof.path.split("/").pop(), url: `https://github.com/${env.REPO}/blob/main/${proof.path}` };
    }
    if (rule.kind === "page") {
      const u = new URL(rule.url); if (!HOSTS.includes(u.host)) return "that page isn't one of ours";
      const body = (await text(rule.url)).replace(/<script[\s\S]*?<\/script>|<[^>]+>/g, " ").replace(/&amp;/g, "&");
      if (rule.users) { const m = /([\d,]+) users/.exec(body), n = m ? Number(m[1].replace(/,/g, "")) : 0; return n >= rule.users ? { text: `${n} users in the store`, url: rule.url } : `the store shows ${m ? n : "no"} users; ${rule.users} are needed`; }
      return says(body, proof.words) ? { text: "Read on the live page", url: rule.url } : "the live page doesn't show those words (12 letters or more)";
    }
  } catch (e) { return `the proof could not be opened now (${String(e.message).slice(0, 60)}); try again later`; }
  return "this quest has no proof rule yet";
}

export async function mark(env, quests, input, ask = fetch) {
  const { id, s, note, proof } = input || {}, quest = quests.find(x => x.id === id); if (!quest) return no(404, "no such quest");
  const d = quest.data, was = await get(env, "status", id), at = new Date().toISOString();
  if (d.who !== "brain") return no(403, { sir: "only Akhil can do this quest", locked: "another quest has to be won first", parked: "Akhil parked this quest" }[d.who] || "this quest isn't the brain's");
  if (was && was.s === "done") return no(409, "already won");
  if (s === "doing") { await put(env, "status", id, { s, at, by: "brain" }); await log(env, "brain doing", id); return { status: 200, body: { ok: true } }; }
  if (s !== "done") return no(400, "say doing or done");
  const found = await check(d.proof || {}, proof || {}, id, env, ask); if (typeof found === "string") return no(422, found);
  if (d.top === "ready") { await put(env, "ready", id, { why: String(note || "").replace(/\s+/g, " ").slice(0, 200), proof: found, at, by: "brain" }); await log(env, "brain ready", id); return { status: 200, body: { ok: true, now: "waits for Akhil's tap" } }; }
  await put(env, "status", id, { s, at, by: "brain", proof: found }); await log(env, "brain done", `${id} ${found.url}`);
  return { status: 200, body: { ok: true, now: "done" } };
}
