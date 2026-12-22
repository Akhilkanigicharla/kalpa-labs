"""PDF desk for the marketing team: Stirling PDF (MIT core, open-core) as a free PDF engine.

Akhil, 22 Dec 2026, shared a reel of free GitHub repos ("use this tool our marketing agents and enhance that tool").
Stirling PDF fits the marketing work; the others did not (see README.md). This client talks to a Stirling PDF server
over its REST API with the standard library only, so it runs in GitHub Actions (service container, `pdf-desk.yml`) or
against the Oracle box, with no Claude tokens and no paid plan.

Three jobs:
  carousel  slide images -> one PDF with page numbers, compressed (a LinkedIn document post)
  sample    first N pages of a kit or guide + a "FREE SAMPLE" watermark, compressed (a lead magnet)
  stamp     a buyer line watermarked on every page of a sold PDF (makes sharing traceable)

  STIRLING_URL=http://localhost:8080 python3 00-hq/marketing/pdfdesk/pdfdesk.py sample kit.pdf --pages 3 --out sample.pdf
  python3 00-hq/marketing/pdfdesk/test_pdfdesk.py   # offline tests; live ones run when STIRLING_URL is set

Only the open-source endpoints are used (no Pro/Enterprise features). Stirling 3.6.2 API, checked live 22 Dec 2026.
"""
from __future__ import annotations

import argparse
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request
import uuid

MAX_BYTES = 50 * 1024 * 1024        # refuse inputs above 50 MB (Stirling and the runner both have limits)
MAX_PAGES_SAMPLE = 20
MAX_TEXT = 80                        # watermark text length
TIMEOUT = 120                        # seconds per call
RETRIES = 3                          # on 429/5xx/connection errors, with backoff
IMG_EXT = {".png", ".jpg", ".jpeg", ".webp"}


class DeskError(RuntimeError):
    pass


def base_url() -> str:
    url = os.environ.get("STIRLING_URL", "http://localhost:8080").rstrip("/")
    if not re.fullmatch(r"https?://[A-Za-z0-9.\-]+(:\d{1,5})?", url):
        raise DeskError("STIRLING_URL must be http(s)://host[:port] with no path")
    return url


def clean_text(text: str) -> str:
    """One printable line: no control characters, no newlines, trimmed to MAX_TEXT."""
    t = re.sub(r"[\x00-\x1f\x7f]", " ", str(text or ""))
    t = re.sub(r"\s+", " ", t).strip()
    if not t:
        raise DeskError("watermark text is empty")
    return t[:MAX_TEXT]


def _read(path: pathlib.Path, kinds: set[str]) -> bytes:
    path = pathlib.Path(path)
    if path.suffix.lower() not in kinds:
        raise DeskError(f"{path.name}: expected {', '.join(sorted(kinds))}")
    if not path.is_file():
        raise DeskError(f"{path.name}: not found")
    size = path.stat().st_size
    if size == 0 or size > MAX_BYTES:
        raise DeskError(f"{path.name}: size {size} bytes is outside 1 byte to {MAX_BYTES}")
    data = path.read_bytes()
    if kinds == {".pdf"} and not data.startswith(b"%PDF-"):
        raise DeskError(f"{path.name}: not a PDF")
    return data


def _multipart(fields: dict, files: list[tuple[str, str, bytes, str]]) -> tuple[bytes, str]:
    boundary = "kalpa" + uuid.uuid4().hex
    out = []
    for k, v in fields.items():
        out.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for name, filename, data, ctype in files:
        safe = re.sub(r'[^A-Za-z0-9._-]', "_", filename) or "file"
        out.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"; filename="{safe}"\r\n'
                   f"Content-Type: {ctype}\r\n\r\n".encode() + data + b"\r\n")
    out.append(f"--{boundary}--\r\n".encode())
    return b"".join(out), f"multipart/form-data; boundary={boundary}"


def call(endpoint: str, fields: dict, files: list, sleep=time.sleep) -> bytes:
    """POST to Stirling; retry 429/5xx/network errors with backoff; the answer must be a PDF."""
    body, ctype = _multipart(fields, files)
    url = base_url() + endpoint
    last = ""
    for attempt in range(RETRIES):
        req = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": ctype, "Accept": "application/pdf"})
        try:
            with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
                data = r.read(MAX_BYTES + 1)
            if not data.startswith(b"%PDF-"):
                raise DeskError(f"{endpoint}: answer is not a PDF")
            return data
        except urllib.error.HTTPError as e:
            last = f"HTTP {e.code}"
            if e.code != 429 and e.code < 500:
                raise DeskError(f"{endpoint}: {last}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last = type(e).__name__
        if attempt < RETRIES - 1:
            sleep(2 ** attempt)
    raise DeskError(f"{endpoint}: failed after {RETRIES} tries ({last})")


def _pdf(data: bytes) -> list:
    return [("fileInput", "in.pdf", data, "application/pdf")]


def compress(data: bytes, level: int = 3) -> bytes:
    return call("/api/v1/misc/compress-pdf", {"optimizeLevel": level}, _pdf(data))


def watermark(data: bytes, text: str, size: int = 28, opacity: float = 0.18) -> bytes:
    return call("/api/v1/security/add-watermark", {
        "watermarkType": "text", "watermarkText": clean_text(text), "alphabet": "roman", "fontSize": size,
        "rotation": 45, "opacity": opacity, "customColor": "#555555", "widthSpacer": 120, "heightSpacer": 120,
        "convertPDFToImage": "false"}, _pdf(data))


def carousel(images: list, label: str = "Kalpa Labs") -> bytes:
    if not 1 <= len(images) <= 20:
        raise DeskError("a carousel needs 1 to 20 slide images")
    files = []
    for p in images:
        p = pathlib.Path(p)
        ctype = "image/png" if p.suffix.lower() == ".png" else "image/webp" if p.suffix.lower() == ".webp" else "image/jpeg"
        files.append(("fileInput", p.name, _read(p, IMG_EXT), ctype))
    pdf = call("/api/v1/convert/img/pdf", {"fitOption": "fitDocumentToImage", "colorType": "color", "autoRotate": "false"}, files)
    pdf = call("/api/v1/misc/add-page-numbers", {"customText": clean_text(label) + " {n}/{total}", "position": 8,
                                                 "fontSize": 12, "fontType": "helvetica", "customMargin": "medium",
                                                 "pagesToNumber": "", "startingNumber": 1}, _pdf(pdf))
    return compress(pdf)


def sample(path, pages: int = 3, text: str = "FREE SAMPLE · kalpalabs") -> bytes:
    if not 1 <= int(pages) <= MAX_PAGES_SAMPLE:
        raise DeskError(f"pages must be 1 to {MAX_PAGES_SAMPLE}")
    data = _read(pathlib.Path(path), {".pdf"})
    first = call("/api/v1/general/rearrange-pages", {"customMode": "CUSTOM", "pageNumbers": f"1-{int(pages)}"}, _pdf(data))
    return compress(watermark(first, text))


def stamp(path, buyer: str, order: str) -> bytes:
    """Licensed-to line on every page. The buyer line is personal data: never log it, keep the output private."""
    if not re.fullmatch(r"[A-Za-z0-9_-]{3,40}", order or ""):
        raise DeskError("order id: 3-40 letters, digits, _ or -")
    data = _read(pathlib.Path(path), {".pdf"})
    return watermark(data, f"Licensed to {clean_text(buyer)} · {order}", size=14, opacity=0.12)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="job", required=True)
    c = sub.add_parser("carousel"); c.add_argument("images", nargs="+"); c.add_argument("--label", default="Kalpa Labs")
    s = sub.add_parser("sample"); s.add_argument("pdf"); s.add_argument("--pages", type=int, default=3)
    s.add_argument("--text", default="FREE SAMPLE · kalpalabs")
    t = sub.add_parser("stamp"); t.add_argument("pdf"); t.add_argument("--buyer", required=True); t.add_argument("--order", required=True)
    for p in (c, s, t):
        p.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    try:
        data = (carousel(a.images, a.label) if a.job == "carousel" else
                sample(a.pdf, a.pages, a.text) if a.job == "sample" else stamp(a.pdf, a.buyer, a.order))
    except DeskError as e:
        print(f"pdfdesk: {e}", file=sys.stderr)
        return 2
    out = pathlib.Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print(f"pdfdesk: {a.job} -> {out.name} ({len(data)} bytes)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
