"""A659: stops KalpaOne at odd moments, loses everything it kept in memory, starts it again, and sets its trades beside a run that was never stopped. Usage: restart_check.py WORK_DIR [HOW_MANY] [SETTING=VALUE ...]. Simulated. Research only."""
import os
import subprocess
import sys
from pathlib import Path

import numpy as np

import one_check as O


def main(work, many="12", *more):
    out = Path(work); b = np.fromfile(out / "m1.bin", "<f8").reshape(-1, 7)[:, 0].astype(np.int64); g = np.random.default_rng(7); at = np.sort(g.choice(b[len(b) // 4:-5000], int(many), replace=False)); arg = ["InpMode=ONE_SWITCHES", "InpHalf=false", "InpSetups=false", *more]
    a, log = O.play("whole", "kalpa_one/KalpaOne.mq5", arg, out, "9777"); exe = [str(out / "whole"), str(out / "m1.bin"), str(out / "gate.csv"), str(out / "cut.csv"), "9777", str(out)]
    for i in range(len(at) + 1):
        e = dict(os.environ, KALPA_STATE=str(out / "state.bin"))
        if i: e["KALPA_RESUME"] = str(at[i - 1])
        if i < len(at): e["KALPA_STOP"] = str(at[i])
        p = subprocess.run(exe, env=e, capture_output=True, text=True); assert p.returncode == 0, (i, p.returncode, p.stdout[-300:], p.stderr[-300:])
    c = O.pd.read_csv(out / "cut.csv", names=list(a.columns)); O.say(f"RESTART | {many} sudden restarts | entries; entries, exits and lots; losers the bot closed itself", [O.same(a, c, ["magic", "t_in", "side", "entry", "stop"]), O.same(a, c, ["magic", "t_in", "t_out", "side", "entry", "stop", "exit", "lot"]), int(((c.usd <= 0) & (c.how != "stop")).sum())])
    m = a.merge(c, on=["magic", "t_in", "side", "entry"], how="outer", suffixes=("", "_cut"), indicator=True); x = m[(m._merge != "both") | (m.t_out != m.t_out_cut) | (m.lot != m.lot_cut)].sort_values("t_in"); O.say("RESTART | first differences", "\n" + x[["magic", "t_in", "t_out", "t_out_cut", "side", "entry", "lot", "lot_cut", "_merge"]].head(12).to_string()); O.say("RESTART | stopped at", [int(z) for z in at])


if __name__ == "__main__":
    main(*sys.argv[1:])
