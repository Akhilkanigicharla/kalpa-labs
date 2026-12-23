// Shared by the end-to-end checks: a real Chrome with the built extension, the vault page, and a one-line-per-check report.
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { chromium } from "playwright";

export const root = path.resolve(import.meta.dirname, "../..");
export const ext = path.join(root, ".output/chrome-mv3");
export const outDir = path.join(root, "design");
export const shots = path.join(outDir, "screens");
fs.mkdirSync(shots, { recursive: true });

/** check(name, ok, detail) prints ✓ or ✗; finish() writes design/<file> and exits 1 if any check failed. */
export function report(file, label) {
	const results = [];
	let failed = false;
	const check = (claim, ok, detail = "") => {
		results.push({ claim, ok, detail });
		console.log(`  ${ok ? "✓" : "✗"} ${claim}${detail ? ` (${detail})` : ""}`);
		if (!ok) failed = true;
	};
	const finish = () => {
		fs.writeFileSync(
			path.join(outDir, file),
			JSON.stringify({ at: new Date().toISOString(), results }, null, 2),
		);
		console.log(failed ? `${label}: SOME FAILED` : `${label}: ALL PASSED`);
		return failed ? 1 : 0;
	};
	return { check, finish };
}

/** A fresh Chrome profile with only this extension loaded. */
export async function launch(prefix, extra = {}) {
	const profile = fs.mkdtempSync(path.join(os.tmpdir(), prefix));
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
		...extra,
	});
	return { profile, ctx };
}

/** The extension's id, a helper for its vault addresses, the vault tab, and what the vault holds. */
export async function openVault(ctx) {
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
									messages: c.messages.map((m) => [m.role, m.text]),
								})),
							);
					};
				}),
		);
	return { id, V, pg, chats };
}

/** Asks the content script on that site's tab to save the chat, as the page's Save button does. */
export const saveIn = (pg, host) =>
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

/** Types a search into the vault (already on #search) and times how long until a chat with this title is listed. */
export async function timeTitle(pg, q, want) {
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
}
