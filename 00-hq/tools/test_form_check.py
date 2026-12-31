#!/usr/bin/env python3
"""Tests for form_check.py: each row catches what it is for, and every real customer form passes.
Run: python3 00-hq/tools/test_form_check.py"""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import form_check as F  # noqa: E402

REG = {"test": "00-hq/tools/test_form_check.py", "reader": "someone"}
TRAP = ('<div class="hp" aria-hidden="true"><label for="leave-empty">Leave this empty</label><input id="leave-empty" name="leave-empty" tabindex="-1" '
        'autocomplete="off" data-1p-ignore data-lpignore="true" data-bwignore data-form-type="other"></div>')
GOOD = ('<form name="x"><label>Email <input type="email" name="email" required></label>' + TRAP +
        '<a href="/privacy">Privacy</a><p role="status"></p><button class="btn" type="submit">Get my free quote</button></form>')
failed = []


def rows(form, **reg):
    return {r for lvl, r, _ in F.check_form(form, {**REG, **reg}) if lvl == "FAIL"}


def check(ok, why):
    if not ok:
        failed.append(why)


check(rows(GOOD) == set(), f"a good form is clean: {F.check_form(GOOD, REG)}")
many = "".join(f'<label>F{i} <input name="f{i}" required></label>' for i in range(6))
check(1 in rows(GOOD.replace(TRAP, many + TRAP)), "seven required fields fail row 1")
check(1 not in rows(GOOD.replace(TRAP, many + TRAP), fields="a parcel needs them"), "a written reason clears row 1")
tel = GOOD.replace(TRAP, '<label>Phone <input type="tel" name="phone" required></label>' + TRAP)
check(2 in rows(tel) and 2 not in rows(tel, phone="we reply on WhatsApp"), "a required phone needs a reason (row 2)")
check(2 not in rows(tel.replace('name="phone" required', 'name="phone"')), "an optional phone is fine")
for name in ("company", "website", "url", "email2", "fax_number"):
    check(5 in rows(GOOD.replace('name="leave-empty"', f'name="{name}"')), f"a trap called {name} fails row 5")
check(5 in rows(GOOD.replace("Leave this empty", "Company")), "a trap labelled Company fails row 5")
check(5 in rows(GOOD.replace(" data-bwignore", "")), "a trap password managers may fill fails row 5")
# the contact form as it stood until 24 Dec 2026
old = GOOD.replace(TRAP, '<p class="hp"><label>Company <input name="company" tabindex="-1" autocomplete="off"></label></p>').replace("Get my free quote", "Send")
check({5, 9} <= rows(old), "the old contact form fails rows 5 and 9")
check(6 in rows(GOOD.replace(TRAP, '<div class="g-recaptcha"></div>')), "a puzzle captcha fails row 6")
check(8 in rows(GOOD.replace('<p role="status"></p>', "")), "no place for an error fails row 8")
check(8 in rows(GOOD.replace("<label>Email <input", "<label>Email</label><input").replace('required></label>', "required>")), "a field with no label fails row 8")
for word in ("Submit", "SEND", "Continue →"):
    check(9 in rows(GOOD.replace("Get my free quote", word)), f"a button that says {word} fails row 9")
check(11 in {r for lvl, r, _ in F.check_form(GOOD, {"test": REG["test"]}) if lvl == "FAIL"}, "no named reader fails row 11")
check(14 in rows(GOOD.replace("Privacy", "x").replace("/privacy", "/x")), "no privacy link fails row 14")
check(15 in rows(GOOD, test="nope/test_missing.py"), "a form with no test fails row 15")

real, n = F.run()
check(n >= 10, f"finds the real customer forms ({n})")
check(not [r for r in real if r[0] == "FAIL"], f"every real form passes: {[r for r in real if r[0] == 'FAIL']}")

for f in failed:
    print("FAIL", f)
print("PASS form_check" if not failed else f"{len(failed)} problem(s)")
sys.exit(1 if failed else 0)
