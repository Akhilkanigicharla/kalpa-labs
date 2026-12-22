// Writing inside one folder only. Every target is resolved against the folder's real path; anything that
// would land outside (.., absolute paths, symlinks) is refused, and existing files are never overwritten.
import { realpathSync, lstatSync, existsSync, mkdirSync, writeFileSync, readFileSync, appendFileSync } from "node:fs";
import path from "node:path";

export function resolveRoot(folder) {
  if (typeof folder !== "string" || !path.isAbsolute(folder)) throw new Error("folder must be an absolute path to the project folder.");
  let real;
  try { real = realpathSync(folder); } catch { throw new Error("folder does not exist."); }
  if (!lstatSync(real).isDirectory()) throw new Error("folder is not a directory.");
  if (real === path.parse(real).root) throw new Error("Refusing to write at the filesystem root.");
  return real;
}

export function inside(root, rel) {
  if (typeof rel !== "string" || !rel || path.isAbsolute(rel) || rel.includes("\0")) throw new Error("Bad relative path: " + rel);
  const target = path.resolve(root, rel);
  if (target !== root && !target.startsWith(root + path.sep)) throw new Error("Path leaves the project folder: " + rel);
  // every existing part of the path must be a real directory inside root (no symlink hops)
  let cur = root;
  for (const part of path.relative(root, path.dirname(target)).split(path.sep).filter(Boolean)) {
    cur = path.join(cur, part);
    if (!existsSync(cur)) break;
    const st = lstatSync(cur);
    if (st.isSymbolicLink() || !st.isDirectory()) throw new Error("Path goes through a link or a file: " + path.relative(root, cur));
  }
  if (existsSync(target) && lstatSync(target).isSymbolicLink()) throw new Error("Target is a link: " + rel);
  return target;
}

export function writeNew(root, rel, content) {
  const target = inside(root, rel);
  if (existsSync(target)) return { path: rel, status: "skipped: file exists" };
  mkdirSync(path.dirname(target), { recursive: true });
  // re-check after creating folders, in case something changed underneath
  inside(root, rel);
  writeFileSync(target, content, { flag: "wx" });
  return { path: rel, status: "created" };
}

export function appendLines(root, rel, lines) {
  const target = inside(root, rel);
  const have = existsSync(target) ? readFileSync(target, "utf8") : "";
  const add = lines.filter((l) => !have.split(/\r?\n/).some((h) => h.split("=")[0] === l.split("=")[0]));
  if (!add.length) return { path: rel, status: "unchanged" };
  if (!existsSync(target)) mkdirSync(path.dirname(target), { recursive: true });
  appendFileSync(target, (have && !have.endsWith("\n") ? "\n" : "") + add.join("\n") + "\n");
  return { path: rel, status: have ? "appended" : "created" };
}

/** A unified diff for a new file or an append (preview only). */
export function diffNew(rel, content) {
  const lines = content.replace(/\n$/, "").split("\n");
  return `--- /dev/null\n+++ b/${rel}\n@@ -0,0 +1,${lines.length} @@\n` + lines.map((l) => "+" + l).join("\n") + "\n";
}
export function diffAppend(rel, existing, lines) {
  const n = existing ? existing.replace(/\n$/, "").split("\n").length : 0;
  return `--- ${existing ? "a/" + rel : "/dev/null"}\n+++ b/${rel}\n@@ -${n},0 +${n + 1},${lines.length} @@\n` + lines.map((l) => "+" + l).join("\n") + "\n";
}
