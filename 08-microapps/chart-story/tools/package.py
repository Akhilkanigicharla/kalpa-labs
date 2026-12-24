"""Zip the skill for upload: chart-story-v<version>.zip with the chart-story/ folder at its root.

Usage: python3 tools/package.py [out_dir]   (default: dist/)
"""
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(HERE, "skill", "chart-story")
SKIP = {"__pycache__", ".DS_Store"}


def version():
    with open(os.path.join(SKILL, "scripts", "chartstory", "__init__.py"), encoding="utf-8") as fh:
        src = fh.read()
    return re.search(r'VERSION = "([^"]+)"', src).group(1)


def build(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"chart-story-v{version()}.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(SKILL):
            dirs[:] = sorted(d for d in dirs if d not in SKIP)
            for f in sorted(files):
                if f in SKIP or f.endswith(".pyc"):
                    continue
                full = os.path.join(root, f)
                # Fixed date and mode: the same files always give the same zip (the order worker re-uploads only on change).
                info = zipfile.ZipInfo(os.path.join("chart-story", os.path.relpath(full, SKILL)), date_time=(1980, 1, 1, 0, 0, 0))
                info.external_attr = 0o644 << 16
                info.compress_type = zipfile.ZIP_DEFLATED
                with open(full, "rb") as fh:
                    z.writestr(info, fh.read())
    return out


if __name__ == "__main__":
    path = build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "dist"))
    print(path, os.path.getsize(path) // 1024, "KB")
