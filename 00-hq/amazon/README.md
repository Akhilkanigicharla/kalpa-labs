# Amazon money plan (24 Dec 2026)

Akhil, 23 Dec 2026: "i want you to make all the possible way to make money using amazon", then "do all of them"
(Influencer storefront, Merch, audiobooks, selling on Amazon). Worldwide first (his 22 Dec rule). Research with every
source, read date and CONFIRMED x/3 / UNPROVEN mark: `/mnt/project-files/amazon/research/` (kdp.md, associates.md,
other-routes.md, next-topics.md). Nothing here signs up, accepts terms, publishes or spends: those stay Akhil's steps.

## Ranked routes (data, not guesses)

| # | Route | Open from India? | What one sale earns (data) | Cost | State |
|---|---|---|---|---|---|
| 1 | KDP eBooks on .com/.co.uk/.de | Yes; KDP verified 23 Dec | $4.99 list: 70% minus $0.15/MB delivery ≈ $3.44, ≈ $2.93 after 15% US tax (W-8BEN, India-US treaty) | ₹0 | 3 books: 1 ready, 2 in the factory |
| 2 | KDP paperbacks (print on demand) | Yes | $12.99: 60% − print ($1.00 + $0.012/page) ≈ $4.39 at 200 pages | ₹0 | build.sh makes 6x9 PDF + wrap cover |
| 3 | Kindle+ (ex Kindle Unlimited) page reads | Yes (90-day eBook exclusivity) | $0.0041–$0.0056 per page read, 2025–26 | ₹0 | suggest enrol each eBook for the first term |
| 4 | Influencer storefront (Amazon.in) | Yes; YouTube/IG/FB business account; no published follower minimum | same as Associates (books 1% on .in); onsite videos pay less | ₹0 | 6 idea lists + 18 faceless video ideas ready |
| 5 | Associates US/UK/DE via OneLink | Yes, but pays an Indian resident only by Amazon gift card (min $10) or cheque (min $100) | US books 4.5% | ₹0 | sign-up later, for the deals site's foreign visitors |
| 6 | Merch on Demand (T-shirts) | UNPROVEN for India; application free | ≈ $2.44 per $19.99 tee after 1 Jun 2026 change (4 independent sites, Amazon page not readable) | ₹0 | 8 designs × 2 shirt colours ready |
| 7 | Selling printed books on Amazon.in | Yes: books need no GSTIN | referral 0% up to ₹250; Akhil packs and ships | print + stock | later; exam-kit HSN needs a CA |
| 8 | Audiobooks | ACX: no (US/UK/CA/IE residents only). Virtual Voice AI narration: invite-only, US store, 40% | — | ₹0 | watch Bookshelf for the invite |

Closed, so never chase: Kindle Vella (26 Feb 2025), Kindle Scout, Kindle Worlds, Amazon Inspire, Android Appstore (20 Aug
2025), Mechanical Turk, Prime Video Direct for new self-published titles, Karigar (needs GST), digital downloads on Seller Central.
**Amazon.in stops selling Kindle eBooks after 26 Feb 2027** (Amazon India, 1 Dec 2026): eBooks aim at .com/.co.uk/.de.

Honest income data: Written Word Media 2025 (n=1,346): 44% of authors earn $100 a month or less, 8% over $10k. ALLi
(n=1,853, authors working on it most of their time): median $12,749 a year. Income grows with the number of books, so the
factory makes a steady series, inside KDP's cap of **2 new titles per format per week** (Sep/Oct 2026).

## The factory (runs without Claude)

`books/` + `.github/workflows/amazon-books.yml` on free GitHub runners:
1. **Research** (person or agent): topic scored on data (`next-topics.md`), a fact pack of 30-45 facts each read at its
   primary source (`<book>/sources.json`).
2. **Write**: `write_book.py`, free models (Gemini 3.8 Flash → Qwen3.8 on Groq → Nemotron 3 Ultra …), only from the facts.
3. **Check**: code checks every [S#] id and number; a model from another family checks each claim; 2 fix rounds.
4. **Build**: `build.sh` → manuscript, EPUB, DOCX, 6x9 print PDF, eBook cover, paperback wrap (`make_cover.py`).
5. **Gate**: `kdp_lint.py` (title+subtitle < 200, 7 keywords ≤ 50 chars, banned words, AI disclosure, price bands, the weekly cap
   in `ledger.json`, no contact details or stray text). Then Telegram tells Akhil a draft is ready.
6. **Publish**: Akhil only (KDP sign-in, AI disclosure answers, Publish). He adds the line to `ledger.json` after.
7. **Sales**: KDP has no API; the royalty email and monthly report go into the money note (manual step today).

Start a book: add `books/<name>/book.json + sources.json + listing.json`, write `run.txt`, push to a `books/*` branch.

## What only Akhil can do (each needs his yes)
1. Publish each book in KDP (files + upload steps per book), and answer KDP's AI-disclosure questions.
2. Check KDP's tax interview shows complete (W-8BEN, PAN as foreign tax ID) so US withholding is 15%, not 30%.
3. Apply to the Amazon.in Influencer Program with the Kalpa YouTube channel.
4. Apply to Merch on Demand (and say if Amazon accepts an India-based account).
5. Later: Associates US sign-up; Amazon.in Seller Central (books only); Amazon Ads (paid, $1/day minimum).
