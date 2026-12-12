"""Before/after table from two perf_audit.py reports (markdown to stdout, one ::notice line per page for the run page).

Run:  python3 00-hq/site/tests/perf_compare.py OUT_DIR/before.json OUT_DIR/after.json
"""
import json, sys


def cell(r, *keys):
    for k in keys:
        if not isinstance(r, dict):
            return "-"
        r = r.get(k)
    return "-" if r is None else r


def main(b_path, a_path):
    b, a = json.load(open(b_path)), json.load(open(a_path))
    rows = ["| Page | LH perf | LCP s | TBT ms | CLS | Idle fps | Idle janky % | Scroll fps | Scroll janky % | Long tasks ms (scroll) |",
            "|---|---|---|---|---|---|---|---|---|---|"]
    for name in a:
        x, y = b.get(name, {}), a[name]
        def pair(*k):
            return f"{cell(x, *k)} → {cell(y, *k)}"
        rows.append(f"| {name} | {pair('lighthouse', 'perf')} | {pair('lighthouse', 'lcp_s')} | {pair('lighthouse', 'tbt_ms')} | "
                    f"{pair('lighthouse', 'cls')} | {pair('phone', 'idle', 'fps')} | {pair('phone', 'idle', 'jank_pct')} | "
                    f"{pair('phone', 'scroll', 'fps')} | {pair('phone', 'scroll', 'jank_pct')} | {pair('phone', 'scroll', 'long_ms')} |")
        print(f"::notice title=perf {name}::LH {pair('lighthouse', 'perf')}; LCP {pair('lighthouse', 'lcp_s')}s; "
              f"TBT {pair('lighthouse', 'tbt_ms')}ms; idle fps {pair('phone', 'idle', 'fps')}; idle jank {pair('phone', 'idle', 'jank_pct')}%; "
              f"scroll fps {pair('phone', 'scroll', 'fps')}; scroll jank {pair('phone', 'scroll', 'jank_pct')}%; "
              f"a11y {pair('lighthouse', 'a11y')}; seo {pair('lighthouse', 'seo')}; bp {pair('lighthouse', 'bp')}", file=sys.stderr)
    print("\n".join(rows))


if __name__ == "__main__":
    main(*sys.argv[1:3])
