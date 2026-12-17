#!/usr/bin/env python3
"""Print one icon from lucide-static (ISC licence, see 04-extensions/THIRD-PARTY.md) as a compact inline SVG.
   python3 tools/icon.py life-buoy   -> <svg class="ico" ...>...</svg>"""
import pathlib, re, sys
src = pathlib.Path(__file__).resolve().parent.parent / "node_modules/lucide-static/icons" / f"{sys.argv[1]}.svg"
t = re.sub(r"<!--.*?-->", "", src.read_text(), flags=re.S)
inner = re.search(r"<svg[^>]*>(.*)</svg>", t, re.S).group(1)
inner = re.sub(r"\s+", " ", inner).replace(" />", "/>").replace("> <", "><").strip()
print(f'<svg class="ico" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{inner}</svg>')
