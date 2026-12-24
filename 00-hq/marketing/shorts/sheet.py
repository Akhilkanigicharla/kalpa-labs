"""Contact sheet: frames every N seconds of a video, side by side (for review)."""
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image


def main(video: str, out: str, every: float = 2.0) -> None:
    tmp = Path(tempfile.mkdtemp())
    subprocess.run(["ffmpeg", "-loglevel", "error", "-i", video, "-vf", f"fps=1/{every},scale=270:-2",
                    str(tmp / "f%03d.png")], check=True)
    frames = [Image.open(p) for p in sorted(tmp.glob("f*.png"))]
    w, h = frames[0].size
    cols = min(6, len(frames))
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * (w + 6), rows * (h + 6)), (128, 128, 128))
    for i, f in enumerate(frames):
        sheet.paste(f, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
    sheet.save(out)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 2.0)
