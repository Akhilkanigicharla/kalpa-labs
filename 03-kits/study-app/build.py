#!/usr/bin/env python3
"""Kalpa study app (b3): one offline PWA for every exam -> dist/.

Reuses the tracker app's data pipeline unchanged (03-kits/tracker-app/build.py: exams() + kit_json()), so the study app
shows the same official syllabus, the same topic ids (a tracker backup imports) and the same official dates. Adds:
  exams/index.json        the exam list for the picker (kits on sale first)
  exams/<id>.json         one slim exam file: subjects + marks, topics, official exam dates, checked practice papers
  sw.js                   offline cache with a content-hash version
Fonts: self-hosted Noto Sans + Noto Sans Telugu (OFL) from the tracker; tokens.css and tap.* from 00-hq/design.
No network, nothing guessed.   python3 03-kits/study-app/build.py [--out DIR] [--only ID ...]
"""
import argparse, hashlib, importlib.util, json, pathlib, shutil, sys

HERE = pathlib.Path(__file__).resolve().parent
KITS = HERE.parent
ROOT = KITS.parent
WEB = HERE / "web"
DIST = HERE / "dist"
DESIGN = ROOT / "00-hq" / "design"
TRACKER = KITS / "tracker-app"
MOCKS = KITS / "exam-kits" / "mocks"
SHOP = KITS / "shop" / "shop.json"
FONTS = ["noto-sans-latin-400-normal.woff2", "noto-sans-latin-600-normal.woff2",
         "noto-sans-telugu-telugu-400-normal.woff2", "noto-sans-telugu-telugu-600-normal.woff2", "OFL-noto.txt"]
TOPIC_KEYS = ("id", "n", "sub", "en", "te", "part", "head", "head_te", "mem")

_spec = importlib.util.spec_from_file_location("tracker_build", TRACKER / "build.py")
tb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(tb)


def on_sale():
    """Kit ids on sale (shop.json official_checked), in the tracker's id style (tgpsc-group2 -> tgpsc-group-2)."""
    ids = json.loads(SHOP.read_text(encoding="utf-8")).get("official_checked", [])
    return {i.replace("group2", "group-2").replace("group3", "group-3").replace("upsc-cse-2027", "upsc-cse") for i in ids}


def practice_papers(kid, topics):
    """Checked practice papers for this exam whose sections are topic lines word for word (others are left out)."""
    lines = {t["en"] for t in topics} | {t["head"] for t in topics if t.get("head")}
    out = []
    for f in sorted(MOCKS.glob(f"{kid}-*.json")):
        pp = json.loads(f.read_text(encoding="utf-8"))
        if pp.get("exam") != kid or not pp.get("checked") or not any(s.get("en") in lines for s in pp.get("sections", [])):
            continue
        keep = ("id", "title", "checked", "note", "sections", "passages", "questions")
        out.append({k: pp[k] for k in keep if k in pp})
    return out


def exam_file(k):
    kit = tb.kit_json(k)
    topics = [{a: t[a] for a in TOPIC_KEYS if a in t} for t in kit["topics"]]
    dates = [{a: d[a] for a in ("date", "end", "event", "event_te", "source", "exam", "paper") if a in d} for d in kit["dates"] if d.get("exam")]
    out = {"id": kit["id"], "short": kit["short"], "name": kit["name"], "name_te": kit["name_te"], "body": kit["body"],
           "official": kit["official"], "checked": kit["checked"], "lang": kit["lang"], "subjects": kit["subjects"],
           "topics": topics, "dates": dates, "papers": kit["papers"], "pick": kit["pick"], "qpapers": practice_papers(kit["id"], topics)}
    out["rev"] = hashlib.sha1(json.dumps(out, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:10]
    return out


def write_json(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(DIST))
    ap.add_argument("--only", action="append", help="exam id; repeat for more (default: every exam)")
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out)
    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(WEB, out)
    (out / "fonts").mkdir()
    for f in FONTS:
        shutil.copy2(TRACKER / "web" / "fonts" / f, out / "fonts" / f)
    for f in ("tokens.css", "tap.css", "tap.js"):
        shutil.copy2(DESIGN / f, out / f)
    shutil.copy2(TRACKER / "web" / "icon.svg", out / "icon.svg")
    (out / "exams").mkdir()
    sale = on_sale()
    ks = [k for k in tb.exams() if not a.only or k["id"] in a.only]
    if a.only and len(ks) != len(set(a.only)):
        print("unknown exam id in --only", file=sys.stderr)
        return 2
    index = []
    for k in ks:
        e = exam_file(k)
        write_json(out / "exams" / f"{e['id']}.json", e)
        index.append({"id": e["id"], "short": e["short"], "name_te": e["name_te"], "body": e["body"], "topics": len(e["topics"]),
                      "sale": e["id"] in sale, "qs": sum(len(p["questions"]) for p in e["qpapers"])})
        print(f"OK {e['id']}: {len(e['topics'])} topics, {len(e['subjects'])} subjects, {len(e['dates'])} exam dates, "
              f"{index[-1]['qs']} checked questions")
    index.sort(key=lambda x: (not x["sale"], x["short"].lower()))
    write_json(out / "exams" / "index.json", {"v": 1, "exams": index})
    # Offline shell: every file except the exam files (those are cached when first opened, and kept in IndexedDB).
    shell = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file()
                   and not p.relative_to(out).as_posix().startswith("exams/") and p.name not in ("sw.js", "_headers", "OFL-noto.txt", "LICENSE-ts-fsrs.txt"))
    version = hashlib.sha1(b"".join((out / s).read_bytes() for s in shell)).hexdigest()[:12]
    sw = out / "sw.js"
    sw.write_text(sw.read_text(encoding="utf-8").replace("__VERSION__", version)
                  .replace("/*SHELL*/", ", ".join(f"'{s}'" for s in shell + ["exams/index.json"])), encoding="utf-8")
    print(f"OK study app: {len(index)} exams, {len(shell)} shell files, version {version} -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
