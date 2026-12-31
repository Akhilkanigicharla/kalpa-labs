// The "Backup file" card: download, restore (plain or locked), and v2.8's locked backup file. Moved out of main.ts
// (tidy-code rule: one job per file). A locked file is made and opened in this page with the browser's own WebCrypto
// (lib/vault.ts: AES-GCM-256, PBKDF2-SHA-256 600,000 rounds); the passphrase never leaves this page and is never stored.
import { plural } from "../../lib/session-ui";
import { isLocked, lock, newVault, passphraseIssue, unlock } from "../../lib/vault";

type Send = <T = Record<string, unknown>>(msg: object) => Promise<T & { ok: boolean; error?: string }>;
const $ = <T extends HTMLElement>(id: string) => document.getElementById(id) as T;
const err = (e?: string) => (e || "Something went wrong.").replace(/^Error:\s*/, "");
const n = (x: number) => x.toLocaleString("en-US");

function save(bytes: BlobPart, name: string, type: string) {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([bytes], { type })); a.download = name; a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 10_000);
}
const lockedName = (jsonName: string) => jsonName.replace(/\.json$/, ".tlbe");

export function wireBackupFile(send: Send, refresh: () => Promise<unknown>) {
  $("download").addEventListener("click", async () => {
    const r = await send<{ fileName: string; json: string }>({ type: "export" });
    if (!r.ok) { $("download-msg").textContent = err(r.error); return; }
    save(r.json, r.fileName, "application/json");
    $("download-msg").textContent = `Saved ${r.fileName} to your Downloads folder.`;
    $("backup-age").textContent = "Last backup file: today."; $("backup-age").classList.remove("warn");
  });

  let pending = ""; let lockedBytes: Uint8Array | null = null;
  const preview = async (text: string) => {
    const r = await send<{ sessions: number; tabs: number; groups: number; skipped: number; damaged?: number }>({ type: "preview-backup", text });
    if (!r.ok) { $("restore-preview").textContent = err(r.error); return; }
    $("restore-preview").textContent = `${plural(r.sessions, "session")}, ${plural(r.tabs, "tab")}, ${plural(r.groups, "group")}${r.skipped ? ` (${n(r.skipped)} unsafe or empty links left out)` : ""}. Restoring adds only sessions that are new or changed.`;
    // v2.8: sessions whose seal doesn't match were changed or damaged after they were saved; they are still added as they are now
    if (r.damaged) $("restore-preview").append(" ", Object.assign(document.createElement("span"), { textContent: "Changed after saving:" }), " ", Object.assign(document.createElement("b"), { textContent: plural(r.damaged, "session") }));
    pending = text; $<HTMLButtonElement>("restore-go").hidden = !r.sessions;
  };
  $("restore-file").addEventListener("change", async () => {
    const f = $<HTMLInputElement>("restore-file").files?.[0]; const go = $<HTMLButtonElement>("restore-go");
    pending = ""; lockedBytes = null; go.hidden = true; $("restore-lock").hidden = true;
    if (!f) { $("restore-preview").textContent = ""; return; }
    if (f.size > 50 * 1024 * 1024) { $("restore-preview").textContent = "That file is over 50 MB, too big to be a Tab Lifeboat backup."; return; }
    const bytes = new Uint8Array(await f.arrayBuffer());
    if (isLocked(bytes)) { lockedBytes = bytes; $("restore-preview").textContent = ""; $("restore-lock").hidden = false; $("restore-pass").focus(); return; }
    await preview(new TextDecoder().decode(bytes));
  });
  $("restore-open").addEventListener("click", async () => {
    if (!lockedBytes) return;
    const b = $<HTMLButtonElement>("restore-open"); b.disabled = true; $("restore-preview").textContent = "Opening…";
    try {
      const plain = await unlock(lockedBytes, { passphrase: $<HTMLInputElement>("restore-pass").value });
      $<HTMLInputElement>("restore-pass").value = ""; $("restore-lock").hidden = true;
      await preview(new TextDecoder().decode(plain));
    } catch (e) { $("restore-preview").textContent = err(e instanceof Error ? e.message : ""); }
    finally { b.disabled = false; }
  });
  $("restore-go").addEventListener("click", async () => {
    const r = await send<{ sessions: number }>({ type: "restore-backup", text: pending });
    $("restore-preview").textContent = r.ok ? `Added ${plural(r.sessions, "session")}.` : err(r.error);
    $<HTMLButtonElement>("restore-go").hidden = true; pending = ""; lockedBytes = null; await refresh();
  });

  // v2.8 locked backup file (Pro). Restoring one is free for everyone: nobody is ever locked out of their own tabs.
  $("lf-go").addEventListener("click", async () => {
    const msg = $("lf-msg"); const p1 = $<HTMLInputElement>("lf-pass"), p2 = $<HTMLInputElement>("lf-pass2");
    const st = await send<{ plan: "free" | "pro" }>({ type: "status" });
    if (st.ok && st.plan !== "pro") { msg.textContent = "Locked backup files are part of Pro."; return; }
    const issue = passphraseIssue(p1.value); if (issue) { msg.textContent = issue; p1.focus(); return; }
    if (p1.value !== p2.value) { msg.textContent = "The two passphrases are different. Type them again."; p2.focus(); return; }
    if (!$<HTMLInputElement>("lf-ack").checked) { msg.textContent = "Tick the box once you have written the passphrase down."; return; }
    const b = $<HTMLButtonElement>("lf-go"); b.disabled = true; msg.textContent = "Locking…";
    try {
      const r = await send<{ fileName: string; json: string }>({ type: "export" });
      if (!r.ok) { msg.textContent = err(r.error); return; }
      const bytes = await lock(await newVault(p1.value), new TextEncoder().encode(r.json));
      save(bytes as BlobPart, lockedName(r.fileName), "application/octet-stream");
      p1.value = ""; p2.value = ""; $<HTMLInputElement>("lf-ack").checked = false;
      msg.textContent = `Saved ${lockedName(r.fileName)} to your Downloads folder.`;
    } catch { msg.textContent = "Something went wrong. Nothing was changed. Try again."; }
    finally { b.disabled = false; }
  });
}
