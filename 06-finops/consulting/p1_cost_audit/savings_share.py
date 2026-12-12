"""Savings-share statement: proven AI-bill savings after our fixes, and the fee on them. Offline, no network.

    python3 savings_share.py baseline.csv reporting.csv --go-live 2027-01-01 --client "Acme" \
        [--currency USD --fx 95.5] [--share 0.20 --months 3] [--price-change gpt-4o=0.8@2027-02-10] \
        [--cap 30000] [--out statement.md]

Both CSVs use the audit columns (see audit.py): date, feature, model, input_tokens, output_tokens, cost,
plus optional requests, status and units. `cost` is what the client was billed. `units` is the business
volume both sides agreed on (conversations, user requests): our fixes change the number of API calls, so
calls are a weak yardstick. When every row in both files has units, the statement uses them; otherwise it
falls back to calls and says so. The method (offers/savings-share.md) follows the measurement-and-verification
idea of performance contracts (US DOE FEMP M&V Guidelines 5.0):

  saving = adjusted baseline - actual cost, per feature, per 30-day block after go-live
  adjusted baseline = baseline cost per unit x this block's units          (routine adjustment: volume)
                      x provider list-price change on baseline models       (non-routine adjustment)

Everything is compared at the prices in force in each block: a provider cutting the price of the model the
client already used lowers the baseline, so that cut is never our saving.
Guards: a feature needs MIN_BASELINE_VOLUME units in the baseline; a feature that only appears after go-live is
left out; a block where a feature's failure rate rose by more than QUALITY_SLACK keeps its cost increases but
drops its savings. Savings net across the whole window, so a bad block reduces the fee.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import Row, load  # noqa: E402

BLOCK_DAYS = 30
MIN_BASELINE_DAYS = 28        # distinct days with data
MAX_GAP_DAYS = 7              # baseline may end up to a week before go-live (rollout of the fixes)
MIN_BASELINE_VOLUME = 100
QUALITY_SLACK = Decimal("0.02")    # 2 percentage points more failed calls = quality got worse
DEFAULT_SHARE, DEFAULT_MONTHS = Decimal("0.20"), 3   # approved by Akhil 11 Nov 2026 (ROADMAP A215)
CENT = Decimal("0.01")


def _q(x: Decimal) -> Decimal:
    return x.quantize(CENT, rounding=ROUND_HALF_UP)


@dataclass
class PriceChange:
    model: str
    ratio: Decimal                 # new list price / old list price
    since: date | None = None      # None = whole window


def volume_mode(*row_sets: list[Row]) -> str:
    """'units' when every row carries the agreed business volume, else 'calls'."""
    rows = [r for rs in row_sets for r in rs]
    return "units" if rows and all(r.units > 0 for r in rows) else "calls"


def _vol(r: Row, mode: str) -> int:
    return r.units if mode == "units" else r.requests


@dataclass
class Baseline:
    days: int
    start: date
    end: date
    volume: dict[str, int]                        # feature -> units or calls
    calls: dict[str, int]
    failures: dict[str, int]                      # feature -> failed calls
    cost_by_model: dict[str, dict[str, Decimal]]  # feature -> model -> billed cost

    def cost_per_unit(self, feature: str, ratios: dict[str, Decimal]) -> Decimal:
        models = self.cost_by_model[feature]
        adj = sum((c * ratios.get(m, Decimal(1)) for m, c in models.items()), Decimal(0))
        return adj / self.volume[feature]

    def fail_rate(self, feature: str) -> Decimal:
        return Decimal(self.failures.get(feature, 0)) / (self.calls[feature] or 1)


@dataclass
class Line:
    block: int
    feature: str
    volume: int
    adjusted_baseline: Decimal
    actual: Decimal
    saving: Decimal
    counted: Decimal
    note: str = ""


@dataclass
class Result:
    lines: list[Line] = field(default_factory=list)
    excluded: list[str] = field(default_factory=list)
    blocks_seen: int = 0
    last_day: date | None = None
    net: Decimal = Decimal(0)


def duplicates(rows: list[Row]) -> int:
    keys = Counter((r.day, r.feature, r.model, r.inp, r.out, r.cost, r.requests, r.cached, r.prompt_hash,
                    r.failed, r.units) for r in rows)
    return sum(n - 1 for n in keys.values() if n > 1)


def build_baseline(rows: list[Row], go_live: date, mode: str = "calls") -> tuple[Baseline, list[str]]:
    if not rows:
        raise ValueError("baseline file has no usable rows")
    late = [r for r in rows if r.day >= go_live]
    if late:
        raise ValueError(f"baseline has {len(late)} row(s) on or after go-live {go_live}: "
                         "the baseline must end before the fixes start")
    start, end = min(r.day for r in rows), max(r.day for r in rows)
    vol, calls, fail = defaultdict(int), defaultdict(int), defaultdict(int)
    cbm: dict[str, dict[str, Decimal]] = defaultdict(lambda: defaultdict(Decimal))
    for r in rows:
        vol[r.feature] += _vol(r, mode)
        calls[r.feature] += r.requests
        fail[r.feature] += r.requests if r.failed else 0
        cbm[r.feature][r.model] += r.cost
    distinct = len({r.day for r in rows})
    warnings = []
    if distinct < MIN_BASELINE_DAYS:
        warnings.append(f"baseline has data on only {distinct} days (need {MIN_BASELINE_DAYS}+); "
                        "treat this statement as a draft")
    gap = (go_live - end).days - 1
    if gap > MAX_GAP_DAYS:
        warnings.append(f"baseline ends {gap} days before go-live (allowed {MAX_GAP_DAYS}); "
                        "treat this statement as a draft")
    return (Baseline((end - start).days + 1, start, end, dict(vol), dict(calls), dict(fail),
                     {f: dict(m) for f, m in cbm.items()}), warnings)


def _ratios(changes: list[PriceChange], block_start: date, block_end: date) -> dict[str, Decimal]:
    """Ratios in force for a block. A change dated inside a block applies to the whole block (client-friendly)."""
    out: dict[str, Decimal] = {}
    for c in changes:
        if c.since is None or c.since < block_end:
            out[c.model] = out.get(c.model, Decimal(1)) * c.ratio
    return out


def measure(base: Baseline, rows: list[Row], go_live: date, *, months: int = DEFAULT_MONTHS,
            price_changes: list[PriceChange] | None = None, mode: str = "calls") -> Result:
    pcs = price_changes or []
    res = Result()
    known = {m for ms in base.cost_by_model.values() for m in ms}
    for c in pcs:
        if c.model not in known:
            res.excluded.append(f"price change for '{c.model}' ignored: no baseline row uses that model name")
    thin = sorted(f for f, n in base.volume.items() if n < MIN_BASELINE_VOLUME)
    for f in thin:
        res.excluded.append(f"feature '{f}': only {base.volume[f]} {mode} in the baseline "
                            f"(need {MIN_BASELINE_VOLUME}), too few to measure")
    window_end = go_live + timedelta(days=BLOCK_DAYS * months)
    cost, vol, calls, fail = defaultdict(Decimal), defaultdict(int), defaultdict(int), defaultdict(int)
    new_features, outside = defaultdict(Decimal), 0
    for r in rows:
        if r.day < go_live or r.day >= window_end:
            outside += 1
            continue
        res.last_day = max(res.last_day or r.day, r.day)
        if r.feature not in base.volume:
            new_features[r.feature] += r.cost
            continue
        b = (r.day - go_live).days // BLOCK_DAYS + 1
        cost[(b, r.feature)] += r.cost
        vol[(b, r.feature)] += _vol(r, mode)
        calls[(b, r.feature)] += r.requests
        fail[(b, r.feature)] += r.requests if r.failed else 0
    for f, c in sorted(new_features.items()):
        res.excluded.append(f"feature '{f}': not in the baseline (new after go-live), its cost {_q(c)} "
                            "is left out")
    if outside:
        res.excluded.append(f"{outside} row(s) outside the {months} blocks of {BLOCK_DAYS} days from "
                            f"{go_live} are left out")
    res.blocks_seen = max((b for b, _ in cost), default=0)
    for (b, f) in sorted(cost):
        if f in thin:
            continue
        b_start = go_live + timedelta(days=BLOCK_DAYS * (b - 1))
        n = vol[(b, f)]
        adj = base.cost_per_unit(f, _ratios(pcs, b_start, b_start + timedelta(days=BLOCK_DAYS))) * n
        actual = cost[(b, f)]
        saving = adj - actual
        counted, note = saving, ""
        c = calls[(b, f)]
        if c and Decimal(fail[(b, f)]) / c > base.fail_rate(f) + QUALITY_SLACK and saving > 0:
            counted, note = Decimal(0), "failure rate rose: saving not counted"
        res.lines.append(Line(b, f, n, adj, actual, saving, counted, note))
    res.net = sum((ln.counted for ln in res.lines), Decimal(0))
    return res


def is_final(res: Result, go_live: date, months: int) -> bool:
    """Final only when data reaches the last day of the last block."""
    return res.last_day is not None and res.last_day >= go_live + timedelta(days=BLOCK_DAYS * months - 1)


def fee(net: Decimal, *, share: Decimal = DEFAULT_SHARE, cap: Decimal | None = None) -> Decimal:
    if cap is not None and cap < 0:
        raise ValueError("cap cannot be negative")
    f = max(net, Decimal(0)) * share
    return min(f, cap) if cap is not None else f


def render(base: Baseline, res: Result, *, client: str, currency: str, go_live: date, months: int,
           share: Decimal, cap: Decimal | None, fx: Decimal | None, price_changes: list[PriceChange],
           warnings: list[str], synthetic: bool, mode: str) -> str:
    the_fee = fee(res.net, share=share, cap=cap)
    final = is_final(res, go_live, months) and not warnings
    unit = "unit of agreed volume" if mode == "units" else "API call"
    L = [f"# Savings-share statement: {client}", ""]
    if synthetic:
        L += ["> **SYNTHETIC DATA**: made-up numbers for testing. Not a real client.", ""]
    L += [f"**{'Final' if final else 'Interim'} statement.** Fixes went live on {go_live}. "
          f"Window: {months} blocks of {BLOCK_DAYS} days, to {go_live + timedelta(days=BLOCK_DAYS * months - 1)}; "
          f"data seen to {res.last_day or 'none'}.", "",
          "## 1. Result", "",
          f"- Proven net saving: **{_q(res.net)} {currency}**",
          f"- Our share: {share * 100:.0f}%" + (f", capped at {_q(cap)} {currency}" if cap is not None else ""),
          f"- Fee {'due' if final else 'so far (not invoiced until the window ends with no open warnings)'}: "
          f"**{_q(the_fee)} {currency}**"]
    if fx is not None and currency.upper() != "INR":
        L += [f"- In rupees at the agreed rate {fx}: **₹{_q(the_fee * fx):,}** (plus GST if registered)"]
    if res.net <= 0:
        L += ["- No net saving was proven, so no fee is due."]
    L += ["", "## 2. How it was measured", "",
          f"- Baseline: {base.start} to {base.end}, billed cost per {unit} for each feature.",
          f"- Each block: baseline cost per {unit} x this block's volume = what the bill would have been without "
          "the fixes. Saving = that minus the billed cost.",
          "- More or less volume does not change the saving, because it is per unit."]
    if mode == "calls":
        L += ["- **Volume is API calls**, because the files have no agreed `units` column. Fixes that remove calls "
              "(retries, caching) show up smaller than they are, and added calls can look like savings. Agree a "
              "business volume and add `units` before invoicing."]
    L += ["- Savings net across the window: a block or feature that cost more reduces the fee.",
          "- Dates are the dates written in the usage exports. The go-live date is read in the same time zone."]
    if price_changes:
        L += ["- Provider list-price changes not caused by us (baseline re-priced from the block they fall in): " +
              ", ".join(f"{c.model} x{c.ratio}" + (f" from {c.since}" if c.since else "") for c in price_changes)]
    else:
        L += ["- Provider list-price changes: none entered. If a provider changed the price of a model in the "
              "baseline, enter it before invoicing."]
    L += [f"- Quality guard: if a feature's failed-call rate rose by more than {QUALITY_SLACK * 100:.0f} "
          "points in a block, its saving in that block is not counted.", "",
          "## 3. Feature by block", "",
          f"| Block | Feature | Volume ({mode}) | Without fixes ({currency}) | Billed ({currency}) | Saving | Counted | Note |",
          "|---:|---|---:|---:|---:|---:|---:|---|"]
    L += [f"| {ln.block} | {ln.feature} | {ln.volume:,} | {_q(ln.adjusted_baseline)} | {_q(ln.actual)} | "
          f"{_q(ln.saving)} | {_q(ln.counted)} | {ln.note} |" for ln in res.lines]
    if not res.lines:
        L += ["| - | - | - | - | - | - | - | no measurable rows |"]
    if res.excluded or warnings:
        L += ["", "## 4. Left out, warnings", ""] + [f"- {x}" for x in warnings + res.excluded]
    L += ["", "## 5. Check it yourself", "",
          "Every number above comes from the two usage files and the settings printed here. "
          "Run the same command on the same files and you get the same statement.", "",
          "---", "A measured saving on past bills, not a promise about future bills."]
    return "\n".join(L) + "\n"


def parse_price_change(item: str) -> PriceChange:
    model, _, rest = item.partition("=")
    ratio, _, since = rest.partition("@")
    try:
        r = Decimal(ratio)
        d = date.fromisoformat(since) if since else None
    except (ArithmeticError, ValueError):
        r, d = Decimal(-1), None
    if not model.strip() or not Decimal(0) < r <= Decimal(10):
        raise ValueError(f"bad --price-change {item!r}: use model=ratio[@YYYY-MM-DD], ratio = new/old price, "
                         "0 < ratio <= 10")
    return PriceChange(model.strip(), r, d)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("baseline")
    ap.add_argument("reporting")
    ap.add_argument("--go-live", required=True, type=date.fromisoformat)
    ap.add_argument("--client", default="Client")
    ap.add_argument("--currency", default="USD")
    ap.add_argument("--fx", type=Decimal, help="agreed rupees per 1 unit of --currency, for the invoice")
    ap.add_argument("--share", type=Decimal, default=DEFAULT_SHARE)
    ap.add_argument("--months", type=int, default=DEFAULT_MONTHS)
    ap.add_argument("--cap", type=Decimal)
    ap.add_argument("--price-change", action="append", default=[], metavar="MODEL=RATIO[@DATE]")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if not Decimal(0) < a.share < Decimal(1) or not 1 <= a.months <= 24:
        ap.error("--share must be between 0 and 1, --months between 1 and 24")
    if (a.cap is not None and a.cap < 0) or (a.fx is not None and a.fx <= 0):
        ap.error("--cap cannot be negative and --fx must be above 0")
    try:
        pcs = [parse_price_change(x) for x in a.price_change]
        b_rows, b_prob, b_syn = load(a.baseline)
        r_rows, r_prob, r_syn = load(a.reporting)
        mode = volume_mode(b_rows, r_rows)
        base, warnings = build_baseline(b_rows, a.go_live, mode)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 1
    warnings += [f"baseline {p}" for p in b_prob] + [f"reporting {p}" for p in r_prob]
    for name, rows in (("baseline", b_rows), ("reporting", r_rows)):
        if (d := duplicates(rows)):
            warnings.append(f"{name} file has {d} exact duplicate row(s): check the export before invoicing")
    res = measure(base, r_rows, a.go_live, months=a.months, price_changes=pcs, mode=mode)
    md = render(base, res, client=a.client, currency=a.currency, go_live=a.go_live, months=a.months,
                share=a.share, cap=a.cap, fx=a.fx, price_changes=pcs, warnings=warnings,
                synthetic=b_syn or r_syn, mode=mode)
    if a.out:
        Path(a.out).write_text(md, encoding="utf-8")
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
