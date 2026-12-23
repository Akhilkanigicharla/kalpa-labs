// The test archive for search quality: every chat in the export fixtures (tests/fixtures/exports) plus the six sample
// chats (lib/demo.ts), as the vault stores them.
import { readdirSync, readFileSync } from "node:fs";
import { demoChats } from "../lib/demo";
import { importFile } from "../lib/import-files";
import type { Chat } from "../lib/model";

const NOW = Date.UTC(2026, 11, 23);
export function corpus(): Chat[] {
  const dir = new URL("./fixtures/exports/", import.meta.url);
  const inc = readdirSync(dir).filter((n) => !n.endsWith(".md")).flatMap((n) => importFile(n, new Uint8Array(readFileSync(new URL(n, dir)))).chats);
  const all = [...inc, ...demoChats(NOW)];
  const seen = new Set<string>();
  return all.map((c) => ({ ...c, id: `${c.site}:${c.siteChatId}`, savedAt: NOW, source: "import" as const, folderId: null, tags: [], pinned: false, createdAt: c.createdAt ?? NOW, updatedAt: c.updatedAt ?? NOW }))
    .filter((c) => !seen.has(c.id) && seen.add(c.id));
}
