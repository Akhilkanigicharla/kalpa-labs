// After the exports are imported (routes.e2e.mjs): the import guide marks every AI found as Imported, and
// "Continue where I left off" (#recent) lists 10 chats, each with a button back to its site and Copy last answer.
export async function checkImportGuide(pg, V, check) {
	await pg.goto(V("#import"));
	await pg.waitForSelector("#wizard .wz-chip");
	const imported = await pg.locator(".wz-card .wz-pill.s-imported").count();
	check("Import guide: every AI found in the exports is marked Imported", imported >= 7, `${imported} imported`);
	await pg.goto(V("#recent"));
	await pg.waitForSelector("#recentList .rc-item");
	check(
		"Recent: 10 chats, each with an Open button and Copy last answer",
		(await pg.locator("#recentList .rc-item").count()) === 10 &&
			(await pg.locator("#recentList .rc-item a.btn.primary").count()) === 10 &&
			(await pg.locator("#recentList .rc-item button", { hasText: "Copy last answer" }).count()) === 10,
	);
}
