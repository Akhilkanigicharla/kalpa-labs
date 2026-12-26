"""Third reader for the designer tests (24 Dec 2026): OpenCV's two QR readers, the classic one and the ArUco-based one.
Usage: python3 opencv_read.py <expected text> <image>...   Prints one JSON line: [[classic_ok, aruco_ok], ...]."""
import json, sys
import cv2

want, files = sys.argv[1], sys.argv[2:]
classic, aruco = cv2.QRCodeDetector(), cv2.QRCodeDetectorAruco()
out = []
for f in files:
    im = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
    out.append([classic.detectAndDecode(im)[0] == want, aruco.detectAndDecode(im)[0] == want])
print(json.dumps(out))
