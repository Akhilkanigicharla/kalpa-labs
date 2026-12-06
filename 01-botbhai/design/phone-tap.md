# Phone tap test on a real Android phone (A296)

The 390 px Playwright tap sweep runs in desktop Chromium pretending to be a phone. This one uses a real Android 14 phone
(a free emulator, Pixel 6 set to 390 dp wide) running real Chrome, inside GitHub Actions. It opens our own BotBhai
preview build, taps every link, button and form field the way a customer would, and saves a screenshot after every tap.
Light and dark. Nothing public: the site is served on the runner and reached from the phone through `adb reverse`;
Akhil's phone is never connected and no paid cloud phone is used.

- Run: Actions → `phone-tap` (manual, and Mondays 09:11 IST). About 40 minutes. Screenshots + `report.md` are in the
  run's `phone-tap` artifact (kept 30 days).
- Code: `00-hq/site/tests/phone_tap.py` (driver + judge), tests `00-hq/site/tests/test_phone_tap.py` (fake phone).
- Tools: phone-harness 0.3.3 (MIT, licence file in the PyPI wheel and on the GitHub repo, both read 6 Dec 2026),
  run unmodified with `DO_NOT_TRACK=1` so it sends no usage data; Android emulator + system image from Google's SDK on
  the runner.
- FAIL: page with no tap targets, a tap that errors, a button or standalone link under 44 dp tall (links inside
  running text exempt, read from the page source, the same rule as the Playwright sweep).
- WARN: a tap after which nothing on screen changed. A person reads each one (below).

## Run 47614484733, 6 Dec 2026: PASS

80 taps, 90 screenshots, 0 FAIL, 18 WARN. Smallest button: 44.8 dp.

| Page | Light taps | Dark taps |
|---|---|---|
| index.html (demo + chat) | 27 | 23 |
| inbox.html | 3 | 3 |
| dashboard.html | 3 | 3 |
| billing.html | 4 | 4 |
| 404.html | 5 | 5 |

Owner pages show their sign-in gate without a session, so only the gate is tapped there.

WARN triage (all 18 WARN screenshots looked at, 6 Dec):

| Tap | Why nothing changed | Verdict |
|---|---|---|
| Chat, English, Leads dashboard | already the selected tab or option | fine |
| आज का फ़्री क्विज़ (dark) | the chat already showed the quiz from the light run's tap (demo keeps its state) | fine |
| Send | empty message box: nothing to send | fine |
| key (dashboard, billing) | the keyboard opens, but it is a separate window the page tree does not see | fine |
| Open (dashboard, billing) | empty key: the page waits for one | fine |
| Excel (.xlsx), CSV | no change on screen; this test does not check that the file saved | open: A425 checks the file on the phone |
| Reset demo | demo already in its first state | fine |

Found by looking at the screenshots, not by the judge: in light mode the "See prices" link in the hero card is dark blue
on dark green (hard to read). Fix → A425.

## A425 result (6 Dec 2026)
Run 47634084986 (commit 0ef44fb): green, 83 taps, 0 FAIL. Excel and CSV taps show the "Saved … to your Downloads folder" note and give no WARN in light or dark; both files are in `/sdcard/Download`. "See prices" in the light hero measured on the phone screenshot: #F4EEDC on #1D3A25 = 10.75:1 (needs 4.5:1). The 18 WARN left are taps that open nothing new by design (selected tabs, empty Send, sign-in gate buttons).
