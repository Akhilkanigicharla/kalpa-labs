import { expect } from "vitest";
import type { DriveDeps, DriveFile } from "../lib/drive";

// ---- an in-memory Google Drive app folder, speaking just enough of the real REST shapes
export function fakeDrive(opts: { pageSize?: number } = {}) {
  const files: (DriveFile & { bytes: Uint8Array })[] = [];
  const calls: { method: string; url: string; auth: string }[] = [];
  const failures: (number | "network" | { status: number; reason: string; retryAfter?: string })[] = [];   // consumed one per request
  let validToken = "t1"; let n = 0;
  const f = async (url: string | URL | Request, init: RequestInit = {}) => {
    const u = new URL(String(url)); const method = init.method ?? "GET";
    const auth = String((init.headers as Record<string, string>)?.Authorization ?? "");
    calls.push({ method, url: u.toString(), auth });
    const fail = failures.shift();
    if (fail === "network") throw new TypeError("Failed to fetch");
    if (typeof fail === "number") return new Response("{}", { status: fail });
    if (fail) return new Response(JSON.stringify({ error: { errors: [{ reason: fail.reason }] } }), { status: fail.status, headers: fail.retryAfter ? { "retry-after": fail.retryAfter } : {} });
    if (auth !== `Bearer ${validToken}`) return new Response("{}", { status: 401 });
    if (method === "POST" && u.pathname === "/upload/drive/v3/files") {
      const raw = new Uint8Array(await new Response(init.body as Blob).arrayBuffer());
      const text = new TextDecoder("latin1").decode(raw);
      const boundary = /boundary=(\S+)/.exec(String((init.headers as Record<string, string>)["Content-Type"]))![1]!;
      const parts = text.split(`--${boundary}`);
      const meta = JSON.parse(new TextDecoder().decode(raw.slice(text.indexOf("{"), text.indexOf("}\r\n--") + 1)));
      const start = text.indexOf("\r\n\r\n", text.indexOf("Content-Type: application/gzip")) + 4;
      const end = text.lastIndexOf(`\r\n--${boundary}--`);
      expect(parts.length).toBe(4); expect(meta.parents).toEqual(["appDataFolder"]);
      const file = { id: `f${++n}`, name: meta.name, size: end - start, createdTime: new Date(Date.UTC(2026, 10, 12, 0, n)).toISOString(), appProperties: meta.appProperties, bytes: raw.slice(start, end) };
      files.push(file); const { bytes: _b, ...pub } = file; return Response.json(pub);
    }
    if (method === "GET" && u.pathname === "/drive/v3/files") {
      expect(u.searchParams.get("spaces")).toBe("appDataFolder");
      const size = opts.pageSize ?? 100; const from = Number(u.searchParams.get("pageToken") || 0);
      const sorted = [...files].sort((a, b) => b.createdTime.localeCompare(a.createdTime)).map(({ bytes: _b, ...pub }) => pub);
      return Response.json({ files: sorted.slice(from, from + size), ...(from + size < sorted.length ? { nextPageToken: String(from + size) } : {}) });
    }
    const id = u.pathname.split("/").pop()!; const i = files.findIndex((x) => x.id === id);
    if (i < 0) return new Response("{}", { status: 404 });
    if (method === "DELETE") { files.splice(i, 1); return new Response(null, { status: 204 }); }
    return new Response(files[i]!.bytes as BlobPart);
  };
  const slept: number[] = []; const dropped: string[] = []; let tokenNow = "t1"; let signedIn = true;
  const deps: DriveDeps = {
    fetch: f as typeof fetch,
    token: async () => { if (!signedIn) throw new Error("not signed in"); return tokenNow; },
    dropToken: async (t) => { dropped.push(t); tokenNow = "t2"; },
    sleep: async (ms) => { slept.push(ms); },
  };
  return { deps, files, calls, failures, slept, dropped, rotate: () => { validToken = "t2"; }, signOut: () => { signedIn = false; } };
}
