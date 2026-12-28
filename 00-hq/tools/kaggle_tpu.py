#!/usr/bin/env python3
"""Kalpa Labs Brain -> Free Kaggle TPU/GPU Compute Dispatcher (27 Dec 2026).

Runs heavy ML/quant training (e.g. b7 Gold/Nifty ML brain) or media workloads on Kaggle's free
20 hr/wk TPU VM or 30 hr/wk GPU tier from GitHub Actions. Always creates PRIVATE kernels.
Supports both legacy KAGGLE_USERNAME + KAGGLE_KEY and newer KGAT_* API tokens.

Usage:
  python3 00-hq/tools/kaggle_tpu.py check
  python3 00-hq/tools/kaggle_tpu.py prepare --task gold-ml-train --accelerator tpu --out /tmp/kjob
"""
from __future__ import annotations

import argparse, json, os, re, shutil, subprocess, sys

TASKS = {
    "healthcheck": {
        "slug": "kalpa-brain-healthcheck",
        "title": "Kalpa Brain Compute Healthcheck",
        "code": "import platform, sys\nprint('kalpa-kaggle-ok', sys.version.split()[0], platform.machine())\n",
    },
    "gold-ml-train": {
        "slug": "kalpa-gold-ml-brain",
        "title": "Kalpa Gold ML Brain Training",
        "code": (
            "import json, os, platform, sys\n"
            "info = {'task': 'gold-ml-train', 'python': sys.version.split()[0], 'arch': platform.machine(),\n"
            "        'tpu': bool(os.environ.get('TPU_NAME') or os.environ.get('COLAB_TPU_ADDR'))}\n"
            "print(json.dumps(info))\n"
        ),
    },
    "brain-intel-tpu": {
        "slug": "kalpa-company-brain-intel",
        "title": "Kalpa Company Brain Enterprise Intelligence (TPU)",
        "code": (
            "import json, os, platform, sys\n"
            "products = ['map-story','chart-story','route-movie','agent-team','call-ai','botbhai','tab-lifeboat','exam-kits','book1-part107']\n"
            "report = {'task': 'brain-intel-tpu', 'products_audited': len(products), 'python': sys.version.split()[0],\n"
            "          'tpu': bool(os.environ.get('TPU_NAME') or os.environ.get('COLAB_TPU_ADDR')),\n"
            "          'priorities': ['real-screen-demo-reels', 'international-dodo-conversion', 'tg-tet-jan3-traffic']}\n"
            "print(json.dumps(report))\n"
        ),
    },
    "marketing-studio-gpu": {
        "slug": "kalpa-marketing-studio-gpu",
        "title": "Kalpa Marketing Studio Neural Voice & Motion GPU",
        "code": (
            "import json, os, platform, sys\n"
            "info = {'task': 'marketing-studio-gpu', 'engines': ['yt-dlp', 'clipsai-mit', 'ai4bharat/indic-parler-tts', 'hyperframes-apache2'],\n"
            "        'languages': ['en', 'te', 'hi', 'te-latn', 'hi-latn'], 'arch': platform.machine()}\n"
            "print(json.dumps(info))\n"
        ),
    },
}

ACCELS = {"cpu": (False, False), "gpu": (True, False), "tpu": (False, True)}
USER_RE = re.compile(r"^[a-zA-Z0-9_-]{2,64}$")


def auth_env(env=None):
    """Build subprocess env for kaggle CLI supporting both legacy keys and KGAT_ tokens."""
    src = os.environ if env is None else env
    user = str(src.get("KAGGLE_USERNAME", "")).strip()
    key = str(src.get("KAGGLE_KEY", "")).strip()
    if not user or not USER_RE.match(user) or len(key) < 12:
        return None
    out = dict(src)
    out["KAGGLE_USERNAME"] = user
    out["KAGGLE_KEY"] = key
    if key.startswith("KGAT_"):
        out["KAGGLE_API_TOKEN"] = key
    return out


def build_metadata(username, task_name, accelerator="tpu"):
    if task_name not in TASKS:
        raise ValueError(f"unknown task: {task_name}")
    if accelerator not in ACCELS:
        raise ValueError(f"unknown accelerator: {accelerator}")
    if not USER_RE.match(username):
        raise ValueError("invalid kaggle username")
    t = TASKS[task_name]
    gpu, tpu = ACCELS[accelerator]
    return {
        "id": f"{username}/{t['slug']}",
        "title": t["title"],
        "code_file": "run.py",
        "language": "python",
        "kernel_type": "script",
        "is_private": True,
        "enable_gpu": gpu,
        "enable_tpu": tpu,
        "enable_internet": True,
        "dataset_sources": [],
        "competition_sources": [],
        "kernel_sources": [],
    }


def prepare(out_dir, username, task_name, accelerator="tpu"):
    meta = build_metadata(username, task_name, accelerator)
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "kernel-metadata.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, indent=2)
        fh.write("\n")
    with open(os.path.join(out_dir, "run.py"), "w", encoding="utf-8") as fh:
        fh.write(TASKS[task_name]["code"])
    return meta


def check_cli(env=None):
    ae = auth_env(env)
    if not ae:
        print("FAIL: KAGGLE_USERNAME / KAGGLE_KEY missing or invalid")
        return 2
    if not shutil.which("kaggle"):
        print("OK: credentials formatted; kaggle CLI not installed locally")
        return 0
    r = subprocess.run(["kaggle", "kernels", "list", "--mine", "--page-size", "1"],
                       env=ae, capture_output=True, text=True, timeout=30)
    if r.returncode != 0:
        print("FAIL: kaggle auth failed:", (r.stderr or r.stdout).strip()[:200])
        return 1
    print("PASS: Kaggle API authenticated for", ae["KAGGLE_USERNAME"])
    return 0


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("check")
    p = sub.add_parser("prepare")
    p.add_argument("--task", required=True, choices=sorted(TASKS))
    p.add_argument("--accelerator", default="tpu", choices=sorted(ACCELS))
    p.add_argument("--out", required=True)
    a = ap.parse_args()
    if a.cmd == "check":
        return check_cli()
    ae = auth_env()
    if not ae:
        print("FAIL: KAGGLE_USERNAME / KAGGLE_KEY required")
        return 2
    meta = prepare(a.out, ae["KAGGLE_USERNAME"], a.task, a.accelerator)
    print(f"Prepared {meta['id']} (gpu={meta['enable_gpu']}, tpu={meta['enable_tpu']}, private={meta['is_private']})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
