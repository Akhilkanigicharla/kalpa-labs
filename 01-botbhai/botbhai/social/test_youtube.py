"""A102 tests: YouTube upload plan (dry run by default), Shorts cut by transcript, Studio retention CSV.
Offline only: the live path runs against a fake HTTP opener. Run: python3 social/test_youtube.py"""
import io
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from social import youtube as yt  # noqa: E402

# --- upload body: private unless told otherwise, limits enforced, made-for-kids always declared ---
b = yt.video_body("3 BHK walkthrough in Kondapur", "Walk through.\n\n00:00 Gate", ["kondapur flats", "3bhk"])
assert b["status"]["privacyStatus"] == "private" and b["status"]["selfDeclaredMadeForKids"] is False
assert b["snippet"]["categoryId"] == "22" and b["snippet"]["tags"] == ["kondapur flats", "3bhk"]
for bad_title in ("", "x" * 101, "Best <price> flat"):
    try:
        yt.video_body(bad_title, "d", [])
        raise AssertionError("bad title accepted: " + bad_title[:20])
    except ValueError:
        pass
try:
    yt.video_body("ok", "d", [], privacy="public")
    raise AssertionError("public accepted without allow_public")
except ValueError:
    pass
assert yt.video_body("ok", "d", [], privacy="unlisted")["status"]["privacyStatus"] == "unlisted"
emoji = yt.video_body("🏠 ఇల్లు " * 10, "x" * 6000, ["t"] * 200)  # Telugu + emoji title kept; long text cut
assert emoji["snippet"]["title"] == ("🏠 ఇల్లు " * 10).strip() and len(emoji["snippet"]["description"]) <= 5000
assert sum(len(t) + 1 for t in emoji["snippet"]["tags"]) <= 501

# --- dry run: no network, plan only ---
tmp = pathlib.Path(tempfile.mkdtemp())
vid = tmp / "tour.mp4"
vid.write_bytes(b"\x00" * 2048)
plan = yt.upload(vid, b)
assert plan["dry_run"] and plan["bytes"] == 2048 and plan["quota"] == "1 call of 100/day (Video Uploads bucket)"
assert plan["body"]["status"]["privacyStatus"] == "private"
try:
    yt.upload(tmp / "missing.mp4", b)
    raise AssertionError("missing file accepted")
except FileNotFoundError:
    pass


# --- live path against a fake opener: token refresh, resumable session, PUT of the bytes ---
class Resp(io.BytesIO):
    def __init__(self, data=b"{}", headers=None):
        super().__init__(data)
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


calls = []


def fake_open(req, timeout=None):
    calls.append((req.get_method(), req.full_url, timeout, dict(req.header_items())))
    if "oauth2" in req.full_url:
        return Resp(json.dumps({"access_token": "AT"}).encode())
    if req.get_method() == "POST":
        return Resp(headers={"Location": "https://upload.example/session1"})
    return Resp(json.dumps({"id": "abc123", "status": {"privacyStatus": "private"}}).encode())


os.environ["YT_OAUTH_JSON"] = json.dumps({"client_id": "c", "client_secret": "s", "refresh_token": "r"})
try:
    yt.upload(vid, b, live=True, opener=fake_open)
    raise AssertionError("live upload ran without KL_YT_GO=go")
except PermissionError:
    pass
os.environ["KL_YT_GO"] = "go"
res = yt.upload(vid, b, live=True, opener=fake_open)
assert res == {"id": "abc123", "privacy": "private", "url": "https://youtu.be/abc123"}
assert [c[0] for c in calls] == ["POST", "POST", "PUT"] and all(c[2] for c in calls)  # every call has a timeout
assert "uploadType=resumable" in calls[1][1] and "part=snippet%2Cstatus" in calls[1][1]
assert calls[1][3].get("Authorization") == "Bearer AT" and calls[2][1] == "https://upload.example/session1"
os.environ["YT_OAUTH_JSON"] = "{not json"
try:
    yt.upload(vid, b, live=True, opener=fake_open)
    raise AssertionError("broken secret accepted")
except ValueError as e:
    assert "YT_OAUTH_JSON" in str(e) and "not json" not in str(e)  # never echo the secret
del os.environ["YT_OAUTH_JSON"], os.environ["KL_YT_GO"]
print("  ✓ youtube upload: private by default, limits, dry run, live only with go, resumable upload via fake opener")

# --- Shorts cut by transcript ---
segs = [{"start": t, "end": t + 5, "text": "we walk along the corridor"} for t in range(0, 300, 5)]
segs[20]["text"] = "the price is 85 lakh with parking"  # 100 s
segs[21]["text"] = "east facing so morning sunlight"
segs[44]["text"] = "the master bedroom has a balcony and parking"  # 220 s
picks = yt.shorts_from(segs, 300, keywords=["price", "parking", "sunlight", "balcony"], n=3)
assert 1 <= len(picks) <= 3
assert all(15 <= p["end"] - p["start"] <= 58 for p in picks)
assert any(p["start"] <= 100 < p["end"] for p in picks) and any(p["start"] <= 220 < p["end"] for p in picks)
spans = sorted((p["start"], p["end"]) for p in picks)
assert all(a[1] <= b_[0] for a, b_ in zip(spans, spans[1:]))  # no overlap
assert yt.shorts_from([], 0) == [] and yt.shorts_from(segs[:2], 10) == []  # too short for any Short
cmd = yt.ffmpeg_cut("in.mp4", 12.5, 40.0, "out.mp4")
assert cmd[:2] == ["ffmpeg", "-y"] and "crop=ih*9/16:ih,scale=1080:1920" in " ".join(cmd) and "27.500" in cmd
if shutil.which("ffmpeg"):
    src, out = tmp / "long.mp4", tmp / "short.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=size=1280x720:rate=10",
                    "-t", "30", "-pix_fmt", "yuv420p", str(src)], check=True, timeout=120)
    subprocess.run(yt.ffmpeg_cut(src, 5, 21, out)[:2] + ["-loglevel", "error"] + yt.ffmpeg_cut(src, 5, 21, out)[2:],
                   check=True, timeout=120)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:format=duration", "-of", "json", str(out)],
                           capture_output=True, text=True, check=True).stdout
    p = json.loads(probe)
    assert (p["streams"][0]["width"], p["streams"][0]["height"]) == (1080, 1920)
    assert 15.5 <= float(p["format"]["duration"]) <= 16.5
print("  ✓ youtube shorts: keyword windows 15-58 s, no overlap, 9:16 ffmpeg cut (real render checked)")

# --- Studio retention CSV ---
csv_text = "Video position (%),Absolute audience retention (%),Relative audience retention\n" + "\n".join(
    f"{i},{100 - i * 0.4 - (25 if i >= 10 else 0):.1f},0.5" for i in range(0, 101))
r = yt.retention(csv_text, duration=120)
assert r["points"] == 101 and r["start"] == 100.0 and 30 <= r["end"] <= 36
assert r["drops"][0]["at_pct"] == 10 and r["drops"][0]["at"] == "00:12" and r["drops"][0]["lost"] >= 25
assert "00:12" in r["advice"]
weird = yt.retention("﻿Video position,Audience retention\n0.0,1.0\n0.5,0.6\n1.0,0.4\n", duration=60)
assert weird["start"] == 100.0 and weird["drops"][0]["at"] == "00:30"  # 0-1 ratios read as percent
for broken in ("", "a,b\nx,y\n", "only one column\n1\n"):
    assert yt.retention(broken)["error"]
print("  ✓ youtube retention: Studio CSV read (percent or ratio, BOM), biggest drops with times, bad files refused")
