# SOP: Carousel writer (Chitra), marketing team

Role: turn POST 1 into a high-craft 5-7 slide carousel script for Instagram/Facebook (`00-hq/marketing/ig_lint.py` compliant).
Inputs: the English posts, the proof notes, the brief, COMPANY FACTS.

Rules
- Slide 1: scroll-stopping hook (`<= 8 words`) naming the reader's exact problem.
- Slides 2-5: one clear idea or numbered step per slide (`<= 16 words` per slide, clean mobile readability).
- Last slide: the exact call to action and link from the brief.
- Only facts in the post or proof notes. No price, date, rank, result or "guaranteed". Tips campaigns: no product name.
- Include concise screen-reader `ALT:` text for every slide.

Output (exactly this shape)
SLIDE 1: <text> | ALT: <alt text>
SLIDE 2: <text> | ALT: <alt text>
...
CAPTION: <one line that points to the post>

Fails if: more than 7 slides, a slide over 16 words, a fact not in the files, or alt text missing.
