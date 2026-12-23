// Checks what SearchMyAIChats promises on its product page and in its store text, one claim at a time, in a real Chrome
// with the built extension loaded. Akhil asked on 23 Dec 2026: "are you really able to do what you are claiming".
// Each AI site is a stand-in page shaped like that site's current markup (the selectors in lib/sites.ts, as other
// maintained exporters read them in Dec 2026). A real signed-in page can still differ: that check is by hand (HANDOVER.md).
// Prints one line per claim and writes design/claims-report.json. Run after `npm run build`: node tests/e2e/claims.e2e.mjs
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { chromium } from "playwright";

const root = path.resolve(import.meta.dirname, "../..");
const ext = path.join(root, ".output/chrome-mv3");
const outDir = path.join(root, "design");
fs.mkdirSync(outDir, { recursive: true });
let failed = false;
const results = [];
const check = (claim, ok, detail = "") => {
	results.push({ claim, ok, detail });
	console.log(`  ${ok ? "✓" : "✗"} ${claim}${detail ? ` (${detail})` : ""}`);
	if (!ok) failed = true;
};
const html = (title, body) =>
	`<!doctype html><html><head><title>${title}</title></head><body><main>${body}</main></body></html>`;

// One stand-in chat per site, each with a word found nowhere else, so the vault search can prove it was saved.
const SITES = [
	{
		id: "chatgpt",
		url: "https://chatgpt.com/c/claim-gpt-1",
		word: "aardvarkgpt",
		page: (w) =>
			html(
				"Reverse a string - ChatGPT",
				`<div data-turn-key="t1"><div data-content-search-unit-key="m1:user"><span class="sr-only">You said:</span>How do I reverse a string ${w}?</div></div>
     <div data-turn-key="t2"><div data-content-search-unit-key="m2:assistant"><div data-assistant-markdown><p>Use slicing:</p><pre><code class="language-python">s[::-1]</code></pre></div></div></div>`,
			),
	},
	{
		id: "claude",
		url: "https://claude.ai/chat/claim-claude-1",
		word: "aardvarkclaude",
		page: (w) =>
			html(
				"Haiku - Claude",
				`<div data-testid="user-message">Write a haiku about ${w}</div><div data-testid="assistant-message"><div data-cds="TurnStatus">Thought for 3s</div><div class="font-claude-response"><p>Leaves fall slowly down</p></div></div>`,
			),
	},
	{
		id: "gemini",
		url: "https://gemini.google.com/app/45bd2711b4130be8",
		word: "aardvarkgemini",
		page: (w) =>
			html(
				"Gemini",
				`<user-query><div class="query-text">Capital of India ${w}?</div></user-query><model-response><message-content><div class="markdown"><p>New Delhi</p></div></message-content></model-response>`,
			),
	},
	{
		id: "deepseek",
		url: "https://chat.deepseek.com/a/chat/s/claim-ds-1",
		word: "aardvarkdeepseek",
		page: (w) =>
			html(
				"SQL totals - DeepSeek",
				`<div class="ds-message"><div>Monthly totals in SQL ${w}</div></div><div class="ds-message"><div class="ds-think-content"><div class="ds-markdown">thinking…</div></div><div class="ds-markdown"><pre><code class="language-sql">SELECT month, SUM(amount) FROM t GROUP BY month;</code></pre></div></div>`,
			),
	},
	{
		id: "grok",
		url: "https://grok.com/c/0f1e2d3c-aaaa-bbbb-cccc-1234567890ab",
		word: "aardvarkgrok",
		page: (w) =>
			html(
				"Weekend plan - Grok",
				`<div data-testid="user-message">Weekend plan for Hyderabad ${w}</div><div data-testid="assistant-message"><div class="response-content-markdown"><p>Visit Golconda Fort.</p></div></div>`,
			),
	},
	{
		id: "perplexity",
		url: "https://www.perplexity.ai/search/claim-pplx-1",
		word: "aardvarkpplx",
		page: (w) =>
			html(
				"UPI vs NEFT | Perplexity",
				`<div class="group/query"><div class="whitespace-pre-line">UPI vs NEFT ${w}</div></div><div id="markdown-content-0"><div class="prose"><p>UPI is instant.</p></div></div>`,
			),
	},
	{
		id: "copilot",
		url: "https://copilot.microsoft.com/chats/claimcopilot1",
		word: "aardvarkcopilot",
		page: (w) =>
			html(
				"Microsoft Copilot: Translate",
				`<div class="group/user-message"><div data-content="user-message">Translate hello ${w}</div></div><div class="group/ai-message"><div data-content="ai-message"><p>Hola</p></div></div>`,
			),
	},
];

// 5,000 chats in ChatGPT's export format (conversations.json), to test search speed on a big history.
const BIG = 5000;
const bigExport = () =>
	JSON.stringify(
		Array.from({ length: BIG }, (_, i) => ({
			conversation_id: `bulk-${i}`,
			title: `Bulk chat ${i}`,
			create_time: 1760000000 + i * 600,
			update_time: 1760000000 + i * 600,
			current_node: "a",
			mapping: {
				root: { id: "root", children: ["q"] },
				q: {
					id: "q",
					parent: "root",
					children: ["a"],
					message: {
						author: { role: "user" },
						content: {
							content_type: "text",
							parts: [
								`Question ${i} about budgets, travel, recipes and code number ${i}`,
							],
						},
					},
				},
				a: {
					id: "a",
					parent: "q",
					children: [],
					message: {
						author: { role: "assistant" },
						content: {
							content_type: "text",
							parts: [
								`Answer ${i}: ${i === 4321 ? "the zanzibarquokka plan" : i === 1234 ? "the pomegranatewolf recipe" : "a long reply about planning, cooking and writing tidy code"} `.repeat(
									6,
								),
							],
						},
					},
				},
			},
		})),
	);

const profile = fs.mkdtempSync(path.join(os.tmpdir(), "smac-claims-"));
const ctx = await chromium.launchPersistentContext(profile, {
	headless: true,
	acceptDownloads: true,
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
const pages = new Map(SITES.map((s) => [new URL(s.url).host, s]));
for (const s of SITES)
	await ctx.route(`https://${new URL(s.url).host}/**`, (r) =>
		r.fulfill({ contentType: "text/html", body: s.page(s.word) }),
	);
await ctx.route("https://chat.openai.com/**", (r) =>
	r.fulfill({ contentType: "text/html", body: SITES[0].page(SITES[0].word) }),
);

// every request that leaves the extension's own pages, and every request the AI pages make beyond their own host
const outside = [];
ctx.on("request", (req) => {
	const u = req.url(),
		from = req.frame()?.url() ?? "";
	if (
		from.startsWith("chrome-extension://") &&
		!/^(chrome-extension|data|blob):/.test(u)
	)
		outside.push(u);
	if (
		!from.startsWith("chrome-extension://") &&
		!/^(data|blob|chrome-extension):/.test(u) &&
		![...pages.keys(), "chat.openai.com"].includes(new URL(u).host)
	)
		outside.push(`${new URL(from || u).host} -> ${u}`);
});

try {
	let [sw] = ctx.serviceWorkers();
	sw ??= await ctx.waitForEvent("serviceworker");
	const id = new URL(sw.url()).host;
	const V = (hash = "") => `chrome-extension://${id}/vault.html${hash}`;
	await new Promise((r) => setTimeout(r, 1200));
	const pg =
		ctx.pages().find((p) => p.url().startsWith(V())) ?? (await ctx.newPage());
	await pg.goto(V("#welcome"));
	await pg.waitForSelector("h1");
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
									site: c.site,
									title: c.title,
									url: c.url,
									messages: c.messages.map((m) => [m.role, m.text]),
								})),
							);
					};
				}),
		);
	const saveHere = (host) =>
		pg.evaluate(async (h) => {
			const [t] = await chrome.tabs.query({ url: `https://${h}/*` });
			for (let i = 0; i < 40; i++) {
				try {
					return await chrome.tabs.sendMessage(t.id, { type: "save-here" });
				} catch {
					await new Promise((r) => setTimeout(r, 250));
				}
			}
			return null;
		}, host);

	// Claim: "It reads a chat … only after you say yes once"
	const first = await ctx.newPage();
	await first.goto(SITES[0].url);
	await saveHere("chatgpt.com");
	check(
		"Reads nothing before you say yes",
		(await chats()).length === 0,
		"save before consent stored nothing",
	);
	await first.close();
	await pg.getByLabel(/I understand/).check();
	await pg.getByRole("button", { name: "Start my vault" }).click();
	await pg.waitForURL(/#search/);

	// Claim: "Save chats from ChatGPT, Claude, Gemini, DeepSeek, Grok, Perplexity and Copilot" + "in one click" + "doesn't change your chats"
	for (const s of SITES) {
		const host = new URL(s.url).host;
		const tab = await ctx.newPage();
		await tab.goto(s.url);
		const button = await tab
			.waitForSelector("ai-chat-vault-button", {
				state: "attached",
				timeout: 10000,
			})
			.then(
				() => true,
				() => false,
			);
		const before = await tab.evaluate(
			() => document.querySelector("main").innerHTML,
		);
		const t0 = Date.now();
		const r = await saveHere(host);
		const ms = Date.now() - t0;
		const after = await tab.evaluate(
			() => document.querySelector("main").innerHTML,
		);
		const got = (await chats()).find((c) =>
			c.messages.some(([, t]) => t.includes(s.word)),
		);
		const roles = got?.messages.map(([r]) => r).join(",");
		const clean =
			got &&
			!got.messages.some(([, t]) => /You said|Thought for|thinking…/.test(t));
		check(
			`Saves a chat from ${s.id}`,
			!!r?.done && !!got && roles === "user,assistant" && clean && button,
			`${roles ?? "nothing saved"}, ${ms} ms${button ? "" : ", no Save button"}`,
		);
		check(`Leaves the ${s.id} page unchanged`, before === after);
		await tab.close();
	}
	// the older ChatGPT address still works
	{
		const tab = await ctx.newPage();
		await tab.goto("https://chat.openai.com/c/claim-old-1");
		const r = await saveHere("chat.openai.com");
		check("Saves from chat.openai.com too", !!r?.done);
		await tab.close();
	}

	// Claim: "Turn on auto-save for the sites you choose"
	await pg.evaluate(() => chrome.storage.local.set({ autoSave: ["claude"] }));
	{
		const tab = await ctx.newPage();
		await tab.goto("https://claude.ai/chat/claim-auto-1");
		await tab.waitForSelector("ai-chat-vault-button", { state: "attached" });
		await tab.evaluate(() => {
			document
				.querySelector("main")
				.insertAdjacentHTML(
					"beforeend",
					'<div data-testid="user-message">autosavezebra follow-up</div><div data-testid="assistant-message"><div class="font-claude-response"><p>Sure.</p></div></div>',
				);
		});
		await new Promise((r) => setTimeout(r, 7500));
		check(
			"Auto-save saves a site you turned on, a few seconds after the reply",
			(await chats()).some((c) =>
				c.messages.some(([, t]) => t.includes("autosavezebra")),
			),
		);
		await tab.close();
	}

	// Claim: "Will it slow down the AI sites? No." A 600-message chat, read on save.
	{
		const long = Array.from(
			{ length: 300 },
			(_, i) =>
				`<div data-testid="user-message">Long question ${i}</div><div data-testid="assistant-message"><div class="font-claude-response"><p>${"A long answer with words. ".repeat(40)}</p><pre><code class="language-js">console.log(${i})</code></pre></div></div>`,
		).join("");
		await ctx.unroute("https://claude.ai/**");
		await ctx.route("https://claude.ai/**", (r) =>
			r.fulfill({
				contentType: "text/html",
				body: html("Long chat - Claude", long),
			}),
		);
		const tab = await ctx.newPage();
		await tab.goto("https://claude.ai/chat/claim-long-1");
		await tab.waitForSelector("ai-chat-vault-button", { state: "attached" });
		const t0 = Date.now();
		const r = await saveHere("claude.ai");
		const ms = Date.now() - t0;
		const got = (await chats()).find((c) => c.url.includes("claim-long-1"));
		check(
			"Saves a 600-message chat quickly",
			!!r?.done && got?.messages.length === 600 && ms < 3000,
			`${got?.messages.length ?? 0} messages in ${ms} ms`,
		);
		await tab.close();
	}

	// Claim: "Bring your history: import the export files" (ChatGPT format, 5,000 chats) + "find any answer in a second"
	await pg.goto(V("#import"));
	await pg.waitForSelector("#files", { state: "attached" });
	const file = path.join(profile, "conversations.json");
	fs.writeFileSync(file, bigExport());
	const ti = Date.now();
	await pg.setInputFiles("#files", file);
	await pg
		.waitForSelector("text=/Imported 5,?000 chats/", { timeout: 180000 })
		.catch(() => {});
	const importS = ((Date.now() - ti) / 1000).toFixed(1);
	const total = (await chats()).length;
	check(
		"Imports an official ChatGPT export of 5,000 chats",
		total >= BIG,
		`${total} chats in the vault, ${importS} s`,
	);
	await pg.goto(V("#search"));
	await pg.waitForSelector("#q");
	const timeSearch = async (q, want) => {
		// start from an empty results list, so an earlier search's results can't count
		await pg.fill("#q", "");
		await pg
			.waitForFunction(
				() => !document.querySelector(".results .group h3"),
				null,
				{ timeout: 5000 },
			)
			.catch(() => {});
		const t0 = Date.now();
		await pg.fill("#q", q);
		const ok = await pg
			.waitForFunction(
				(w) =>
					[...document.querySelectorAll(".results .group h3")].some(
						(h) => h.textContent === w,
					),
				want,
				{ timeout: 15000 },
			)
			.then(
				() => true,
				() => false,
			);
		return { ok, ms: Date.now() - t0 };
	};
	await timeSearch("warmup", "none"); // first search builds the index
	const s1 = await timeSearch("zanzibarquokka", "Bulk chat 4321");
	check(
		"Finds one answer among 5,000+ chats in under a second",
		s1.ok && s1.ms < 1000,
		`${s1.ms} ms`,
	);
	// Claim: "It forgives small typos" (a word not searched before, one letter missing)
	const s2 = await timeSearch("pomegranatwolf", "Bulk chat 1234");
	check(
		"Forgives a small typo",
		s2.ok,
		`"pomegranatwolf" found "pomegranatewolf" in ${s2.ms} ms`,
	);
	const s3 = await timeSearch("pomegranatewolf", "Bulk chat 1234");
	check(
		"Second search of a big history is also under a second",
		s3.ok && s3.ms < 1000,
		`${s3.ms} ms`,
	);
	// Claim: type "a site or a time, like 'sql from deepseek last month'"
	await pg.fill("#q", "");
	await pg.fill("#q", "sql from deepseek");
	await pg.waitForTimeout(800);
	const titles = await pg.locator(".results .group h3").allTextContents();
	check(
		"Understands a site in the search ('sql from deepseek')",
		titles.length > 0 && titles.every((t) => t.includes("SQL")),
		titles.slice(0, 3).join(" | ") || "no results",
	);

	// Claim: "export a chat as Markdown, JSON or a printable page"
	const gpt = await pg.evaluate(
		() =>
			new Promise((res) => {
				const o = indexedDB.open("chat-vault");
				o.onsuccess = () => {
					const q = o.result.transaction("chats").objectStore("chats").getAll();
					q.onsuccess = () =>
						res(q.result.find((c) => c.site === "deepseek")?.id);
				};
			}),
	);
	await pg.goto(V(`#chat/${encodeURIComponent(gpt)}`));
	await pg.waitForSelector("h1[contenteditable]");
	const [md] = await Promise.all([
		pg.waitForEvent("download"),
		pg.getByRole("button", { name: "Markdown" }).click(),
	]);
	const [js] = await Promise.all([
		pg.waitForEvent("download"),
		pg.getByRole("button", { name: "JSON" }).click(),
	]);
	const mdText = fs.readFileSync(await md.path(), "utf8");
	const jsText = fs.readFileSync(await js.path(), "utf8");
	check(
		"Exports a chat as Markdown with its code",
		mdText.includes("```sql") && mdText.includes("SUM(amount)"),
	);
	check(
		"Exports a chat as JSON",
		(() => {
			try {
				return JSON.parse(jsText).messages?.length === 2;
			} catch {
				return false;
			}
		})(),
	);
	const [pop] = await Promise.all([
		ctx.waitForEvent("page"),
		pg.getByRole("button", { name: "Print or PDF" }).click(),
	]);
	await pop.waitForLoadState();
	check(
		"Opens a printable page",
		(await pop.content()).includes("SUM(amount)"),
	);
	await pop.close();

	// Claim: "Export or delete everything any time in its Settings"
	await pg.goto(V("#settings"));
	await pg.waitForSelector("#main h1");
	const del = pg.getByRole("button", { name: /Delete my whole vault/ });
	check("Settings has 'Delete my whole vault'", (await del.count()) > 0);

	// Claim: "No Kalpa Labs server, no analytics … nothing is sent"
	check(
		"No network requests to anyone during all of the above",
		outside.length === 0,
		outside.slice(0, 3).join(" ") || "0 requests",
	);
} catch (e) {
	check("claims run finished", false, String(e?.message ?? e).slice(0, 200));
} finally {
	fs.writeFileSync(
		path.join(outDir, "claims-report.json"),
		JSON.stringify({ at: new Date().toISOString(), results }, null, 2),
	);
	await ctx.close();
}
console.log(failed ? "CLAIMS: SOME FAILED" : "CLAIMS: ALL PASSED");
process.exit(failed ? 1 : 0);
