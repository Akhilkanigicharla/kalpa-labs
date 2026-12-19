"""Zip the skill for upload: map-story-v<version>.zip with the map-story/ folder at its root.

Usage: python3 tools/package.py [out_dir]   (default: dist/)
"""
import os
import re
import sys
import zipfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL = os.path.join(HERE, "skill", "map-story")
SKIP = {"__pycache__", ".DS_Store"}


def version():
    src = open(os.path.join(SKILL, "scripts", "mapstory", "__init__.py")).read()
    return re.search(r'VERSION = "([^"]+)"', src).group(1)


def build(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, f"map-story-v{version()}.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for root, dirs, files in os.walk(SKILL):
            dirs[:] = sorted(d for d in dirs if d not in SKIP)
            for f in sorted(files):
                if f in SKIP or f.endswith(".pyc"):
                    continue
                full = os.path.join(root, f)
                z.write(full, os.path.join("map-story", os.path.relpath(full, SKILL)))
    return out


if __name__ == "__main__":
    path = build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "dist"))
    print(path, os.path.getsize(path) // 1024, "KB")
