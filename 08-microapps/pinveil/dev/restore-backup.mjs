// Restore a PinVeil backup (admin page → "Download backup", format pinveil-backup-1) into the site's Netlify Blobs store.
// For Akhil, on a laptop, only after a data loss and only into the "pinveil-v2" store of the right site:
//   cd 00-hq/site && NETLIFY_SITE_ID=<site id> NETLIFY_API_TOKEN=<token> node ../../08-microapps/pinveil/dev/restore-backup.mjs backup.json [--write]
// Without --write it only counts what it would write. Existing records are never overwritten (onlyIfNew), so running it
// twice, or on a store that still has newer data, can't put old values back over new ones.
import { readFileSync } from "node:fs";

export async function restore(store, backup, { write = false } = {}) {
  if (!backup || backup.format !== "pinveil-backup-1" || typeof backup.items !== "object") throw new Error("Not a PinVeil backup (format pinveil-backup-1).");
  const out = { total: 0, written: 0, kept: 0 };
  for (const [key, value] of Object.entries(backup.items)) {
    if (!/^(owner|proj|key|orig|cred|acct|cfg|bill)\//.test(key) || value === null) continue;
    out.total++;
    if (!write) continue;
    const r = await store.setJSON(key, value, { onlyIfNew: true });
    if (r && r.modified === false) out.kept++; else out.written++;
  }
  return out;
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const file = process.argv[2], write = process.argv.includes("--write");
  if (!file) { console.error("usage: node restore-backup.mjs backup.json [--write]"); process.exit(2); }
  const backup = JSON.parse(readFileSync(file, "utf8"));
  const { getStore } = await import("@netlify/blobs");
  const store = getStore({ name: "pinveil-v2", siteID: process.env.NETLIFY_SITE_ID, token: process.env.NETLIFY_API_TOKEN, consistency: "strong" });
  const r = await restore(store, backup, { write });
  console.log(write ? `restored ${r.written}, kept ${r.kept} existing, of ${r.total}` : `would restore ${r.total} records (dry run; add --write)`);
}
