"""Live camera guide in real Chromium (25 Dec 2026): a fake camera plays a portrait photo, the guide must find the face,
say the right thing, and Take photo must hand the frame to the editor, where the face finder places the box.

Run: pip install playwright==1.56.0 scikit-image numpy && python -m playwright install chromium
     python3 02-jobcard/apps/photo-studio/test/live_guide.py
The test face is scikit-image's "astronaut" (Eileen Collins, NASA photo, public domain), written as a Y4M video here, so no
picture is stored in the repo. WebGL comes from SwiftShader, as on a CI runner without a GPU.
"""
import functools, http.server, os, sys, tempfile, threading
from pathlib import Path
import numpy as np
from skimage import data, transform
from playwright.sync_api import sync_playwright

APP = Path(__file__).resolve().parents[1]
W, H = 720, 960


def y4m(path, rgb, frames=20):
    """Writes a tiny Y4M (YUV 4:2:0) video of one still picture, the format Chrome's fake camera reads."""
    img = (transform.resize(rgb, (H, W), anti_aliasing=True) * 255).astype(np.float32)
    r, g, b = img[..., 0], img[..., 1], img[..., 2]
    y = (0.257 * r + 0.504 * g + 0.098 * b + 16).clip(0, 255).astype(np.uint8)
    u = (-0.148 * r - 0.291 * g + 0.439 * b + 128)[::2, ::2].clip(0, 255).astype(np.uint8)
    v = (0.439 * r - 0.368 * g - 0.071 * b + 128)[::2, ::2].clip(0, 255).astype(np.uint8)
    with open(path, "wb") as f:
        f.write(f"YUV4MPEG2 W{W} H{H} F10:1 Ip A1:1 C420jpeg\n".encode())
        for _ in range(frames):
            f.write(b"FRAME\n"); f.write(y.tobytes()); f.write(u.tobytes()); f.write(v.tobytes())


def run(video, check):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    Quiet.extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, ".mjs": "text/javascript", ".wasm": "application/wasm"}
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=str(APP)))
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    problems = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader",
                                    "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
                                    f"--use-file-for-fake-video-capture={video}"])
        ctx = b.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, permissions=["camera"])
        page = ctx.new_page()
        page.on("pageerror", lambda e: problems.append(f"page error: {e}"))
        page.on("console", lambda m: problems.append(m.text) if m.type == "error" and "Content Security Policy" in m.text else None)
        page.goto(f"http://127.0.0.1:{srv.server_address[1]}/")
        check(page)
        b.close()
    srv.shutdown()
    return problems


def tip_seen(page, words, timeout=30000):
    if os.environ.get("DEBUG_TIP"):
        page.wait_for_timeout(8000); print("tip now:", page.text_content("#liveTip"))
    page.wait_for_function("w => (document.getElementById('liveTip').textContent || '').includes(w)", arg=words, timeout=timeout)


def main():
    face = data.astronaut()                      # 512 x 512, the face near the top middle
    far = np.full((H, W, 3), 255, np.uint8)      # the whole picture in a white portrait frame: the head is too small
    far[200:800, 60:660] = (transform.resize(face, (600, 600)) * 255).astype(np.uint8)
    near = face[0:440, 70:400]                   # head and shoulders filling the frame: close enough
    fails = []
    with tempfile.TemporaryDirectory() as d:
        pf, pn = os.path.join(d, "far.y4m"), os.path.join(d, "near.y4m")
        y4m(pf, far); y4m(pn, near)

        def far_check(page):
            page.tap("#liveOpen")
            tip_seen(page, "Come closer")
            vb = page.get_attribute("#liveOverlay", "viewBox")
            if vb != f"0 0 {W} {H}":
                fails.append(f"oval drawn on {vb}, not on the camera frame {W}x{H}")
            if page.get_attribute("#liveOval", "class") != "live-oval":
                fails.append("oval shows as good while the face is too far")
            page.tap("#liveClose")
            if page.evaluate("() => document.getElementById('live').open"):
                fails.append("Close did not close the guide")
            if page.evaluate("() => !!document.getElementById('liveVideo').srcObject"):
                fails.append("the camera kept running after Close")

        def near_check(page):
            page.tap("#liveOpen")
            tip_seen(page, "Relax your mouth")   # the rule picked first (India passport) wants a neutral face; she smiles
            page.tap("#liveShot")
            page.wait_for_selector("#adjustCard:not([hidden])", timeout=15000)
            if page.evaluate("() => document.getElementById('live').open"):
                fails.append("the guide stayed open after Take photo")
            page.wait_for_function("() => /Face found/.test(document.getElementById('detectMsg').textContent)", timeout=60000)
            dims = page.evaluate("() => [document.getElementById('editor').width, document.getElementById('editor').height]")
            if not dims[0] or not dims[1]:
                fails.append("the editor got no photo")

        fails += run(pf, far_check)
        fails += run(pn, near_check)
    if fails:
        print("LIVE GUIDE FAILED"); [print(" -", f) for f in fails]; sys.exit(1)
    print("LIVE GUIDE PASSED: too-far tip, oval on the camera frame, Close stops the camera, smile tip, Take photo -> editor -> face found")


if __name__ == "__main__":
    main()
