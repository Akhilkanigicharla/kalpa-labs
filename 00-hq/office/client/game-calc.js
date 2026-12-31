// The CEO Room's game numbers, counted from the same quest marks and by the same rules as the Kingdom (GAME is built from its page).
window.gameCalc = game => {
  const at = {}, st = {}, by = {}; for (const r of game.status || []) { st[r.id] = r.data.s; at[r.id] = r.data.at; by[r.id] = r.data.by; }
  const day = iso => iso ? new Date(Date.parse(iso) + 198e5).toISOString().slice(0, 10) : null, done = GAME.quests.filter(q => st[q.id] === "done");
  const mine = Object.keys(st).filter(id => by[id] !== "brain"), days = new Set(mine.filter(id => st[id] !== "todo").map(id => day(at[id])).filter(Boolean));
  const bounty = new Set(done.filter(q => by[q.id] !== "brain").map(q => day(at[q.id])).filter(Boolean));
  const xp = done.reduce((a, q) => a + q.xp, 0) + bounty.size * 25;
  let streak = 0, rest = null; const d = new Date(Date.now() + 198e5), key = x => x.toISOString().slice(0, 10), back = () => d.setUTCDate(d.getUTCDate() - 1);
  if (!days.has(key(d))) back();
  for (let i = 0; i < 400; i++) {
    if (days.has(key(d))) { streak++; back(); continue; }
    const p = new Date(d); p.setUTCDate(p.getUTCDate() - 1);
    if (!(streak && days.has(key(p)) && (rest === null || streak - rest >= 6))) break;
    rest = streak; back();
  }
  const open = GAME.quests.length - done.length, claim = (game.ready || []).filter(r => st[r.id] !== "done").length;
  const row = (metric, value) => ({ metric, value });
  return {
    game_stats: { rows: [row("level", GAME.levels.filter(x => xp >= x).length), row("streak", streak), row("xp", xp), row("quests_done", done.length), row("quests_total", GAME.quests.length),
      row("overall_pct", Math.round(done.length / GAME.quests.length * 100)), row("report_date", new Date().toLocaleDateString("en-IN", { timeZone: "Asia/Kolkata", day: "numeric", month: "short", year: "numeric" })),
      row("ceo_note", claim ? claim + (claim === 1 ? " quest looks" : " quests look") + " finished and can be claimed in the Kingdom." : open + " quests to go.")] },
    game_worlds: { rows: GAME.worlds.map(w => { const q = GAME.quests.filter(x => x.u === w.id); return { world: w.name, pct: Math.round(q.filter(x => st[x.id] === "done").length / q.length * 100) }; }) },
  };
};
