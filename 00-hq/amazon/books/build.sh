#!/bin/sh
# Build every KDP file for one book (23 Dec 2026): manuscript, eBook cover, EPUB, DOCX, 6x9 print PDF, paperback wrap.
# Needs pandoc, weasyprint, Pillow, fonts-inter, fonts-noto. Run: sh 00-hq/amazon/books/build.sh <book folder>
set -eu
B="$1"; H="$(dirname "$0")"
python3 "$H/assemble.py" "$B"
python3 "$H/make_cover.py" "$B"
pandoc "$B/manuscript.md" -o "$B/book.epub" --epub-cover-image="$B/cover.jpg" --toc-depth=1 --split-level=1 -M lang=en
pandoc "$B/manuscript.md" -o "$B/book.docx"
pandoc "$B/manuscript.md" -s --toc --toc-depth=1 -o "$B/interior.html" -c "$(realpath "$H/print.css")"
weasyprint "$B/interior.html" "$B/interior.pdf"
PAGES=$(python3 -c "import sys,re;d=open(sys.argv[1],'rb').read();print(len(re.findall(rb'/Type\s*/Page[^s]',d)))" "$B/interior.pdf")
PAGES=$(( (PAGES + 1) / 2 * 2 ))
python3 "$H/make_cover.py" "$B" --pages "$PAGES"
python3 "$H/kdp_lint.py" "$B" || true
echo "pages: $PAGES"
