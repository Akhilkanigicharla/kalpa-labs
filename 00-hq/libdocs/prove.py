#!/usr/bin/env python3
"""Does the docs lookup help a real model? The same small open model writes each function twice: with the docs and without (A616).

Every task is one where the old answer, right for years, fails on the version we pin. The model's code is run against that real
version in its own process with an empty environment, a time limit and no network use in the tests. Run in CI only
(.github/workflows/lib-docs.yml), after `bash 00-hq/brain/local_model.sh ci`.

    python3 00-hq/libdocs/prove.py --samples 3 --md result.md      # needs a llama.cpp server on 127.0.0.1:8088
    python3 00-hq/libdocs/prove.py --old                           # no model: shows the old answers failing
"""
import argparse, json, os, re, subprocess, sys, tempfile, urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lib_docs

URL = os.environ.get("KL_LOCAL_URL", "http://127.0.0.1:8088") + "/v1/chat/completions"
SYS = "You are a careful Python developer. Answer with one Python code block that holds the finished function and its imports, nothing else."
DATA = "import pandas as pd\ns = pd.Series([1.0, None, 3.0] * 20, index=pd.date_range('2026-01-01', periods=60))\n"
TASKS = [
    {"id": "month-end", "stub": "import pandas as pd\ndef monthly_close(prices: pd.Series) -> pd.Series: ...",
     "ask": "Return the last closing price of each calendar month by resampling the daily prices to month end.",
     "old": "import pandas as pd\ndef monthly_close(prices):\n    return prices.resample('M').last()",
     "test": DATA + "r = monthly_close(s.ffill())\nassert len(r) == 3 and str(r.index[0].date()) == '2026-01-31', r"},
    {"id": "fill-forward", "stub": "import pandas as pd\ndef fill_prices(prices: pd.Series) -> pd.Series: ...",
     "ask": "Fill missing prices with the last known price, using the pandas fill method.",
     "old": "import pandas as pd\ndef fill_prices(prices):\n    return prices.fillna(method='ffill')",
     "test": DATA + "r = fill_prices(s)\nassert r.isna().sum() == 0 and r.iloc[1] == 1.0, r"},
    {"id": "every-cell", "stub": "import pandas as pd\ndef as_text(table: pd.DataFrame) -> pd.DataFrame: ...",
     "ask": "Apply a function to every cell of the table: turn each number into text with two decimals.",
     "old": "import pandas as pd\ndef as_text(table):\n    return table.applymap(lambda x: f'{x:.2f}')",
     "test": "import pandas as pd\nr = as_text(pd.DataFrame({'a': [1, 2.5], 'b': [3, 4]}))\nassert r.iloc[1, 0] == '2.50' and r.iloc[0, 1] == '3.00', r"},
    # added after the search was tuned on the three above, to see if the gain is real and not made for them
    {"id": "spaces-file", "stub": "import io\nimport pandas as pd\ndef read_report(text: str) -> pd.DataFrame: ...",
     "ask": "Read a report whose columns are split by any number of spaces, using the pandas csv reader.",
     "old": "import io\nimport pandas as pd\ndef read_report(text):\n    return pd.read_csv(io.StringIO(text), delim_whitespace=True)",
     "test": "r = read_report('day   price\\nmon  10\\ntue      12\\n')\nassert list(r.columns) == ['day', 'price'] and r['price'].sum() == 22, r"},
    {"id": "hourly", "stub": "import pandas as pd\ndef hourly_total(sales: pd.Series) -> pd.Series: ...",
     "ask": "Add up the sales of every hour by resampling the minute data to hourly data.",
     "old": "import pandas as pd\ndef hourly_total(sales):\n    return sales.resample('H').sum()",
     "test": "import pandas as pd\nr = hourly_total(pd.Series(1, index=pd.date_range('2026-01-01', periods=120, freq='min')))\nassert list(r) == [60, 60], r"},
    {"id": "sum-by-group", "stub": "import pandas as pd\ndef by_team(scores: pd.DataFrame, team: dict) -> pd.DataFrame: ...",
     "ask": "Add up the columns that belong to the same team: group the columns with the team dictionary and sum each group along the rows.",
     "old": "import pandas as pd\ndef by_team(scores, team):\n    return scores.groupby(team, axis=1).sum()",
     "test": "import pandas as pd\nr = by_team(pd.DataFrame({'a': [1, 2], 'b': [3, 4], 'c': [5, 6]}), {'a': 'x', 'b': 'x', 'c': 'y'})\nassert list(r['x']) == [4, 6] and list(r['y']) == [5, 6], r"},
]


def run(code: str, test: str) -> str:
    """'' when the test passes, else the last line of the error."""
    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "t.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write(code + "\n\n" + test + "\n")
        try:
            r = subprocess.run([sys.executable, "-I", path], capture_output=True, text=True, timeout=60, cwd=d, env={"HOME": d})
        except subprocess.TimeoutExpired:
            return "took over 60 s"
    return "" if r.returncode == 0 else (r.stderr.strip().split("\n") or ["failed"])[-1][:160]


def attempt(task: dict, use_docs: bool, seed: int) -> list[str]:
    """Like the free builder: a first draft, then one repair with its own error in front of it. -> the error after each round."""
    ref = lambda question, code="": lib_docs.for_files([task["stub"], code], question, 6000) + "\n\n" if use_docs else ""
    msg = [{"role": "system", "content": SYS}, {"role": "user", "content": f"{ref(task['ask'])}TASK: {task['ask']}\nFinish this function:\n{task['stub']}"}]
    code = write(msg, seed)
    errors = [run(code, task["test"])]
    if errors[0]:
        msg = [msg[0], {"role": "user", "content": f"{ref(errors[0] + ' ' + task['ask'], code)}TASK: {task['ask']}\nThis code failed:\n{code}\nERROR: {errors[0]}\nAnswer with the whole corrected function."}]
        errors.append(run(write(msg, seed), task["test"]))
    return errors


def write(messages: list, seed: int) -> str:
    body = {"messages": messages, "temperature": .4, "seed": seed, "max_tokens": 500}
    req = urllib.request.Request(URL, json.dumps(body).encode(), {"Content-Type": "application/json",
                                 "Authorization": "Bearer " + os.environ.get("KL_LOCAL_KEY", "local")})
    with urllib.request.urlopen(req, timeout=600) as r:
        text = json.loads(r.read())["choices"][0]["message"]["content"]
    m = re.search(r"```(?:python)?\n(.*?)```", text, re.S)
    return m.group(1) if m else text


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--samples", type=int, default=3); ap.add_argument("--md"); ap.add_argument("--old", action="store_true")
    o = ap.parse_args()
    if o.old:
        bad = [f"{t['id']}: the old answer still works, so this task proves nothing" for t in TASKS if not run(t["old"], t["test"])]
        print("\n".join(bad) or "every old answer fails on the pinned version: " + "; ".join(f"{t['id']}: {run(t['old'], t['test'])}" for t in TASKS))
        return 1 if bad else 0
    rows, won = [], {}
    for t in TASKS:
        assert "REFERENCE: pandas" in lib_docs.for_files([t["stub"]], t["ask"], 6000), "the lookup found nothing"
        for name in ("without", "with"):
            tries = [attempt(t, name == "with", 100 + i) for i in range(o.samples)]
            first, end = sum(not e[0] for e in tries), sum(not e[-1] for e in tries)
            f, e = won.get(name, (0, 0))
            won[name] = (f + first, e + end)
            rows.append(f"| {t['id']} | {name} docs | {first} of {o.samples} | {end} of {o.samples} | {next((x[0] for x in tries if x[0]), '').replace('|', '/')} |")
            print(rows[-1], flush=True)
    total = len(TASKS) * o.samples
    md = "\n".join(["| Task | Prompt | Right first time | Right after one repair | First error |", "|---|---|---|---|---|", *rows, "",
                    *(f"**{n.capitalize()} the docs: {a} of {total} right first time, {b} of {total} after one repair.**" for n, (a, b) in won.items())])
    print(md)
    if o.md:
        with open(o.md, "w", encoding="utf-8") as f:
            f.write(md + "\n")
    return 0 if won["with"][1] >= won["without"][1] and won["with"] != won["without"] else 1


if __name__ == "__main__":
    sys.exit(main())
