import json
import os
import sys
import re
from pathlib import Path

def check(folder):
    findings = []
    manifest_path = Path(folder) / "manifest.json"
    if not manifest_path.is_file():
        findings.append(("FAIL", "manifest.json missing"))
        return findings
    if manifest_path.stat().st_size > 5 * 1024 * 1024:
        findings.append(("FAIL", "manifest.json too large"))
        return findings
    try:
        with open(manifest_path, "r", encoding="utf-8") as f:
            manifest = json.load(f)
    except (json.JSONDecodeError, UnicodeDecodeError):
        findings.append(("FAIL", "manifest.json not valid JSON"))
        return findings

    if manifest.get("manifest_version") != 3:
        findings.append(("FAIL", "manifest_version must be 3"))
    if "name" not in manifest:
        findings.append(("FAIL", "name missing"))
    if "version" not in manifest:
        findings.append(("FAIL", "version missing"))
    
    version = manifest.get("version", "")
    if not isinstance(version, str) or not re.fullmatch(r"\d+(\.\d+){0,3}", version):
        findings.append(("FAIL", "version must be 1 to 4 whole numbers separated by dots"))

    perms = manifest.get("permissions", [])
    hosts = manifest.get("host_permissions", [])
    if not isinstance(perms, list): perms = []
    if not isinstance(hosts, list): hosts = []
    all_perms = perms + hosts
    for p in all_perms:
        if p in ("<all_urls>", "http://*/*", "https://*/*"):
            findings.append(("FAIL", f"permission {p} forbidden"))

    csp = manifest.get("content_security_policy", {})
    pages = csp.get("extension_pages", "") if isinstance(csp, dict) else csp
    if isinstance(pages, str):
        if "unsafe-" + "eval" in pages:
            findings.append(("FAIL", "unsafe-eval forbidden in CSP"))
        if re.search(r"script-src\s+[^;]*" + "ht" + "tp", pages):
            findings.append(("FAIL", "http(s) address forbidden in CSP script-src"))

    if "description" not in manifest:
        findings.append(("WARN", "description missing"))
    desc = manifest.get("description", "")
    if isinstance(desc, str) and not desc.startswith("__MSG_") and len(desc) > 132:
        findings.append(("WARN", "description too long"))

    for p in all_perms:
        if p in ("history", "cookies", "webRequest", "debugger"):
            findings.append(("WARN", f"permission {p} requires written reason"))

    if not (Path(folder) / "icon128.png").is_file():
        findings.append(("WARN", "no 128 icon"))

    for root, _, files in os.walk(folder):
        for file in files:
            path = Path(root) / file
            if path.stat().st_size > 5 * 1024 * 1024:
                continue
            if file.endswith(".map"):
                findings.append(("WARN", ".map file present"))
            if file.endswith(".js"):
                try:
                    with open(path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    if "ev" + "al(" in content or "new Func" + "tion(" in content:
                        findings.append(("FAIL", f"unsafe eval in {file}"))
                    if "importScripts('" + "ht" + "tp" in content or "importScripts(\"" + "ht" + "tp" in content:
                        findings.append(("FAIL", f"remote script in {file}"))
                except Exception:
                    pass
            elif file.endswith(".html"):
                try:
                    with open(path, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read()
                    if "<script src=\"" + "ht" + "tp" in content or "<script src='" + "ht" + "tp" in content:
                        findings.append(("FAIL", f"remote script in {file}"))
                except Exception:
                    pass
    return findings

if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(1)
    res = check(sys.argv[1])
    for level, msg in res:
        print(f"{level}: {msg}")
    if any(l == "FAIL" for l, _ in res):
        sys.exit(1)
    print("Store rules: OK")
    sys.exit(0)
