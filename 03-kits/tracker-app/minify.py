#!/usr/bin/env python3
"""A618: shrink a built app's shipped scripts. Store-legal code protection (24 Dec 2026):
Chrome and Firefox both ban hidden/obfuscated code and decoys, so tools like BLA cannot go in an extension; the one code
change both stores allow is minifying, which removes spaces and shortens private names (nothing hidden) and shrinks the
download on cheap phones. The readable source in web/ is never touched; only the built copy under dist/ is minified.

  python3 03-kits/tracker-app/minify.py <dist-dir>

Needs terser (npm i -D terser in this folder, or terser on PATH). With no terser it leaves the scripts as they are and
says so, so a build without it still works.
"""
import pathlib, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent


def terser():
    local = HERE / "node_modules" / ".bin" / ("terser.cmd" if sys.platform == "win32" else "terser")
    return str(local) if local.exists() else shutil.which("terser")


def minify_dir(dist):
    """Minify every .js under dist in place (never .min.js). Returns bytes saved; 0 and a note if terser is missing."""
    t = terser()
    if not t:
        print("minify: terser not installed; scripts left readable (npm i -D terser in 03-kits/tracker-app)", file=sys.stderr)
        return 0
    saved = 0
    for js in sorted(pathlib.Path(dist).rglob("*.js")):
        if js.name.endswith(".min.js"):
            continue
        r = subprocess.run([t, str(js), "-c", "-m"], capture_output=True, text=True)
        if r.returncode or not r.stdout.strip():
            raise SystemExit(f"minify: terser failed on {js}: {r.stderr.strip()[:200]}")
        before = js.stat().st_size
        js.write_text(r.stdout, encoding="utf-8")
        saved += before - js.stat().st_size
    return saved


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: minify.py <dist-dir>", file=sys.stderr)
        return 2
    dist = pathlib.Path(argv[0])
    if not dist.is_dir():
        print(f"minify: not a directory: {dist}", file=sys.stderr)
        return 2
    saved = minify_dir(dist)
    if saved:
        print(f"minify: {saved} bytes smaller across the shipped scripts in {dist}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
