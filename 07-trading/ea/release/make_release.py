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
VERSION = "1.0.1"
FINAL = {                                                # preset -> (what it is for, account size, risk %, sends orders)
    "E8_Pro_10K_brain.set": ("E8 Pro $10K challenge and funded account", 10_000, 0.30, False),
    "E8_Pro_100K_brain.set": ("E8 Pro $100K challenge and funded account", 100_000, 0.50, False),
    "Demo_E8_10K_check.set": ("Demo account opened with $10,000: the E8 $10K preset, sending orders", 10_000, 0.30, True),
    "Demo_E8_100K_check.set": ("Demo account opened with $100,000: the E8 $100K preset, sending orders", 100_000, 0.50, True),
}


def files() -> list[tuple[str, Path]]:
    out = [(f"EA_XAUUSD/{p.relative_to(EA).as_posix()}", p) for p in sorted(EA.rglob("*")) if p.is_file()]
    return out + [(f"presets/{n}", PRESETS / n) for n in FINAL]


def alltf_e8() -> dict:
    """A440: the all-timeframes brain on E8 rules at 0.50%, rebuilt from its committed trade list (the A420 report json lives
    in the git-ignored reports/ folder, so a fresh clone and CI never had it). Same function and trades as all_tf_brain.py."""
    sys.path.insert(0, str(ROOT / "research"))
    import all_tf_brain as A  # noqa: E402
    import brain_v7 as B7  # noqa: E402
    return B7.e8w(A._read(A.CSV), 0.50)


def numbers() -> dict:
    """The one set of numbers (A431): written by final_numbers.py from the replayed trades and the final simulator."""
    n = json.loads((REPORTS / f"release-v{VERSION}-numbers.json").read_text())
    ml = json.loads((REPORTS / "ml-brain-v2-2026-12-06.json").read_text()); ex = json.loads((REPORTS / "exits-2026-12-06.json").read_text())
    return dict(n, alltf=alltf_e8(), ml=ml["trials"]["T3 + regime model"]["money"]["f100k_050"], ml_sess=ml["session brain"]["f100k_050"],
                run=ex["rows"]["let the 12h buy run"])


def readme(n: dict) -> str:
    bt, c3, c5, f10, f100 = n["backtest"], n["challenge_10k_030"], n["challenge_10k_050"], n["funded_10k_030"], n["funded_100k_050"]
    rows = "\n".join(f"| `{k}` | {v[0]} | ${v[1]:,} | {v[2]:.2f}% a trade | {'yes (demo only)' if v[3] else 'no, log-only until armed'} |" for k, v in FINAL.items())
    hist = "\n".join(f"| {h['where']} | {h['shown']} | {h['why']} |" for h in n["history"])
    return f"""# Kalpa gold EA, release v{VERSION} (6 Dec 2026)

The final version: the EA and only the settings that passed every test from A394 to A430. The EA code is the same as v1.0;
v{VERSION} fixes the numbers (one engine for all of them) and adds two demo-check presets. Every file is listed with its
checksum in `MANIFEST-v{VERSION}.txt`. Research only, not investment advice. Nothing here is a reason to buy a challenge.

## What it trades (gold, XAUUSD)

- **12h buy** (all sessions): the MSNR fresh_v long on the 12-hour chart, target 2R.
- **H4 trend breakout** (Asia and London only): close beyond the last 20 H4 bars, exit on a 10-bar break the other way.
- **News drift** (New York only): 125 minutes after a US jobs, CPI or Fed release, trade in the direction of the move if it was at least one hourly ATR(14); hold 24 hours. Release dates are built in to December 2027; after the last date the EA stops trading news on its own.

## The presets

| File | Use | Account | Risk | Sends orders |
|---|---|---|---|---|
{rows}

The two demo-check presets are the E8 presets line for line except `inp_DryRun=false`. Run them on demo accounts opened
with exactly that balance, so the demo shows the same sizes, skips and guard rails the E8 account will.

## The numbers (one engine: trades replayed minute by minute, E8 daily profit cap, 2% open-risk cap, payouts)

- Backtest {n['first_trade'][:10]} to {n['last_trade'][:10]}, spread $0.20: {bt['trades']:,} trades, about {bt['per_year']:.0f} a year; +{bt['r_a_year']}R a year (+{bt['r_year_first_half']}R before 2018, +{bt['r_year_second_half']}R after); worst drop {bt['worst_drop_r']}R; {bt['years_up']} of {bt['years']} years up; 2026 so far {bt['r_2026']:+.1f}R.
- E8 $10K challenge ({c3['starts']} monthly starts, no time limit): at 0.30% {c3['passed']} passed, {c3['failed']} failed, {c3['idle']} closed for 60 idle days, median {c3['median_days']:.0f} days to pass; at 0.50% {c5['passed']} passed, {c5['failed']} failed, median {c5['median_days']:.0f} days.
- E8 Pro $100K at 0.50%, 3 years, payout asked at 4% new profit ({f100['starts']} starts): {f100['passed']} passed, {f100['paid']} withdrew at least once, {f100['lost']} lost with nothing withdrawn, {f100['waiting']} still waiting; mean paid to the trader ${f100['mean_paid']:,.0f}, median ${f100['median_paid']:,.0f}; first payout a median {f100['median_days_to_first_payout']:.0f} days after the start. Fee not counted.
- E8 Pro $10K at 0.30%, same test: {f10['passed']} passed, {f10['paid']} withdrew, {f10['lost']} lost; mean paid ${f10['mean_paid']:,.0f}. On $10K about half of the recent signals are too wide to place even 0.01 lot at 0.30%.
- 522 ideas were tried on this same data. Expect real results below these numbers.

## Why earlier reports showed other numbers for the same bot

| Where | Shown | Why it differs |
|---|---|---|
{hist}

## What was tested and left out

| Tried | Why it is not in v{VERSION} |
|---|---|
| H1, M30, M15, M5 rules (A420) | on E8 rules {n['alltf']['passed']} of 186 challenges passed and {n['alltf']['failed']} failed at 0.50% |
| ML layer v1 and v2: LightGBM, XGBoost, ExtraTrees, Chronos-2 (A426, A429) | real but small skill; the best paid ${n['ml']['mean_paid']:,.0f} against ${n['ml_sess']['mean_paid']:,.0f} but lost {n['ml']['lost']} of {n['ml']['starts']} funded accounts against {n['ml_sess']['lost']} |
| Trailing stops, breakeven, half off (A430) | none paid more; letting the 12h buy trail made +{n['run']['r_a_year']}R a year but lost {n['run']['f100k_050']['lost']} funded accounts under the daily profit cap |
| Earned size, ADX gate, cushion sizing (A421); 60-70% win-rate versions; price forecasters | paid less or lost money after spread |

## Code checked against the simulator (A431)

News timing (pre close 5 minutes before, post close 120 minutes after, entry at +125), the ATR used for the news move and
stop, the 24-hour hold (wall clock, so a Friday trade closes at Monday's first price), lot sizing with the 0.01-lot rule
(skip if 0.01 lot risks more than 1.5 x the budget), the 2% open-risk cap: the EA source matches the simulator. The Donchian
and trend rules have line-for-line tests (`tests/test_ea_donchian.py`, `tests/test_all_tf_brain.py`).

## Road to an E8 account

1. Compile 0 errors: done in GitHub Actions on every EA change.
2. E8 replay with no failed challenge: done (above).
3. Average R above zero before and after 2018 and in the last two years: done; 2026 alone is below zero so far.
4. **Two weeks of `Demo_E8_10K_check.set` (or the $100K one) on a demo opened with that balance, every trade matching the simulator: not done.** Send the MT5 History.
5. Only then: the matching E8 preset with `inp_DryRun` changed by Akhil. Buying a challenge and arming are his decisions.

## Install (on the server, by Akhil)

`sudo PRESET=Demo_E8_10K_check.set bash setup_mt5_free_cloud.sh Kalpa_Gold_EA_v{VERSION}.zip`. Full steps: `07-trading/ea/cloud/README.md`. Akhil types the MT5 password himself; it is never stored in this repository.

## Safety built in

Day loss stop below the firm's daily limit and a cap on the day's closed loss; a 2% daily profit cap; the firm's overall
loss limit in the settings; a guard around the broker's daily rollover; no new entries 120 minutes either side of big US
news (the news drift enters 125 minutes after); from Friday 22:00 server time pending orders are cancelled, open risk is cut
and no new trades start; at most 2% of equity at risk in open trades; a lot cap; log-only mode. No martingale and no grid.

## Undo

Remove the EA from the chart, or set `inp_DryRun=true` and restart it: no new orders are sent. Earlier versions stay in the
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
