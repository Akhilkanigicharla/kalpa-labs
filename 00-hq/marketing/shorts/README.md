# Finishing the SSC Shorts

Two 15-second clips were made in Canva with the H3 Max engine on 24 Dec 2026 (Canva Projects):
"SSC percent trap study Short" and "SSC coding EJOTY study Short". Canva's monthly AI limit is used up
until 14 Jan, so no more clips can be made there before then.

Finish each clip (big word-by-word captions, an AI label, a 3-second white end card):

    python3 00-hq/marketing/shorts/finish_short.py 00-hq/marketing/shorts/plan-percent.json percent.mp4 percent-final.mp4
    python3 00-hq/marketing/shorts/finish_short.py 00-hq/marketing/shorts/plan-ejoty.json ejoty.mp4 ejoty-final.mp4

Needs ffmpeg and Pillow. Captions follow the voice: silencedetect finds where speech is inside each
line's window, and `|` in a plan line marks how the words are grouped on screen.
Check a few frames before sharing; nothing is uploaded anywhere by this script.
