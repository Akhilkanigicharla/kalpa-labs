# Institute licence (b3 add-on)

One payment from a coaching institute, one copy of a kit for each of its students, each stamped with the student's name.

**Price (approved by Akhil 11 Nov 2026, `shop/shop.json`):** ₹99 a copy, at least 30 copies (₹2,970). Up to 500 copies an order.

## How an order works
1. The institute pays (the institute payment option in the shop, or an invoice) and emails the student list: one name a line, or a CSV with a `name` column.
2. Akhil forwards the list to Claude in the chat and says which kit and the institute's name.
3. A Claude session builds the kit file (`exam-kits/build.py` or `gate-2027/build_kit.py` into the git-ignored `03-kits/products/`), then runs:

       python3 03-kits/institute/stamp.py --kit 03-kits/products/<kit>.xlsx --names <names file outside the repo> \
           --institute "<institute name>" --order INST-YYYY-NNN

   It prints the copy count and the amount to check against the payment, and writes `03-kits/products/institute/<order>/<order>.zip`.
4. Claude puts the zip in Akhil's private Drive folder "Kalpa exam kits: files to send"; Akhil emails it to the institute.
5. Claude deletes the name list and the order folder once Akhil says it's sent.

## What each copy gets
- A **Licence** tab: the student, the institute, the order, copy N of M, and four plain-language terms (own study only, updates if the official notice changes, not an official exam-board product, names deleted after delivery).
- A licence line at the end of the **Start** tab (below everything, so no formula moves) and the student's name in every tab's print footer.

## Rules
- The repo is public: student names never go into git, GitHub Actions, artifacts, logs or memory (DPDP). The stamp tool has no network.
- Names are cleaned: control characters removed, spaces tidied, 60 characters at most, and a leading `= + - @` is dropped so no name can run as a sheet formula.
- Tests: `python3 03-kits/institute/test_stamp.py` (hostile names, 30-copy minimum, formulas unchanged, Telugu names).
