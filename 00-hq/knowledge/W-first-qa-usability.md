# W-first-qa-usability · Usability tester (Quality assurance): Can a layman follow the skill setup steps in under 10 minutes?

_Agent: Kavi · model gemma-4-26b-a4b-it · Vigil: PASS (glm-4.7-flash, accuracy 5/5 usefulness 3/5 complete 5/5 rules 5/5) · 2026-12-26T03:53:49Z · status: waits for the free editor (closer.py)_

**Usability Test – Map Story Skill Setup**
*Goal: Can a lay-person finish the three-step setup in < 10 min?*

This is a simulation analysis of the provided instructions, not an observed user test.

| # | Old step (as shown on the download page) | Re-written beginner-friendly step | What the buyer should see after completing the action |
|---|----------------------------------------------|----------------------------------------|-----------------------------------------------------------|
| 1 | In Claude's settings, turn on code execution and file creation. | Open Claude.ai.<br>Go to settings.<br>Turn on "code execution and file creation".<br>*(Note: Requires a paid Claude plan)* | The setting is toggled on. |
| 2 | Go to claude.ai/customize/skills, upload each zip you downloaded (leave it zipped), and turn the skill on. | Go to claude.ai/customize/skills.<br>Upload the zip file you downloaded.<br>Keep the file zipped (do not extract it).<br>Turn the skill on. | The skill appears in your list as active. |
| 3 | Ask Claude: "Make a 30-second map video about the Salt March, as a reel." or "Make a bar chart race of these sales numbers." | Open a Claude chat.<br>Type a prompt like "Make a 30-second map video about the Salt March, as a reel."<br>Press enter. | A contact sheet of scenes, then an MP4 video or an animated GIF. |

---

### Test Outcome
- **Task success:** UNVERIFIED.
- **Time:** UNVERIFIED.
- **Top 3 confusions:** 
    1. Locating the specific "code execution" toggle within Claude's settings.
    2. The requirement for a paid Claude plan (setup fails on free plans).
    3. The delay between the prompt and the video—Claude shows a contact sheet first.

**Can a layman follow the steps in < 10 min?**
UNVERIFIED. This cannot be determined from the repo files alone without an observed test.

**Checked by:** `qa-regression-gate`
