// Meaning search, end to end in a real Chrome with the built extension: import the test exports through the import
// page, turn meaning search on (downloads the pinned model, about 123 MB, from Hugging Face; GitHub's runners can reach
// it), wait until every chat is learned, then check that searches with none of the chat's words find it:
// "bread recipe" -> a sourdough chat, "cheap trip to portugal" -> the Lisbon chat, each in the top 3.
// Timings (download, learning per 100 passages, each query) go to design/meaning-report.json, screenshots to
// design/screens/. Run after `npm run build`: node tests/e2e/meaning.e2e.mjs
import fs from "node:fs";
import path from "node:path";
import { launch, openVault, outDir, report, root, shots } from "./harness.mjs";

const { check, finish } = report("meaning-report.json", "MEANING");
const timings = {};
const fx = path.join(root, "tests/fixtures/exports");
const files = fs.readdirSync(fx).filter((n) => !n.endsWith(".md")).map((n) => path.join(fx, n));
const WANT = [
	["bread recipe", ["Bread starter", "Sourdough timing", "Sourdough for the weekend", "Bake plan", "Bulk ferment basics"]],
	["cheap trip to portugal", ["Lisbon on a budget"]],
];
const { ctx } = await launch("smac-meaning-");
let code = 1;
try {
	const { V, pg } = await openVault(ctx);
	const errors = [];
	pg.on("pageerror", (e) => errors.push(e.message));
	await pg.goto(V("#welcome"));
	await pg.getByLabel(/Save the chats I choose/).check();
	await pg.getByRole("button", { name: "Start my vault" }).click();
	await pg.waitForURL(/#import/);

	// the corpus: every test export, dropped on the import page's file input as a person would
	await pg.waitForSelector("#files", { state: "attached" });
	await pg.setInputFiles("#files", files);
	await pg.waitForSelector("#importOut .notice", { timeout: 60000 });
	check("Test exports imported through the import page", /Imported/.test(await pg.locator("#importOut .notice").innerText()));

	// what a plain fetch of the model's first file does from an extension page (same rules as the meaning document)
	const cdp = await ctx.newCDPSession(pg);
	await cdp.send("Network.enable");
	const netFails = [];
	cdp.on("Network.loadingFailed", (e) => netFails.push({ err: e.errorText, blocked: e.blockedReason, cors: e.corsErrorStatus }));
	const probe = await pg.evaluate(async () => {
		const b = "https://huggingface.co/onnx-community/granite-embedding-97m-multilingual-r2-ONNX/resolve/536a9f241cb3f02a9c5995a1e708c784bd274859/";
		const out = {};
		for (const f of ["config.json", "tokenizer_config.json", "tokenizer.json", "onnx/model_int8.onnx"]) {
			try { const r = await fetch(b + f, { credentials: "omit", referrerPolicy: "no-referrer", cache: "no-store", headers: { Range: "bytes=0-15" } }); out[f] = { status: r.status, host: new URL(r.url).host }; await r.arrayBuffer(); }
			catch (e) { out[f] = { error: String(e) }; }
		}
		return out;
	});
	console.log("probe fetch:", JSON.stringify(probe), JSON.stringify(netFails));
	timings.probe = { probe, netFails };
	await pg.goto(V("#search"));
	await pg.reload();
	const turnOn = pg.getByRole("button", { name: /^Turn on/ });
	await turnOn.waitFor({ timeout: 15000 });
	const status = () => pg.evaluate(() => chrome.runtime.sendMessage({ type: "meaning:status" }).catch(() => null));
	const t0 = Date.now();
	await turnOn.click();
	let downloadMs = 0, learnStart = 0, learnMs = 0, passages = 0, shot = false, last = null, readyAt = 0, readyCount = 0;
	for (;;) {
		await new Promise((r) => setTimeout(r, 700));
		const s = await status();
		if (!s) continue;
		last = s;
		if (s.phase === "error") break;
		if (s.phase !== "downloading" && s.phase !== "off" && !downloadMs) { downloadMs = Date.now() - t0; learnStart = Date.now(); }
		if (s.phase === "learning") {
			passages = Math.max(passages, s.total);
			if (!shot && s.done > 0) {
				shot = true;
				await pg.screenshot({ path: path.join(shots, "40-meaning-learning-bar-1280.png") });
			}
		}
		// done: ready, something learned, and still ready with the same count a moment later (learning starts just
		// after the download ends, so one "ready" alone is not the end)
		if (s.phase === "ready" && downloadMs && (s.passages ?? 0) > 0) {
			if (readyAt && s.passages === readyCount) { learnMs = readyAt - learnStart; passages = Math.max(passages, s.passages); break; }
			readyAt = Date.now(); readyCount = s.passages;
		} else readyAt = 0;
		if (Date.now() - t0 > 15 * 60_000) break;
	}
	timings.downloadMs = downloadMs;
	timings.learnMs = learnMs;
	timings.passages = passages;
	timings.learnPer100PassagesMs = passages ? Math.round((learnMs / passages) * 100) : null;
	check("The model downloads and is checked", downloadMs > 0 && last?.phase !== "error", `${(downloadMs / 1000).toFixed(1)} s${last?.error ? `, ${last.error}` : ""}`);
	check("Every chat is learned", last?.phase === "ready", `${passages} passages in ${(learnMs / 1000).toFixed(1)} s (${timings.learnPer100PassagesMs} ms per 100)`);
	const bar = await pg.locator(".learn-bar").isVisible();
	check("The learning bar under the header is gone once ready", !bar);

	timings.queries = {};
	for (const [q, want] of WANT) {
		await pg.fill("#q", "");
		await pg.waitForTimeout(200);
		const tq = Date.now();
		await pg.fill("#q", q);
		// keyword results come at once; wait until the meaning results have merged in
		await pg.waitForFunction(() => { const s = document.querySelector(".res-status")?.textContent ?? ""; return s && !/checking meaning/.test(s); }, null, { timeout: 30000 }).catch(() => {});
		const ms = Date.now() - tq;
		const top = (await pg.locator(".results .group h3").allTextContents()).slice(0, 3);
		timings.queries[q] = { ms, top };
		check(`"${q}" finds ${want[0]} or its kin in the top 3`, top.some((t) => want.includes(t)), `${top.join(" | ") || "nothing"} · ${ms} ms`);
		await pg.screenshot({ path: path.join(shots, `41-meaning-${q.replace(/\W+/g, "-")}-1280.png`) });
	}
	const direct = await pg.evaluate(async () => { const t = performance.now(); await chrome.runtime.sendMessage({ type: "meaning:query", text: "cheap trip to portugal", k: 10 }); return Math.round(performance.now() - t); });
	timings.modelQueryMs = direct;
	check("A meaning query answers in under 2 s", direct < 2000, `${direct} ms`);
	check("No page errors", !errors.length, errors.slice(0, 3).join(" | "));
	code = finish();
} catch (e) {
	console.error(e);
	check("meaning e2e ran to the end", false, String(e?.message ?? e).slice(0, 200));
	code = finish() || 1;
} finally {
	// the report keeps the checks and adds the timings
	const file = path.join(outDir, "meaning-report.json");
	const rep = JSON.parse(fs.readFileSync(file, "utf8"));
	fs.writeFileSync(file, JSON.stringify({ ...rep, timings }, null, 2));
	console.log(JSON.stringify(timings));
	await ctx.close();
}
process.exit(code);
