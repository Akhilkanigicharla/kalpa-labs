# How Kalpa uses instagram-agent-skill (MIT, unmodified copy; reel of 24 Dec 2026, A622)

Thirteen Instagram skills (plan, reel, caption, carousel, story, profile, audit, human, reply, comment, dm, repurpose, viral) and six small Python checkers that use only Python's standard library and never touch the network. The skills write copy-ready drafts; **they do not post**, by their own design.
Who uses it: the marketing team for every product's Instagram and Facebook reels, captions and carousels. `00-hq/marketing/ig_lint.py` runs its caption and hook checkers on a draft before it reaches the approve-or-skip queue.
Kalpa rules win where they differ:
- **Posting** is only through Meta's own Content Publishing API (`feat/ig-unified-login`) after Akhil's Approve tap. No browser automation, no follow/unfollow, no auto-comments.
- **`ig-viral`** asks a person to browse other accounts by hand. Agents do not do this and never scrape Instagram (rule 4).
- **`ig-dm`** drafts only. No DM is sent to anyone who has not written first, and none without Akhil.
- **`ig-human`** may fix rhythm and wording. It may never add a fact, number or story that is not in the draft's checked sources.
- Voice comes from `00-hq/marketing/skills/brand-voice.md`, not `templates/voice.md`.
