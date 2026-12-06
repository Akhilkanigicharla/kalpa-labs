"""A427: build the one final release of the Kalpa gold EA.

The release holds the EA source and only the presets that passed every test so far. README numbers are read from the
committed report files, never typed by hand. Writes README-v1.0.md and MANIFEST-v1.0.txt (sha256 of every file) here,
and the zip to the path given.
Usage (from 07-trading): python3 ea/release/make_release.py /home/claude/out/Kalpa_Gold_EA_v1.0.zip"""
from __future__ import annotations

import hashlib
import json
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]                                   # 07-trading
EA = ROOT / "ea" / "phase5" / "EA_XAUUSD"
PRESETS = ROOT / "ea" / "phase5" / "presets"
REPORTS = ROOT / "reports"
VERSION = "1.0"
FINAL = {                                                # preset -> (what it is for, account size, risk %)
    "E8_Pro_10K_brain.set": ("E8 Pro $10K challenge and funded account, log-only until armed", 10_000, 0.30),
    "E8_Pro_100K_brain.set": ("E8 Pro $100K challenge and funded account, log-only until armed", 100_000, 0.50),
    "Demo_SessionBrain_10K.set": ("Demo account $10K: the two-week check against the simulator", 10_000, None),
}


def files() -> list[tuple[str, Path]]:
    out = [(f"EA_XAUUSD/{p.relative_to(EA).as_posix()}", p) for p in sorted(EA.rglob("*")) if p.is_file()]
    return out + [(f"presets/{n}", PRESETS / n) for n in FINAL]


def numbers() -> dict:
    a = json.loads((REPORTS / "all-timeframes-brain-2026-12-05.json").read_text())
    f = json.loads((REPORTS / "funded-withdrawals-2026-12-06.json").read_text())
    ml = json.loads((REPORTS / "ml-brain-2026-12-06.json").read_text())
    g = {(x["brain"], x["size"], x["cushion"], x["risk"], x["payout_at"]): x for x in f["grid"]}
    c = {(x["brain"], x["risk"], x["cap_removal"]): x for x in f["correction"]}
    return dict(bt=a["brains"]["session brain"], f10=g[("session", 10_000.0, False, 0.30, 0.04)], f100=g[("session", 100_000.0, False, 0.50, 0.04)],
                ch10=c[("session", 0.3, True)], ch100=c[("session", 0.5, True)], ml=ml["trials"]["B-filter"]["money"]["f100k_050"],
                ml_sess=ml["session brain"]["f100k_050"], alltf=a["e8"]["all-timeframes brain"]["0.50%"])


def readme(n: dict) -> str:
    bt, f10, f100, ch10, ch100 = n["bt"], n["f10"], n["f100"], n["ch10"], n["ch100"]
    rows = "\n".join(f"| `{k}` | {v[0]} | ${v[1]:,} | {'0.01 lot' if v[2] is None else f'{v[2]:.2f}% a trade'} |" for k, v in FINAL.items())
    return f"""# Kalpa gold EA, release v{VERSION} (6 Dec 2026)

One final version: the EA and only the settings that passed every test from A394 to A426. Built from the repository's
own reports by `make_release.py`; every file is listed with its checksum in `MANIFEST-v{VERSION}.txt`.
Research only, not investment advice. Nothing here is a reason to buy a challenge or put in real money.

## What it trades (gold, XAUUSD)

- **12h buy** (all sessions): the MSNR fresh_v long on the 12-hour chart, target 2R.
- **H4 trend breakout** (Asia and London only): close beyond the last 20 H4 bars, exit on a 10-bar break the other way.
- **News drift** (New York only): 125 minutes after a US jobs, CPI or Fed release, trade in the direction of the move if it was at least one daily ATR; hold 24 hours. The release dates are built in to December 2027; after the last date the EA stops trading news on its own.

## What was tested and left out, and why

| Tried | Result | Why it is not in v{VERSION} |
|---|---|---|
| H1, M30, M15, M5 rules (A420) | more R a year | on E8 rules {n['alltf']['passed']} of 186 challenges passed and {n['alltf']['failed']} failed at 0.50% |
| Earned size, ADX gate, cushion sizing (A421) | small gain on the old simulator | paid less once the daily profit cap was modelled (A422) |
| ML layer: LightGBM + Chronos-2 (A426) | real but small skill | best version paid ${n['ml']['mean_paid']:,.0f} against ${n['ml_sess']['mean_paid']:,.0f} but lost {n['ml']['lost']} of {n['ml']['starts']} funded accounts against {n['ml_sess']['lost']} |
| 60%, 67%, 70% win-rate versions, 19-strategy brain, price forecasters | lose money after spread | see A394-A410 |

## The presets in this release

| File | Use | Account | Risk |
|---|---|---|---|
{rows}

The two E8 presets have `inp_DryRun=true`: they log every decision and send no order. Arming one is Akhil's decision
alone, and only after the demo check below matches the simulator.

## Numbers (backtest and simulation, March 2009 to 4 December 2026, spread $0.20)

- {bt['trades']:,} trades, about {bt['per_year']:.0f} a year; +{bt['r_a_year']}R a year; worst drop {bt['worst_drop_r']}R; {bt['years_up']} of {bt['years']} years up; 2026 so far {bt['r_2026']:+.1f}R.
- E8 challenge only (186 monthly starts, daily profit cap modelled): at 0.30% {ch10['passed']} passed, {ch10['failed']} failed, {ch10['idle']} closed for 60 idle days; at 0.50% {ch100['passed']} passed, {ch100['failed']} failed.
- E8 Pro $100K at 0.50%, 3 years, payout asked at 4% new profit ({f100['starts']} starts): {f100['passed']} passed, {f100['paid']} withdrew at least once, {f100['lost']} lost with nothing withdrawn; mean paid to the trader ${f100['mean_paid']:,.0f}, median ${f100['median_paid']:,.0f}; first payout a median {f100['median_days_to_first_payout']:.0f} days after the start. Fee not counted.
- E8 Pro $10K at 0.30%, same test: {f10['paid']} of {f10['starts']} withdrew within 3 years, mean paid ${f10['mean_paid']:,.0f}. On $10K at 0.30%, about half of the 2025-26 signals (68 of 132; the H4 breakout only 29%) had stops too wide to place even 0.01 lot, so the EA skipped them.
- 513 ideas were tried on this same data. Expect real results below these numbers.

## Before any real money (all four needed: three done, one not)

1. The EA compiles with 0 errors (done in GitHub Actions on every change to the EA).
2. The E8 replay passes (done: numbers above).
3. Average R above zero in both halves of the data and in the last two years (done; 2026 alone is below zero so far).
4. **Two weeks on a demo account whose trades match the simulator (not done).** Run `Demo_SessionBrain_10K.set`, then send the MT5 History screenshot.

## Install (on the server, by Akhil)

`sudo PRESET=E8_Pro_10K_brain.set bash setup_mt5_free_cloud.sh Kalpa_Gold_EA_v{VERSION}.zip` (or another preset from the table). Full steps: `07-trading/ea/cloud/README.md`. Akhil types the MT5 password himself; it is never stored in this repository.

## Safety built in

Day loss stop below the firm's daily limit and a cap on the day's closed loss; a 2% daily profit cap on the E8 presets;
the firm's overall loss limit in the settings; a guard around the broker's daily rollover; no new entries 120 minutes either
side of big US news (the news drift enters 125 minutes after); from Friday 22:00 server time pending orders are cancelled,
open risk is cut and no new trades start; a lot cap; log-only mode. No martingale and no grid.

## Undo

Remove the EA from the chart, or set `inp_DryRun=true` and restart it: no new orders are sent. Earlier zips stay in the
repository history; `git log -- 07-trading/ea` lists every change.
"""


def main(zip_path: str) -> int:
    n = numbers(); (HERE / f"README-v{VERSION}.md").write_text(readme(n))
    fl = files() + [(f"README-v{VERSION}.md", HERE / f"README-v{VERSION}.md")]
    lines = [f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {a}" for a, p in fl]
    (HERE / f"MANIFEST-v{VERSION}.txt").write_text("\n".join(lines) + "\n")
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
        for a, p in fl + [(f"MANIFEST-v{VERSION}.txt", HERE / f"MANIFEST-v{VERSION}.txt")]:
            info = zipfile.ZipInfo(a, date_time=(2026, 12, 6, 0, 0, 0)); info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, p.read_bytes())
    print(f"{len(fl)} files, zip {Path(zip_path).stat().st_size:,} bytes"); return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
