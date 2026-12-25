"""Every local module the brain imports is copied to the server twice: by brain.yml's scp list and by install.sh's
install line. On 25 Dec 2026 install.sh missed company.py, agent_cards.py and money_note.py, and the install stopped
at the config check with "No module named 'agent_cards'". This fails the test step before that can happen again."""
import os, re, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))


def local_imports():
    seen, todo = set(), ["brain"]
    while todo:
        m = todo.pop()
        if m in seen or not os.path.exists(os.path.join(HERE, m + ".py")):
            continue
        seen.add(m)
        src = open(os.path.join(HERE, m + ".py"), encoding="utf-8").read()
        todo += re.findall(r"^\s*(?:from|import) (\w+)", src, re.M) + re.findall(r";\s*from (\w+) import", src)
    return seen


class InstallLists(unittest.TestCase):
    def test_every_module_is_copied_and_installed(self):
        inst = open(os.path.join(HERE, "install.sh"), encoding="utf-8").read()
        yml = open(os.path.join(ROOT, ".github/workflows/brain.yml"), encoding="utf-8").read()
        mods = local_imports()
        self.assertIn("agent_cards", mods)
        for m in sorted(mods):
            self.assertRegex(inst, rf"install -m 644 [^\n]*\b{m}\.py\b", f"{m}.py is not in install.sh's install line")
            self.assertIn(f"{m}.py", yml, f"{m}.py is not in brain.yml's scp list")


if __name__ == "__main__":
    unittest.main()
