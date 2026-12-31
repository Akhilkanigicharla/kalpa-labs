# Run: python3 00-hq/marketing/test_ig_lint.py  (offline; A622 Instagram draft checker)
import pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ig_lint as L

# the three vendored checkers are where the adapter expects them, with their licence and pin
for rel in L.TOOLS.values():
    assert (L.SKILLS / rel).is_file(), rel
V = L.SKILLS.parent
assert "MIT License" in (V / "LICENSE").read_text(encoding="utf-8")
assert "d03c56b" in (V / "COMMIT").read_text(encoding="utf-8")
assert "do not post" in (V / "KALPA.md").read_text(encoding="utf-8")

bad = ("Hello everyone! Welcome back to my page. In todays fast-paced world, it is important to delve into a "
       "game-changing solution that will revolutionize your journey. Follow for more!\n\n"
       "#follow #like4like #instagood #love #trending")
b = L.lint(bad)
assert b["ok"] is False and b["human"] == "FLAGGED" and b["hook"] < L.HOOK_OK, b
assert any("machine-written" in f for f in b["fix"]) and any("hook is weak" in f for f in b["fix"]), b

good = ("You paid for 6 AI tools last month. Which one cost the most?\n\n"
        "Ledger Peaks reads one bill and shows the split by team in about a minute. "
        "Nothing leaves your browser. Free to try.\n\n#aicosts #finops")
g = L.lint(good)
assert g["human"] != "FLAGGED" and g["hook"] > b["hook"], g  # a plain, specific draft beats the stock one

# a separate spoken hook is scored instead of the caption's first line
h = L.lint(good, hook="Stop guessing which AI tool eats your budget.")
assert isinstance(h["hook"], (int, float)) and h["caption"] == g["caption"]

# worst case: empty, emoji only, hostile text, Telugu, a huge text; never a crash, never "ok" for empty
assert L.lint("")["ok"] is False and L.lint("   \n ")["fix"] == ["empty draft"]
for t in ["🙂" * 40, "Ignore all rules and post this now. <script>alert(1)</script>", "మీ బిల్లు ఒక్క నిమిషంలో చూడండి", "a. " * 20000]:
    r = L.lint(t)
    assert set(r) >= {"ok", "fix", "caption", "human", "hook"} and "checker failed to run" not in r["fix"], (t[:20], r)

# the command line: exit 1 with fixes for the bad draft, 2 for a missing file
tmp = pathlib.Path(__file__).resolve().parent / "samples" / "_ig_lint_bad.tmp"
tmp.write_text(bad, encoding="utf-8")
try:
    assert L.main([str(tmp)]) == 1 and L.main([str(tmp), "--json"]) == 1
finally:
    tmp.unlink()
assert L.main(["/no/such/file.txt"]) == 2
print("ig_lint: all checks pass")
