---
name: human-content
description: The review every Kalpa marketing or sales text passes before it reaches Akhil's Post tap, the site or a store. Writers write to it; the reviewer (Claude, or the brain's reviewer when Claude is off) checks each line. Anything the reviewer is not sure of waits.
---

# Human-friendly content checklist

Akhil, 24 Dec 2026: "You need to review the content as well as human friendly." A post, page, store text or message goes out only
when every line below is a yes. The code checks in `pipeline.py` (hype words, shouting, length, links) catch some of it; the rest
needs a reader. A reviewer who is unsure about a line marks it **WAIT** with one sentence why, and the piece waits.

## The 11 checks

| # | Check | Yes when |
|---|---|---|
| 1 | True | Every fact, number and date is in a source file or a page we read today. Nothing is guessed. |
| 2 | One point | A reader can say what it is about in one short sentence. |
| 3 | Useful without buying | The reader learns or can do something even if they never click. |
| 4 | Sounds like a person | Read aloud, it sounds like a helpful senior or a friend, not an ad or a robot. |
| 5 | Plain words | No hype or filler words (list below). Short sentences. Acronyms explained once if the reader may not know them. |
| 6 | Right for the language | Telugu and Hindi read as written in that language, not word for word from English. If no native reader has checked it, the review note says so. |
| 7 | Honest | No "guaranteed", fake urgency, "best", "No. 1", invented numbers, or "only for <city>" on a product meant for everyone. |
| 8 | Right link | At most one link, our own, and it opens the page the text promises (checked on a 390 px phone screen). |
| 9 | Fits the channel | Within the length limit, at most 3 hashtags on Telegram, no placeholders like LINK_HERE left in. |
| 10 | Title matches | The title or first line is true of every point below it, not just the first one. |
| 11 | One next step | If we have a free page or tool for exactly this topic, the reader gets one plain line pointing to it; if we have none, no link. |

## Words and phrases we never use
Hype: revolutionary, game-changer, cutting-edge, seamless, unlock, leverage, synergy, elevate, supercharge, world-class,
next-level, disrupt, skyrocket, unleash, effortless, magic, must-have, hassle-free.
Robot filler: "in today's fast-paced world", "look no further", "dive into", "embark on", "empower", "say goodbye to",
"it's important to note", "whether you're a student or a professional", "as per company facts", "the prompt says".

## Good and bad, side by side

**Tracker post (product)**
- Bad: "Are you preparing for exams? You can use the free exam study tracker from Kalpa Kits. It helps for state and central exams. It is useful for people in Hyderabad. #Hyderabad #StudyTracker #Exams"
  (no point, says "useful" instead of showing it, limits a worldwide product to one city)
- Good: "Exam date fixed, but the syllabus feels endless? The free Kalpa study tracker breaks it into a few topics a day.
  1. Pick your exam and enter its date. 2. Mark the topics you have already covered. 3. Each day it shows what to study
  today. No sign-up, and it works offline."

**Study post (notes)**
- Bad: "ISRO on a rope of years: ..." (a "trick" that helps nobody remember; odd in English and in Telugu)
- Good: "ISRO in order: Aryabhata 1975, Chandrayaan-1 2008, Mangalyaan launched 2013 and reached Mars orbit 2014."

**Telugu**
- Bad: "రాష్ట్రం మరియు కేంద్ర పరీక్షల కోసం ఇది ఉపయోగపడుతుంది." (word-for-word English, stiff "మరియు")
- Good: "సైన్-అప్ అక్కర్లేదు. ఇంటర్నెట్ లేకపోయినా పనిచేస్తుంది." (how a person would say it)

**Store or page text**
- Bad: "Seamlessly supercharge your browsing with our revolutionary tab manager."
- Good: "Saves every tab and tab group, and keeps automatic snapshots, so a crash or update can't wipe them."

**Sales message**
- Bad: "Hurry! Limited time offer, best exam kit in India, guaranteed selection!"
- Good: "The kit has the full syllabus as a day-by-day plan and the revision notes. ₹199, one time." (price only where COMPANY
  FACTS says it is on sale)

## How the review is written
One line per check: `#n yes` or `#n FIX: <what to change>` or `#n WAIT: <why unsure>`. Any FIX or WAIT stops the piece. The
reviewer may rewrite the text itself (Claude does this), then reads it again from the top.
