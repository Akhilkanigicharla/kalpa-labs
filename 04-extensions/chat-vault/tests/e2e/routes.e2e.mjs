// The two ways SearchMyAIChats gets a person's chats without copying any AI page (Akhil, 23 Dec 2026: "make it happen …
// get chat history … chats need to connect to links"), checked in a real Chrome with the built extension:
//  1. "Find chats I've opened": the AI chat pages in Chrome's own history become searchable links back to each chat.
//  2. Each site's official export file (MIT/Apache test files shaped like the 2026 exports, tests/fixtures/exports)
//     becomes searchable chats, each linking back to the chat on its site.
// Needs a build made with E2E_HISTORY=1 (a test cannot press Chrome's "Allow" box; the real build asks for it).
// Run: E2E_HISTORY=1 npm run build && node tests/e2e/routes.e2e.mjs. Writes design/routes-report.json and screenshots.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { zipSync } from "fflate";
import { chromium } from "playwright";

const root = path.resolve(import.meta.dirname, "../..");
const ext = path.join(root, ".output/chrome-mv3");
const fx = path.join(root, "tests/fixtures/exports");
const outDir = path.join(root, "design");
const shots = path.join(outDir, "screens");
fs.mkdirSync(shots, { recursive: true });
let failed = false;
const results = [];
const check = (claim, ok, detail = "") => {
	results.push({ claim, ok, detail });
	console.log(`  ${ok ? "✓" : "✗"} ${claim}${detail ? ` (${detail})` : ""}`);
	if (!ok) failed = true;
};
const manifest = JSON.parse(
	fs.readFileSync(path.join(ext, "manifest.json"), "utf8"),
);
if (!manifest.permissions?.includes("history")) {
	console.log("Build with E2E_HISTORY=1 first.");
	process.exit(1);
}

// Chat pages as each site titles its tab (ChatGPT, Claude, DeepSeek, Grok name the chat; Gemini and Copilot don't).
const GPT_REAL = "683cda50-6d38-8009-ad96-01bbdadff1c7"; // also a chat in chatgpt-real.json: the import must fill it in
const VISITS = [
	{
		url: `https://chatgpt.com/c/${GPT_REAL}`,
		title: "Sample Conversation 1 - ChatGPT",
		want: "Sample Conversation 1",
	},
	{
		url: "https://chatgpt.com/c/6a1b2c3d-1111-4222-8333-444455556666",
		title: "Plan a quokka safari - ChatGPT",
		want: "Plan a quokka safari",
	},
	{
		url: "https://claude.ai/chat/0b3f2c1e-aaaa-4bbb-8ccc-0123456789ab",
		title: "Haiku about monsoon - Claude",
		want: "Haiku about monsoon",
	},
	{
		url: "https://gemini.google.com/app/45bd2711b4130be8",
		title: "Gemini",
		want: /^Gemini chat, /,
	},
	{
		url: "https://chat.deepseek.com/a/chat/s/ab12cd34-ef56",
		title: "Fix my SQL joins - DeepSeek",
		want: "Fix my SQL joins",
	},
	{
		url: "https://grok.com/c/0f6e4c3a-1b2c-4d5e-8f90-123456789abc",
		title: "Mars trip budget - Grok",
		want: "Mars trip budget",
	},
	{
		url: "https://www.perplexity.ai/search/how-to-boil-an-egg-Ab3dE9xQRz",
		title: "Perplexity",
		want: "How to boil an egg",
	},
	{
		url: "https://copilot.microsoft.com/chats/AbCdEf12345",
		title: "Microsoft Copilot: Your AI companion",
		want: /^Copilot chat, /,
	},
];
const NOT_CHATS = [
	"https://chatgpt.com/",
	"https://claude.ai/new",
	"https://gemini.google.com/app",
];
const page = (title) =>
	`<!doctype html><html><head><title>${title}</title></head><body><main><p>stand-in page</p></main></body></html>`;

const profile = fs.mkdtempSync(path.join(os.tmpdir(), "smac-routes-"));
const ctx = await chromium.launchPersistentContext(profile, {
	headless: true,
	viewport: { width: 1280, height: 860 },
	...(process.env.CHROME_PATH
		? { executablePath: process.env.CHROME_PATH }
		: { channel: "chromium" }),
	args: [
		"--headless=new",
		`--disable-extensions-except=${ext}`,
		`--load-extension=${ext}`,
		"--no-sandbox",
	],
});
const titles = new Map([
	...VISITS.map((v) => [v.url, v.title]),
	...NOT_CHATS.map((u) => [u, "Home"]),
]);
const hosts = new Set([...titles.keys()].map((u) => new URL(u).host));
for (const h of hosts)
	await ctx.route(`https://${h}/**`, (r) => {
		const u = r.request().url().split("#")[0];
		return r.fulfill({
			contentType: "text/html",
			body: page(titles.get(u) ?? "ChatGPT"),
		});
	});
const outside = [];
ctx.on("request", (req) => {
	const u = req.url(),
		from = req.frame()?.url() ?? "";
	if (
		from.startsWith("chrome-extension://") &&
		!/^(chrome-extension|data|blob):/.test(u)
	)
		outside.push(u);
});

try {
	let [sw] = ctx.serviceWorkers();
	sw ??= await ctx.waitForEvent("serviceworker");
	const id = new URL(sw.url()).host;
	const V = (hash = "") => `chrome-extension://${id}/vault.html${hash}`;
	await new Promise((r) => setTimeout(r, 1200));
	const pg =
		ctx.pages().find((p) => p.url().startsWith(V())) ?? (await ctx.newPage());
	const chats = () =>
		pg.evaluate(
			() =>
				new Promise((res, rej) => {
					const o = indexedDB.open("chat-vault");
					o.onerror = () => rej(o.error);
					o.onsuccess = () => {
						const q = o.result
							.transaction("chats")
							.objectStore("chats")
							.getAll();
						q.onsuccess = () =>
							res(
								q.result.map((c) => ({
									id: c.id,
									site: c.site,
									title: c.title,
									url: c.url,
									source: c.source,
									n: c.messages.length,
								})),
							);
					};
				}),
		);

	// The person opens chats on each site in an ordinary tab (no consent given: no page is read).
	const tab = await ctx.newPage();
	for (const u of [...VISITS.map((v) => v.url), ...NOT_CHATS]) {
		await tab.goto(u);
		await tab.waitForTimeout(150);
	}
	await tab.close();
	await pg.waitForTimeout(800);

	// The person installs the extension and says yes once on its welcome screen.
	const errors = [];
	pg.on("pageerror", (e) => errors.push(String(e?.message ?? e)));
	await pg.goto(V("#welcome"));
	await pg.getByLabel(/I understand/).check();
	await pg.getByRole("button", { name: "Start my vault" }).click();
	await pg.waitForURL(/#search/);

	// ---- route 1: browser history
	await pg.goto(V("#import"));
	await pg.waitForSelector("#historyFind");
	await pg.click("#historyFind");
	await pg
		.waitForSelector("text=/chats? from your history are in the vault/", {
			timeout: 15000,
		})
		.catch(() => {});
	let all = await chats();
	const links = all.filter((c) => c.source === "history");
	check(
		"History: finds every chat page opened on the 7 sites",
		links.length === VISITS.length,
		`${links.length} of ${VISITS.length} found`,
	);
	check(
		"History: leaves out pages that aren't a chat",
		!all.some((c) => NOT_CHATS.includes(c.url)),
	);
	for (const v of VISITS) {
		const c = all.find((x) => x.url === v.url);
		const ok =
			!!c &&
			(typeof v.want === "string" ? c.title === v.want : v.want.test(c.title));
		check(
			`History: ${new URL(v.url).host} chat listed with its link and title`,
			ok,
			c ? `"${c.title}"` : "missing",
		);
	}
	const outsideBefore = outside.length;
	check(
		"History: no AI site was contacted to build the list",
		outsideBefore === 0,
		`${outsideBefore} requests`,
	);
	await pg.screenshot({ path: path.join(shots, "20-history-found-1280.png") });

	const search = async (q, title) => {
		await pg.goto(V("#search"));
		await pg.waitForSelector("#q");
		await pg.fill("#q", "");
		await pg.fill("#q", q);
		return pg
			.waitForFunction(
				(t) =>
					[...document.querySelectorAll(".results .group h3")].some(
						(h) => h.textContent === t,
					),
				title,
				{ timeout: 15000 },
			)
			.then(
				() => true,
				() => false,
			);
	};
	check(
		"History: a chat is found by searching its title",
		await search("quokka safari", "Plan a quokka safari"),
	);
	check(
		"History: Perplexity found by the words in its address",
		await search("boil egg", "How to boil an egg"),
	);
	await pg
		.locator(".results .group h3 a", { hasText: "How to boil an egg" })
		.first()
		.click();
	await pg.waitForSelector("[data-link-only]");
	const open = await pg
		.locator("[data-link-only] a", { hasText: /^Open it on Perplexity$/ })
		.getAttribute("href");
	check(
		"History: the chat opens with a link back to it on the site",
		open === "https://www.perplexity.ai/search/how-to-boil-an-egg-Ab3dE9xQRz",
		open ?? "no link",
	);
	await pg.screenshot({
		path: path.join(shots, "21-history-link-only-chat-1280.png"),
	});

	// ---- route 2: each site's export file
	const f = (n) => fs.readFileSync(path.join(fx, n));
	const gptZip = path.join(profile, "chatgpt-export.zip");
	fs.writeFileSync(
		gptZip,
		zipSync({
			"conversations-000.json": f("chatgpt-real.json"),
			"conversations-001.json": f("chatgpt-dfir-001.json"),
			"export_manifest.json": f("chatgpt-manifest.json"),
			"user.json": Buffer.from('{"id":"user-x"}'),
			"chat.html": Buffer.from("<html></html>"),
		}),
	);
	const geminiZip = path.join(profile, "takeout-20261220.zip");
	fs.writeFileSync(
		geminiZip,
		zipSync({
			"Takeout/My Activity/Gemini Apps/MyActivity.html": f("gemini-imbue.html"),
			"Takeout/archive_browser.html": Buffer.from("<html>index</html>"),
		}),
	);
	const files = [
		gptZip,
		geminiZip,
		...[
			"claude-bruhs.json",
			"deepseek-dfir.json",
			"grok-bruhs.json",
			"perplexity-conversations-20260901_101500-3fa9c2.json",
			"copilot-activity-history.csv",
			"gemini-threadvault.json",
			"claude-manifest.json",
		].map((n) => path.join(fx, n)),
	];
	await pg.goto(V("#import"));
	await pg.waitForSelector("#files", { state: "attached" });
	await pg.setInputFiles("#files", files);
	await pg
		.waitForSelector("#importOut .notice", { timeout: 30000 })
		.catch(() => {});
	const note = (await pg.locator("#importOut").innerText()).replace(
		/\s+/g,
		" ",
	);
	check(
		"Exports: one go brings in all 7 sites' files",
		[
			"ChatGPT",
			"Claude",
			"Gemini",
			"DeepSeek",
			"Grok",
			"Perplexity",
			"Copilot",
		].every((s) => note.includes(s)),
		note.slice(0, 160),
	);
	check(
		"Exports: Claude's list of download links is explained, not shown as an error",
		/Claude's list of download links/.test(note) &&
			!/claude-manifest\.json: no chats/.test(note),
	);
	await pg.screenshot({
		path: path.join(shots, "22-exports-imported-1280.png"),
	});
	all = await chats();
	const LINK = {
		chatgpt: /^https:\/\/chatgpt\.com\/c\/[\w-]+$/,
		claude: /^https:\/\/claude\.ai\/chat\/[\w-]+$/,
		deepseek: /^https:\/\/chat\.deepseek\.com\/a\/chat\/s\/[\w-]+$/,
		grok: /^https:\/\/grok\.com\/c\/[\w-]+$/,
		gemini: /^https:\/\/gemini\.google\.com\/app(\/[\w-]+)?$/,
		perplexity: /^https:\/\/www\.perplexity\.ai\/search\/[\w-]+$/,
		copilot: /^https:\/\/copilot\.microsoft\.com\/$/,
	};
	for (const [site, re] of Object.entries(LINK)) {
		const got = all.filter((c) => c.site === site && c.source === "import");
		check(
			`Exports: ${site} chats have their words and a link back`,
			got.length > 0 && got.every((c) => c.n > 0 && re.test(c.url)),
			`${got.length} chats, e.g. ${got[0]?.url ?? "none"}`,
		);
	}
	const merged = all.find((c) => c.url === `https://chatgpt.com/c/${GPT_REAL}`);
	check(
		"Exports: a chat first found in history is filled in by the export (one chat, not two)",
		!!merged &&
			merged.n > 0 &&
			merged.source === "import" &&
			all.filter((c) => c.url === merged?.url).length === 1,
		merged ? `${merged.n} messages` : "missing",
	);
	check(
		"Exports: words inside an imported Claude chat are searchable",
		await search("feed the starter", "Sourdough for the weekend"),
	);
	await pg
		.locator(".results .group h3 a", { hasText: "Sourdough for the weekend" })
		.first()
		.click();
	await pg.waitForSelector("article.msg");
	check(
		"Exports: an imported chat shows its messages, not the link-only note",
		(await pg.locator("[data-link-only]").count()) === 0 &&
			(await pg.locator("article.msg").count()) > 1,
	);

	// ---- saving on visit stays off unless the person turns it on, with the terms named first
	await pg.goto(V("#settings"));
	await pg.waitForSelector("label.check");
	let said = "";
	pg.once("dialog", (d) => {
		said = d.message();
		return d.dismiss();
	});
	await pg
		.locator("label.check", { hasText: /^Perplexity$/ })
		.locator("input")
		.check()
		.catch(() => {});
	await pg.waitForTimeout(300);
	const auto = await pg.evaluate(
		async () => (await chrome.storage.local.get("autoSave")).autoSave ?? [],
	);
	check(
		"Auto-save: off by default, and turning it on names the site's terms first",
		Array.isArray(auto) &&
			auto.length === 0 &&
			/terms of use ban copying/.test(said),
		said.slice(0, 80) || "no warning",
	);

	// ---- the person can take the history links away again
	await pg.goto(V("#import"));
	await pg.waitForSelector("#historyStop");
	pg.once("dialog", (d) => d.accept());
	await pg.click("#historyStop");
	await pg.waitForTimeout(800);
	all = await chats();
	check(
		"History: 'Stop and remove these links' removes only the links",
		!all.some((c) => c.source === "history") &&
			all.some((c) => c.source === "import"),
		`${all.length} chats left`,
	);
	check(
		"No page errors in the vault",
		errors.length === 0,
		errors.slice(0, 2).join(" | "),
	);
	check(
		"No network requests from the extension during all of the above",
		outside.length === 0,
		outside.slice(0, 3).join(" ") || "0 requests",
	);
} catch (e) {
	check("routes run finished", false, String(e?.message ?? e).slice(0, 300));
	for (const [i, p] of ctx.pages().entries())
		await p
			.screenshot({ path: path.join(shots, `29-routes-failed-${i}.png`) })
			.catch(() => {});
} finally {
	fs.writeFileSync(
		path.join(outDir, "routes-report.json"),
		JSON.stringify({ at: new Date().toISOString(), results }, null, 2),
	);
	await ctx.close();
}
console.log(failed ? "ROUTES: SOME FAILED" : "ROUTES: ALL PASSED");
process.exit(failed ? 1 : 0);
