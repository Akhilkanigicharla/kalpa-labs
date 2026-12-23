// Checks what SearchMyAIChats promises on its product page and in its store text, one claim at a time, in a real Chrome
// with the built extension loaded. Akhil asked on 23 Dec 2026: "are you really able to do what you are claiming".
// Each AI site is a stand-in page shaped like that site's current markup (the selectors in lib/sites.ts, as other
// maintained exporters read them in Dec 2026). A real signed-in page can still differ: that check is by hand (HANDOVER.md).
// Prints one line per claim and writes design/claims-report.json. Run after `npm run build`: node tests/e2e/claims.e2e.mjs
import fs from "node:fs";
import path from "node:path";
import { BIG, bigExport, html, SITES } from "./claims-pages.mjs";
import { launch, openVault, report, saveIn, timeTitle } from "./harness.mjs";

const { check, finish } = report("claims-report.json", "CLAIMS");
const { profile, ctx } = await launch("smac-claims-", {
	acceptDownloads: true,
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
	const { V, pg, chats } = await openVault(ctx);
	await pg.goto(V("#welcome"));
	await pg.waitForSelector("h1");
	const saveHere = (host) => saveIn(pg, host);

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
	await pg.getByLabel(/Save the chats I choose/).check();
	await pg.getByRole("button", { name: "Start my vault" }).click();
	await pg.waitForURL(/#import/);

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
	const timeSearch = (q, want) => timeTitle(pg, q, want);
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
		pg
			.getByRole("button", { name: "More", exact: true })
			.click()
			.then(() => pg.getByRole("menuitem", { name: "Download as Markdown" }).click()),
	]);
	const [js] = await Promise.all([
		pg.waitForEvent("download"),
		pg
			.getByRole("button", { name: "More", exact: true })
			.click()
			.then(() => pg.getByRole("menuitem", { name: "Download as JSON" }).click()),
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
		pg
			.getByRole("button", { name: "More", exact: true })
			.click()
			.then(() => pg.getByRole("menuitem", { name: "Print or save as PDF" }).click()),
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
	await ctx.close();
}
process.exit(finish());
