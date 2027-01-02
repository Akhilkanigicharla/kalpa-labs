"""Pictures as RGB arrays, read and written with OpenCV (already needed here), so no second picture library has to be kept safe."""
import cv2
import numpy as np


def load(path):
    a = cv2.imdecode(np.fromfile(path, np.uint8) if isinstance(path, str) else np.frombuffer(path.read(), np.uint8), cv2.IMREAD_COLOR)
    if a is None:
        raise ValueError(f"not a picture: {path}")
    return a[..., ::-1]


def save(a, path, quality=82):
    if not cv2.imwrite(path, np.ascontiguousarray(a[..., ::-1]), [cv2.IMWRITE_WEBP_QUALITY, quality]):
        raise OSError(f"could not write {path}")


def parent(four, path, quality=82):
    """Four child tiles {(0 or 1, 0 or 1): file} -> the 512 px tile above them."""
    big = np.zeros((1024, 1024, 3), np.uint8)
    for (i, j), p in four.items():
        big[j * 512:j * 512 + 512, i * 512:i * 512 + 512] = load(p)
    save(cv2.resize(big, (512, 512), interpolation=cv2.INTER_AREA), path, quality)
