#!/usr/bin/env python3
"""Form check: the machine-checkable rows of 00-hq/design/FORM-CHECKS.md (Akhil's reel "15 reasons your form is losing
leads", 24 Dec 2026), on every form a customer sends to us.

Usage:  python3 00-hq/tools/form_check.py          # table, exit 1 on any FAIL
        python3 00-hq/tools/form_check.py --md     # same, as a Markdown table

FAIL = fix before launch. WARN = a person looks. A new <form> on a customer page fails until it is put on the register below.
Font size, tap height and contrast (row 7) are measured in a browser by test_tap_sweep.py and ui_audit.py, not here.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

R = Path(__file__).resolve().parents[2]

# Forms that send something to Kalpa. key = (file, form id or name). test = what fills it in like a customer (row 15);
# reader = where the entry lands and who reads it (row 11); phone = why a number is needed (row 2); fields = why more than MAX_FIELDS.
FORMS = {
    ("00-hq/site/index.html", "contact"): {"test": "00-hq/site/tests/test_form_ux.py", "reader": "Netlify Forms + Telegram line (submission-created.mjs)", "phone": "the reply is a WhatsApp message"},
    ("00-hq/site/botbhai/index.html", "contact"): {"test": "00-hq/site/tests/test_form_ux.py", "reader": "Netlify Forms + Telegram line (submission-created.mjs)", "phone": "the reply is a WhatsApp message"},
    ("00-hq/site/map-story/order/index.html", "bf"): {"test": "00-hq/site/tests/mapstory.test.mjs", "reader": "Map Story order queue"},
    ("00-hq/site/map-story/order/index.html", "cf"): {"test": "00-hq/site/tests/mapstory.test.mjs", "reader": "Map Story order queue"},
    ("00-hq/site/call/index.html", "leadForm"): {"test": "00-hq/site/tests/test_voice_call.mjs", "reader": "company brain inbox + Telegram line (voice-call.mjs)", "phone": "the visitor asks for a callback"},
    ("00-hq/site/review/index.html", "form"): {"test": "00-hq/site/tests/reviews.test.mjs", "reader": "review store, shown after the buyer's tick"},
    ("00-hq/site/tab-lifeboat/uninstall.html", "bye"): {"test": "04-extensions/src/tests/e2e/bye.e2e.mjs", "reader": "PostHog feedback inbox",
        "button": "a goodbye survey, not a request: they get nothing back unless they leave an email, so Send is the honest word"},
    ("04-extensions/site/uninstall.html", "bye"): {"test": "04-extensions/src/tests/e2e/bye.e2e.mjs", "reader": "PostHog feedback inbox", "button": "same page as above"},
    ("04-extensions/src/entrypoints/feedback/index.html", "form"): {"test": "04-extensions/src/tests/feedback.test.ts", "reader": "PostHog feedback inbox"},
    ("00-hq/site/netlify/functions/_apps/stand.mjs", "f"): {"test": "00-hq/site/tests/app-stand.test.mjs", "reader": "Razorpay order + Telegram line", "phone": "the courier needs it", "fields": "a parcel needs a name, address, PIN code, number and email"},
    ("01-botbhai/botbhai/web/onboard.html", "form"): {"test": "01-botbhai/botbhai/tools/test_onboard_ui.py", "reader": "BotBhai onboarding queue", "phone": "owner alerts go to it", "fields": "3 steps after the owner has said yes: the bot is built from these answers"},
}
# 06-finops/design/landing.html had the X-ray upload form (xray-form); the Ledger Peaks rebuild (23 Dec 2026) runs the X-ray in
# the buyer's own browser at /ledger-peaks/ and uploads nothing, so the form and its intake API are gone. The page is still scanned.
# Forms where nothing is sent to Kalpa: sign-in boxes, chat boxes, calculators, tools that run in the browser.
NOT_LEADS = {"ask", "compose", "signin-form", "standForm", "sbForm", "signupForm", "emptyForm", "originForm", "newForm", "star-form", "days-form", "who",
             "signForm", "restoreForm", "createForm",  # Kalpa QR Pro account page: sign in, restore a purchase, make a code (24 Dec)
             "typeForm", "rForm",  # call page: typing to the AI instead of speaking; Route Movie: runs in the browser
             "wb-form", "owid-form", "sheet-form", "restore-form"}  # Chart Story: public-data loaders + Pro restore by payment ID
PAGES = ["00-hq/site/**/*.html", "00-hq/site/netlify/functions/**/*.mjs", "01-botbhai/botbhai/web/onboard.html", "04-extensions/site/*.html",
         "04-extensions/src/entrypoints/feedback/index.html",
         "06-finops/design/landing.html", "02-jobcard/apps/*/*.html", "08-microapps/qr/*.html", "08-microapps/pinveil/*.html"]

MAX_FIELDS = 5
GENERIC = {"submit", "send", "ok", "go", "continue", "next", "click here", "enter"}
# Names and labels browsers and password managers fill in by themselves (row 5). A hidden bot trap must not look like one.
AUTOFILL = re.compile(r"company|organi[sz]ation|web-?site|\burl\b|e-?mail|phone|\btel\b|mobile|\bname\b|address|city|state|zip|postal|country|fax", re.I)
KEEP_OUT = ("data-1p-ignore", 'data-lpignore="true"', "data-bwignore", 'data-form-type="other"')
CAPTCHA = re.compile(r"g-recaptcha|data-netlify-recaptcha|h-captcha|hcaptcha\.com|recaptcha/api", re.I)
FIELD = re.compile(r"<(input|select|textarea)\b[^>]*>", re.I)


def attr(tag: str, name: str) -> str:
    m = re.search(rf'\b{name}="([^"]*)"', tag, re.I)
    return m.group(1) if m else ""


def text_of(s: str) -> str:
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


def forms_in(src: str):
    """(id or name, whole form) for each form in a page or a page template."""
    for m in re.finditer(r"<form\b[^>]*>.*?</form>", src, re.S | re.I):
        tag = m.group(0).split(">", 1)[0]
        if "data-local-only" in tag or 'method="dialog"' in tag:
            continue
        yield attr(tag, "name") or attr(tag, "id"), m.group(0)


def traps(form: str) -> list[str]:
    """Hidden bot-trap fields, each with its label: anything inside class="hp"."""
    return re.findall(r'<(?:div|p)\b[^>]*class="hp"[^>]*>.*?</(?:div|p)>', form, re.S | re.I)


def expand(form: str) -> str:
    """Turn the order page's ${field("id", "Label", 'attrs')} calls into the inputs they print."""
    return re.sub(r"\$\{field\(\"(\w+)\", \"([^\"]*)\", '([^']*)'(?:, \"[^\"]*\")?\)\}",
                  lambda m: f'<label for="{m[1]}">{m[2]}</label><input id="{m[1]}" name="{m[1]}" {m[3]}>', form)


def check_form(form: str, reg: dict, page: str = "") -> list[tuple[str, int, str]]:
    out: list[tuple[str, int, str]] = []
    form = expand(form)
    hidden = traps(form)
    shown = form
    for t in hidden:
        shown = shown.replace(t, "")
    fields = [m.group(0) for m in FIELD.finditer(shown) if attr(m.group(0), "type").lower() not in ("hidden", "submit", "button")]

    need = [f for f in fields if re.search(r"\srequired\b", f) and attr(f, "type").lower() not in ("checkbox", "radio")]
    if len(need) > MAX_FIELDS and not reg.get("fields"):
        out.append(("FAIL", 1, f"{len(need)} required fields (most {MAX_FIELDS}); drop some or write why on the register"))
    if any(re.search(r'type="tel"|name="(phone|mobile|whatsapp)"|inputmode="tel"', f, re.I) for f in need) and not reg.get("phone"):
        out.append(("FAIL", 2, "a phone number is required with no reason on the register; make it optional or say why"))

    for t in hidden:
        tag = next((m.group(0) for m in FIELD.finditer(t)), "")
        bad = AUTOFILL.search(attr(tag, "name")) or AUTOFILL.search(text_of(t)) or AUTOFILL.search(attr(tag, "id"))
        if bad:
            out.append(("FAIL", 5, f"the hidden bot trap looks like a '{bad.group(0)}' field, so autofill can fill it for a real person"))
        if not all(k in tag for k in KEEP_OUT):
            out.append(("FAIL", 5, "the hidden bot trap does not tell password managers to skip it"))
        if "aria-hidden" not in t or 'tabindex="-1"' not in tag:
            out.append(("FAIL", 5, "the hidden bot trap can be reached by keyboard or screen reader"))
    if CAPTCHA.search(form):
        out.append(("FAIL", 6, "a puzzle captcha; use a hidden trap, a rate limit or an invisible check instead"))

    if not re.search(r'role="(alert|status)"|aria-live=', page or form):
        out.append(("FAIL", 8, "nowhere to show an error, so a failed send looks like nothing happened"))
    for f in fields:
        i = attr(f, "id")
        inside = any(f in lab for lab in re.findall(r"<label\b.*?</label>", shown, re.S | re.I))
        if not (inside or (i and f'for="{i}"' in shown) or "aria-label" in f):
            out.append(("FAIL", 8, f"no label on field '{attr(f, 'name') or i}'"))

    btns = [text_of(b) for b in re.findall(r'<button\b[^>]*type="submit"[^>]*>(.*?)</button>', form, re.S | re.I)]
    if not btns:
        out.append(("WARN", 9, "no submit button found in the page source"))
    for b in btns:
        if b.lower().strip(" .!→") in GENERIC and not reg.get("button"):
            out.append(("FAIL", 9, f"the button only says '{b}'; say what they get"))

    if not reg.get("reader"):
        out.append(("FAIL", 11, "nobody is named as reading these entries"))
    personal = any(re.search(r'type="(email|tel)"|name="(phone|email)"', f, re.I) for f in fields)
    if personal and not re.search(r"privacy", page or form, re.I):
        out.append(("FAIL", 14, "asks for contact details with no privacy link on the page"))
    if not reg.get("test") or not (R / reg["test"]).exists():
        out.append(("FAIL", 15, f"no test fills this form in ({reg.get('test') or 'none named'})"))
    return out


def run() -> tuple[list[tuple[str, str, str, int, str]], int]:
    rows, seen = [], set()
    for g in PAGES:
        for p in sorted(R.glob(g)):
            rel = p.relative_to(R).as_posix()
            if re.search(r"/(tests?|node_modules|vendor|dist)/", rel):
                continue
            src = p.read_text(encoding="utf-8", errors="replace")
            for key, form in forms_in(src):
                if key in NOT_LEADS or (rel, key) in seen:
                    continue
                seen.add((rel, key))
                if (rel, key) not in FORMS:
                    rows.append(("FAIL", rel, key, 15, "a new form: add it to the register in form_check.py"))
                    continue
                hits = check_form(form, FORMS[(rel, key)], src)
                rows += [(lvl, rel, key, row, why) for lvl, row, why in hits] or [("PASS", rel, key, 0, "")]
    for rel, key in FORMS.keys() - seen:
        rows.append(("FAIL", rel, key, 15, "on the register but not found on the page"))
    return sorted(rows, key=lambda r: (r[1], r[2], r[3])), len(seen)


def main() -> int:
    rows, n = run()
    fails = sum(r[0] == "FAIL" for r in rows)
    md = "--md" in sys.argv
    if md:
        print("### Customer forms (15 items, FORM-CHECKS.md)\n\n| Form | Row | Result |\n|---|---|---|")
    for lvl, rel, key, row, why in rows:
        if md:
            print(f"| {rel} `{key}` | {row or ''} | {lvl} {why} |")
        else:
            print(f"{lvl:4} {rel} [{key}]" + (f" row {row}: {why}" if why else ""))
    print(f"\n{n} forms checked, {fails} FAIL, {sum(r[0] == 'WARN' for r in rows)} WARN")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
