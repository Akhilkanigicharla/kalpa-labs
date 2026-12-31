# Form checks: 15 ways a form loses a customer (Kalpa standard, 24 Dec 2026)

From Akhil's reel "15 reasons your form is losing leads" (Mindset Affiliates, Facebook, sent 23 Dec 2026). It applies to every
form a customer sends to us, in every world. Sources and what we changed: `00-hq/research/reels-2026-12-24.md`.
Checked by `python3 00-hq/tools/form_check.py` (CI, `design` job). A new form fails until it is on that file's register with
the test that fills it in and the place its entries land.

| # | Item | Kalpa rule | Check |
|---|---|---|---|
| 1 | Too many fields | ask only what the reply or the order needs; at most 5 required fields, or a written reason on the register. Fewer is not always better: in one Unbounce test, cutting 9 fields to 6 lost 14% of sign-ups, so cut the ones nobody needs, not the ones people like to answer | form_check |
| 2 | Phone number required | optional, unless the reply or the delivery needs it, and then the page says what it is for. Numbers from outside India work too | form_check |
| 3 | No thank-you | after sending, say their name if we have it, that we have it, and what happens next. Give a time only if we keep it | manual + the form's own test |
| 4 | No instant follow-up | Akhil gets a line on Telegram the moment a request lands; the aim is a reply within the hour | `submission-created.mjs` + its test |
| 5 | Spam filter eating real people | the hidden bot trap has a name and label no browser fills in by itself (never company, website, url, phone), tells password managers to skip it, and a filled trap says "press once more". It never fails in silence or pretends it worked. Once a week someone looks in the Netlify spam list | form_check + the form's own test |
| 6 | Captcha nobody can solve | no puzzles. Hidden trap, rate limit, minimum fill time, or an invisible check | form_check |
| 7 | Tiny fields on mobile | text in fields 16 px or more (iPhones zoom in below that), fields and buttons 44 px or more tall | `test_tap_sweep.py`, `ui_audit.py` |
| 8 | Errors that erase what they typed | keep every word on any error, show the message beside the field, move to the first problem; every field has a label | form_check + the form's own test |
| 9 | A button that just says Submit | the button says what they get or what it does: "Get a reply on WhatsApp", "Save brief and go to payment" | form_check |
| 10 | No reason to fill it in | one line above the form says what they get and who answers | manual |
| 11 | An inbox nobody checks | every form has a named place its entries land and a person or alert that reads it | form_check register |
| 12 | No text back | a message to the customer only on the channel they agreed to. No automatic SMS in India: TRAI needs a registered sender and template, so we use WhatsApp or email | manual |
| 13 | Hidden below the fold | the first screen has a button that jumps to the form; the form itself can sit lower | manual |
| 14 | No privacy note | a privacy link next to the form, and one line on what the details are used for | form_check, `launch20.py` row 6 |
| 15 | Nobody has tested it since launch | a test fills the form in like a customer on every change, and one real entry is sent after every deploy | form_check register |

## Where our forms stand (24 Dec 2026)

| Form | Was wrong | Now |
|---|---|---|
| Contact form (home and BotBhai pages) | the hidden trap was called "Company", which browsers fill in, and then the button did nothing at all; the button said "Send"; numbers outside India were refused; nothing told Akhil a request had come | fixed, all four |
| Map Story order | a filled trap answered "saved" for a brief that was never saved, and the page then asked for payment | fixed: it says to press once more |
| Kit checkout, kit review, Ledger Peaks X-ray | trap called "website"; "reload the page" could fail the same way again | fixed: the next press goes through |
| QR stand order, BotBhai onboarding | nothing; more than 5 fields, with a reason on the register | pass |
| Tab Lifeboat goodbye and feedback forms | nothing | pass |

Still a person's job: rows 3, 10, 12 and 13 when a form is made or changed; a look in the Netlify spam list once a week;
and one real test entry after the next deploy (row 15), which also proves the Telegram line works live.
