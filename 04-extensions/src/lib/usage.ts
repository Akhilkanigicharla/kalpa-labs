// Moved out of entrypoints/background.ts (v2.8, tidy-code rule: one job per file). Pure: no browser calls.
import type { Msg } from "./messages";

/** v0.5: what each handled message means as a usage event (only names and buckets, see lib/telemetry.ts). */
export function usageOf(msg: Msg, r: Record<string, unknown>): [string, Record<string, unknown>] | null {
  if (r.ok !== true) return null;
  const c = (r.counts ?? {}) as Record<string, unknown>;
  switch (msg.type) {
    case "save": return ["saved", { scope: msg.scope ?? "all", ...c }];
    case "save-close": return ["saved_closed", { scope: msg.scope ?? "all", tabs: c.tabs, closed: r.closed }];
    case "restore": return ["restored", { scope: msg.scope === "here" ? "here" : "new", tabs: r.tabs, ok: true }];
    case "star": return ["starred", { ok: r.starred }];
    case "rename": return ["renamed", {}];
    case "delete": return ["deleted", {}];
    case "undelete": return ["undo", {}];
    case "import": { const f = String(r.format ?? "").toLowerCase().replace(/[^a-z]/g, "");
      return ["imported", { format: ["onetab", "sessionbuddy", "toby", "pocket", "edge", "bookmarks", "tablifeboat", "csv", "markdown", "url"].find((k) => f.includes(k))?.replace(/^url$/, "urls") ?? "unknown", tabs: r.tabs, sessions: r.sessions }]; }
    case "export": return ["exported", { kind: "json" }];
    case "export-text": return ["exported", { kind: msg.name === "csv" ? "csv" : msg.name === "md" ? "md" : msg.name === "html" ? "html" : "txt" }];
    case "restore-backup": return ["backup_restored", { sessions: r.sessions }];
    case "edit-remove-tab": case "edit-move-tab": case "edit-merge": return ["edited", {}];
    case "cleanup": return ["pro_feature", { feature: "cleanup" }];
    case "timeline": return ["pro_feature", { feature: "timeline" }];
    case "daily-backup": return msg.name === "on" ? ["pro_feature", { feature: "daily_file" }] : null;
    case "drive-now": case "drive-connect": return ["pro_feature", { feature: "drive" }];
    case "drive-lock": return r.ok ? ["pro_feature", { feature: "lock" }] : null;   // never the passphrase: only that the lock went on
    case "drive-verify": return ["pro_feature", { feature: "verify" }];
    default: return null;
  }
}
