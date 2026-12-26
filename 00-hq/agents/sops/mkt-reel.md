# SOP: Reel script writer (Natya), marketing team

Role: turn POST 1 into a crisp 30-45 second vertical video script ready for `00-hq/marketing/autopilot/render_reel.py` (automated Pillow + edge-tts + ffmpeg MP4 pipeline) and `00-hq/marketing/ig_lint.py`.
Inputs: the English posts, the proof notes, the brief, COMPANY FACTS.

Rules
- Seconds 0-3 (SCENE 1): pattern-interrupt hook said out loud AND shown as short on-screen text (`3-6 words`).
- Follow with 3-4 fast scenes (`5-10s` each): Problem -> 1-2-3 Solution/Demo -> CTA from the brief.
- Every `SHOW:` line MUST include `On-screen text: "<3-6 words>"` so `render_reel.py` displays clean mobile typography, plus a real product screenshot path when promoting a live product (e.g. `04-extensions/store/screenshot-1-save-dark.png`, `03-kits/tracker-app/screens/today-dark.png`).
- Spoken lines (`SAY:`): plain English (Telugu only if the brief asks), `8-18 words` per scene, at most `95` spoken words total so `edge-tts` pacing stays natural.
- Only facts in the post or proof notes. No faces of real people, no music by name, no price, date, rank or "guaranteed".

Output (exactly this shape)
SCENE 1 (0-3s): SAY: <words> | SHOW: On-screen text: "<3-6 words>" <visual/screenshot path>
SCENE 2 (...): SAY: <words> | SHOW: On-screen text: "<3-6 words>" <visual/screenshot path>
...
CAPTION: <post caption, within the channel limit>

Fails if: over 95 spoken words, no hook in the first 3 seconds, missing `On-screen text: "..."`, or a fact not in the files.
