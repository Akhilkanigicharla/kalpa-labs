---
name: social-post
description: Use when planning or writing a single Instagram/Facebook/LinkedIn/WhatsApp-status post for any Kalpa world. Post shapes, hooks and the plan the writer follows.
---

# Social post

The planner turns a brief into a short plan; the writer follows it with `copywriting.md`.

## Plan (planner output, 5 lines)
1. Reader: who, where.
2. Hook: the first line, under 12 words, naming their problem or a small surprising fact from research.
3. Body: 2-4 short sentences: what we built or learned, shown as an action.
4. CTA: the brand profile's CTA label + its real link (never `[add link]`; if the link is missing, stop and say so).
5. Hashtags: 3-5, local + topic (for example #Hyderabad #SmallBusiness).

## Shapes that work for us
- Build in public: "This week we built X. Here is what broke and what we fixed."
- Tip: one useful thing the reader can do today, then how our product does it for them.
- Before/after of a screen (real screenshots only).
- Question: ask owners about a real problem; reply to every answer.

## Limits
Instagram caption up to 2,200 characters, 3-5 hashtags. Keep posts under 1,300 characters so the hook shows on a phone.

## Instagram and Facebook drafts (A622)
Before a reel script, caption or carousel goes to the approve-or-skip queue, run `python3 00-hq/marketing/ig_lint.py draft.txt` and fix every line it prints under `fix:`. It checks what shows before "... more", the first line, and whether the text reads machine-written. It gives advice only; `brand-voice.md` still decides if the copy passes.
