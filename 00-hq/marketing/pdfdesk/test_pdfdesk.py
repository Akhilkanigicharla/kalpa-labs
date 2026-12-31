# Run: python3 00-hq/marketing/pdfdesk/test_pdfdesk.py
# Offline tests use a fake Stirling server on localhost. Live tests also run when STIRLING_URL is set
# (pdf-desk.yml starts Stirling PDF 3.6.2 as a service container).
import http.server, os, pathlib, struct, sys, tempfile, threading, zlib

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import pdfdesk as D


def make_pdf(pages: int) -> bytes:
    """A small valid PDF with one line of text per page, built by hand (no dependency)."""
    objs = ["<< /Type /Catalog /Pages 2 0 R >>", None, "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>"]
    kids = []
    for i in range(pages):
        text = f"BT /F1 24 Tf 72 720 Td (Kalpa test page {i + 1}) Tj ET".encode()
        objs.append(f"<< /Length {len(text)} >>\nstream\n{text.decode()}\nendstream")
        objs.append(f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 3 0 R >> >> /Contents {len(objs)} 0 R >>")
        kids.append(f"{len(objs)} 0 R")
    objs[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {pages} >>"
    out, offs = b"%PDF-1.4\n", []
    for n, o in enumerate(objs, 1):
        offs.append(len(out))
        out += f"{n} 0 obj\n{o}\nendobj\n".encode()
    xref = len(out)
    out += f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode() + b"".join(f"{o:010d} 00000 n \n".encode() for o in offs)
    return out + f"trailer\n<< /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode()


def make_png(w=40, h=60, rgb=(240, 120, 40)) -> bytes:
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


tmp = pathlib.Path(tempfile.mkdtemp())
kit = tmp / "kit.pdf"; kit.write_bytes(make_pdf(6))
slides = []
for i in range(3):
    p = tmp / f"slide-{i}.png"; p.write_bytes(make_png(rgb=(40 * i, 120, 200))); slides.append(p)

# --- input checks (no server needed) ---
def raises(fn, *a, **k):
    try:
        fn(*a, **k)
    except D.DeskError:
        return True
    return False

assert D.clean_text("  FREE\nSAMPLE\t\x00 ") == "FREE SAMPLE"
assert len(D.clean_text("x" * 500)) == D.MAX_TEXT
assert raises(D.clean_text, "\n\t ")
assert raises(D.sample, kit, pages=0) and raises(D.sample, kit, pages=D.MAX_PAGES_SAMPLE + 1)
fake = tmp / "fake.pdf"; fake.write_bytes(b"<html>not a pdf</html>")
assert raises(D.sample, fake)                                # wrong content
assert raises(D.sample, tmp / "missing.pdf")                 # missing file
assert raises(D.sample, slides[0])                           # wrong kind
empty = tmp / "empty.pdf"; empty.write_bytes(b"")
assert raises(D.sample, empty)
assert raises(D.carousel, []) and raises(D.carousel, slides * 7)
assert raises(D.stamp, kit, "a@b.c", "bad order!") and raises(D.stamp, kit, "a@b.c", "")
os.environ["STIRLING_URL"], keep = "http://x/evil?q=1", os.environ.get("STIRLING_URL")
assert raises(D.base_url)
body, ctype = D._multipart({"a": 1}, [("fileInput", '../"evil.pdf', b"%PDF-1", "application/pdf")])
assert b'filename="..__evil.pdf"' in body and ctype.startswith("multipart/form-data; boundary=kalpa")

# --- fake Stirling: records calls, answers with a PDF, fails on demand ---
seen, plan = [], []
class Fake(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        body = self.rfile.read(int(self.headers["Content-Length"]))
        seen.append((self.path, body))
        code = plan.pop(0) if plan else 200
        self.send_response(code); self.end_headers()
        if code == 200:
            self.wfile.write(make_pdf(1) if not body.count(b"NOTPDF") else b"oops")

srv = http.server.HTTPServer(("127.0.0.1", 0), Fake)
threading.Thread(target=srv.serve_forever, daemon=True).start()
os.environ["STIRLING_URL"] = f"http://127.0.0.1:{srv.server_port}"
nosleep = lambda s: None

out = D.sample(kit, pages=3)
assert out.startswith(b"%PDF-")
assert [p for p, _ in seen] == ["/api/v1/general/rearrange-pages", "/api/v1/security/add-watermark", "/api/v1/misc/compress-pdf"]
assert b"1-3" in seen[0][1] and b"FREE SAMPLE" in seen[1][1]
seen.clear()
D.stamp(kit, "Ravi\nKumar <ravi@example.com>", "ORD_123")
assert b"Licensed to Ravi Kumar <ravi@example.com> \xc2\xb7 ORD_123" in seen[0][1]
seen.clear()
D.carousel(slides, "Kalpa Labs")
assert [p for p, _ in seen] == ["/api/v1/convert/img/pdf", "/api/v1/misc/add-page-numbers", "/api/v1/misc/compress-pdf"]
assert seen[0][1].count(b'name="fileInput"') == 3 and b"{n}/{total}" in seen[1][1]

# retries: two 503s then success; a 400 fails at once; three 500s give up
seen.clear(); plan[:] = [503, 429]
assert D.call("/api/v1/misc/compress-pdf", {}, D._pdf(make_pdf(1)), sleep=nosleep).startswith(b"%PDF-") and len(seen) == 3
seen.clear(); plan[:] = [400]
assert raises(D.call, "/x", {}, [], sleep=nosleep) and len(seen) == 1
seen.clear(); plan[:] = [500, 500, 500]
assert raises(D.call, "/x", {}, [], sleep=nosleep) and len(seen) == 3
plan.clear()
assert raises(D.call, "/x", {"k": "NOTPDF"}, [], sleep=nosleep)   # answer must be a PDF

# CLI writes the file and returns 2 on bad input
assert D.main(["sample", str(kit), "--pages", "2", "--out", str(tmp / "o" / "s.pdf")]) == 0 and (tmp / "o" / "s.pdf").stat().st_size > 0
assert D.main(["sample", str(fake), "--out", str(tmp / "x.pdf")]) == 2
srv.shutdown()

# --- live: a real Stirling PDF server ---
if keep:
    os.environ["STIRLING_URL"] = keep
    s = D.sample(kit, pages=2)
    c = D.carousel(slides, "Kalpa Labs")
    t = D.stamp(kit, "test buyer", "ORD-1")
    try:
        from pypdf import PdfReader
        import io
        assert len(PdfReader(io.BytesIO(s)).pages) == 2, "sample keeps only the first pages"
        assert len(PdfReader(io.BytesIO(c)).pages) == 3, "one page per slide"
        assert len(PdfReader(io.BytesIO(t)).pages) == 6, "stamp keeps every page"
        print("live checks with page counts passed")
    except ImportError:
        print("live checks passed (pypdf not installed: page counts skipped)")
    for name, data in (("sample", s), ("carousel", c), ("stamp", t)):
        (tmp / f"live-{name}.pdf").write_bytes(data)
    print("live outputs:", tmp)
print("pdfdesk tests passed")
