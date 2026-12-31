# W-photo-help-pages · Photo Studio: five help answers for ID photos

_Agent: Kavi · model gemini-3.5-flash-lite · Vigil: PASS (openai/gpt-oss-20b, accuracy 5/5 usefulness 5/5 complete 5/5 rules 5/5) · 2026-12-25T08:17:53Z · status: waits for the free editor (closer.py)_

1. Where does my photo go?
According to `02-jobcard/apps/photo-studio/README.md`, photos never leave your device. There is no upload code. The page Content-Security-Policy blocks all outside requests, including analytics, CDNs, and Google fonts. The face finder runs locally on your phone using files served directly by the site.

2. How do I take the photo at home?
Per `02-jobcard/apps/photo-studio/README.md`, you follow a built-in lighting guide before taking the picture. An on-device face finder places the head box, levels your eyes, and checks each official rule, providing a plain fix if an adjustment is needed.

3. What background do I need?
As stated in `02-jobcard/apps/photo-studio/README.md`, you should check your hair edge against a plain background, specifically noting requirements for Schengen or Japan rules. The app also includes a beta background replacement function.

4. How do I get the right size for a form?
Based on `02-jobcard/apps/photo-studio/README.md`, the app checks rules for nine different documents. It computes output sizes at 300 or 600 dpi or exact upload dimensions, and arranges print sheets for 4x6 inch or A4 paper.

5. What if my photo has an error or is refused?
According to `02-jobcard/apps/photo-studio/README.md`, the app displays plain messages for empty, wrong, or too-big files. It gives clear pass, warn, or fail reasons, and instead of a hard block, it provides a "Save anyway" option.
