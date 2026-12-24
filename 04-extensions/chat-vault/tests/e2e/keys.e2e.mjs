// Search from anywhere and keyboard all the way, in a real Chrome with the built extension:
//  - the address bar keyword "ai" is registered and the background answers quick searches from its cached index
//    (the side panel's path; Chrome's own address-bar box cannot be typed into by a test);
//  - in the vault: Ctrl+K and / focus the box, arrows pick a result, Enter opens it at the matching message, Esc clears
//    then leaves, Alt+2 toggles Claude, ? opens the shortcuts sheet and keeps focus inside;
//  - typing stays quick with 5,000 chats: time from each key to its results, written to design/keys-report.json.
// Run after `npm run build`: node tests/e2e/keys.e2e.mjs
import fs from "node:fs";
import path from "node:path";
import { launch, openVault, outDir, report, shots } from "./harness.mjs";

const { check, finish } = report("keys-report.json", "KEYS");
const timings = {};
const { ctx } = await launch("smac-keys-");
let code = 1;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
try {
	const { V, pg } = await openVault(ctx);
	const errors = [];
	pg.on("pageerror", (e) => errors.push(e.message));
	let [sw] = ctx.serviceWorkers();
	sw ??= await ctx.waitForEvent("serviceworker");
	check("Address bar keyword is \"ai\"", (await sw.evaluate(() => chrome.runtime.getManifest().omnibox?.keyword)) === "ai");

	await pg.goto(V("#welcome"));
	await pg.getByText("Or look around with 6 sample chats first").click();
	await pg.waitForSelector(".search-view");

	const quick = await pg.evaluate(() => chrome.runtime.sendMessage({ type: "quick:search", text: "python duplicates", limit: 5 }));
	check("Background quick search finds the chat (address bar and side panel path)", quick?.hits?.[0]?.title === "Python: remove duplicates from a list", quick?.hits?.map((x) => x.title).join(" | "));

	// keyboard in the vault
	await pg.locator("main").click({ position: { x: 5, y: 5 } });
	await pg.keyboard.press("Control+k");
	check("Ctrl+K puts you in the search box", (await pg.evaluate(() => document.activeElement?.id)) === "q");
	await pg.keyboard.type("python dup");
	await pg.waitForSelector(".results [role=option]");
	await pg.waitForFunction(() => [...document.querySelectorAll(".results mark")].some((x) => x.textContent.toLowerCase().startsWith("dup")), null, { timeout: 5000 }).catch(() => {});
	const marks = await pg.$$eval(".results mark", (m) => [...new Set(m.map((x) => x.textContent.toLowerCase()))]);
	check("Every searched word is marked", marks.includes("python") && marks.some((m) => m.startsWith("dup")), marks.join(", "));
	await pg.keyboard.press("ArrowDown");
	const active = await pg.getAttribute("#q", "aria-activedescendant");
	check("Down picks the first result (aria-activedescendant)", active === "res-0" && (await pg.getAttribute("#res-0", "aria-selected")) === "true");
	await pg.screenshot({ path: path.join(shots, "45-keys-picked-1280.png") });
	await pg.keyboard.press("Enter");
	await pg.waitForURL(/#chat\//);
	check("Enter opens the saved chat at the matching message", /#chat\/[^/]+\/\d+$/.test(pg.url()));
	await pg.waitForSelector("mark.hl", { timeout: 5000 }).catch(() => {});
	check("In the chat, the searched words are marked", (await pg.locator("mark.hl").count()) > 0);

	await pg.goto(V("#search"));
	await pg.waitForSelector(".search-view");
	await pg.locator("main").click({ position: { x: 5, y: 5 } });
	await pg.keyboard.press("/");
	check("/ puts you in the search box", (await pg.evaluate(() => document.activeElement?.id)) === "q");
	await pg.keyboard.type("refund");
	await wait(400);   // let the typed words settle before the filter key
	await pg.keyboard.press("Alt+2");
	await pg.waitForFunction(() => /from claude/.test(document.querySelector("#q")?.value ?? ""), null, { timeout: 3000 }).catch(() => {});
	check("Alt+2 adds the Claude filter", /from claude/.test(await pg.inputValue("#q")) && (await pg.getAttribute('.site-tog[data-s="claude"]', "aria-pressed")) === "true");
	await pg.keyboard.press("Alt+2");
	await wait(200);
	check("Alt+2 again takes it away", (await pg.inputValue("#q")) === "refund");
	await pg.keyboard.press("Escape");
	check("Esc clears the words", (await pg.inputValue("#q")) === "");
	await pg.keyboard.press("Escape");
	check("A second Esc leaves the box", (await pg.evaluate(() => document.activeElement?.id)) !== "q");
	await pg.keyboard.press("?");
	await wait(200);
	check("? opens the shortcuts sheet", await pg.evaluate(() => document.getElementById("help").open));
	for (let i = 0; i < 4; i++) await pg.keyboard.press("Tab");
	check("Tab stays inside the sheet", await pg.evaluate(() => !!document.activeElement?.closest("dialog")));
	await pg.screenshot({ path: path.join(shots, "46-keys-shortcuts-1280.png") });
	await pg.keyboard.press("Escape");
	check("Esc closes the sheet", !(await pg.evaluate(() => document.getElementById("help").open)));

	// 5,000 chats: seed the vault directly, then time each key to its results
	await pg.evaluate(async () => {
		const T = { cooking: "sourdough starter proof bread oven flour recipe pasta sauce garlic", travel: "lisbon portugal budget flight hotel train itinerary museum beach visa", code: "python javascript function error array list sql query index docker", money: "savings interest compound budget invoice tax salary loan refund bank" };
		const G = "the a with for and then so because when this that your you can should try use".split(" ");
		const names = Object.keys(T);
		let s = 42;
		const r = () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; };
		const pick = (a) => a[Math.floor(r() * a.length)];
		const sites = ["chatgpt", "claude", "gemini", "deepseek", "grok", "perplexity", "copilot"];
		const db = await new Promise((res, rej) => { const o = indexedDB.open("chat-vault"); o.onsuccess = () => res(o.result); o.onerror = () => rej(o.error); });
		const tx = db.transaction("chats", "readwrite");
		for (let i = 0; i < 5000; i++) {
			const words = T[pick(names)].split(" ");
			const say = (n) => Array.from({ length: n }, () => (r() < 0.45 ? pick(words) : pick(G))).join(" ");
			const at = Date.now() - Math.floor(r() * 400) * 864e5;
			const messages = [];
			for (let k = 0; k < 4; k++) {
				messages.push({ key: `u${i}-${k}`, role: "user", text: `${say(14)}?`, code: [], ts: at + k * 60000 });
				messages.push({ key: `a${i}-${k}`, role: "assistant", text: `${say(110)}.`, code: [], ts: at + k * 60000 + 20000 });
			}
			const site = sites[i % 7];
			tx.objectStore("chats").put({ id: `${site}:syn-${i}`, site, siteChatId: `syn-${i}`, title: `${pick(words)} ${pick(words)} ${pick(words)}`, url: "", createdAt: at, updatedAt: at, savedAt: at, source: "import", folderId: null, tags: [], pinned: false, messages });
		}
		await new Promise((res) => { tx.oncomplete = res; });
	});
	const tOpen = Date.now();
	await pg.reload();
	await pg.waitForSelector(".search-view", { timeout: 60000 });
	timings.openWith5000ChatsMs = Date.now() - tOpen;
	await pg.focus("#q");
	await pg.evaluate(() => {
		window.__lat = [];
		document.getElementById("q").addEventListener("keydown", () => { window.__k = performance.now(); });
		new MutationObserver(() => { if (window.__k) { window.__lat.push(performance.now() - window.__k); window.__k = 0; } }).observe(document.getElementById("results"), { childList: true });
	});
	const all = [];
	timings.perQuery = {};
	for (const q of ["python error", "sourdough starter", "budget lisbon"]) {
		await pg.fill("#q", "");
		await wait(300);
		await pg.evaluate(() => { window.__lat = []; });
		for (const ch of q) { await pg.keyboard.type(ch); await wait(150); }
		const lat = await pg.evaluate(() => window.__lat.map((x) => Math.round(x)));
		timings.perQuery[q] = lat;
		all.push(...lat);
	}
	all.sort((a, b) => a - b);
	const at = (x) => all[Math.min(all.length - 1, Math.floor(all.length * x))];
	timings.keyToResultsMs = { median: at(0.5), p90: at(0.9), max: all[all.length - 1], keys: all.length };
	await pg.screenshot({ path: path.join(shots, "47-keys-5000-chats-1280.png") });
	check("With 5,000 chats, results follow each key quickly (median under 100 ms)", at(0.5) < 100, `median ${at(0.5)} ms, p90 ${at(0.9)} ms over ${all.length} keys; vault opened in ${timings.openWith5000ChatsMs} ms`);
	check("No page errors", !errors.length, errors.slice(0, 3).join(" | "));
	code = finish();
} catch (e) {
	console.error(e);
	check("keys e2e ran to the end", false, String(e?.message ?? e).slice(0, 200));
	code = finish() || 1;
} finally {
	const file = path.join(outDir, "keys-report.json");
	const rep = JSON.parse(fs.readFileSync(file, "utf8"));
	fs.writeFileSync(file, JSON.stringify({ ...rep, timings }, null, 2));
	console.log(JSON.stringify(timings));
	await ctx.close();
}
process.exit(code);
