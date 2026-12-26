# SSC Shorts: how they are made

Two versions, both about 22 to 27 seconds, vertical 1080x1920, nothing uploaded by these scripts.

- `stock-percent.json`: the percent trap (+20% then -20% is -4%), male Indian-English voice.
- `stock-ejoty.json`: the EJOTY coding trick (E, J, O, T, Y = 5, 10, 15, 20, 25), female voice.
- `plan-percent.json`, `plan-ejoty.json`: captions for the two 15-second Canva clips (finish_short.py).

## On the laptop (C:\kalpa)

1. Tools: ffmpeg, then `pip install pillow soundfile git+https://github.com/huggingface/parler-tts.git`.
2. Footage: for each shot file name in a plan (it says what the shot shows), pick a free clip on Pexels
   (https://www.pexels.com/videos/). Pexels' licence lets us edit the videos and use them in marketing,
   with no credit needed; it forbids showing people in a bad light or as endorsing us. Prefer Indian
   students, no readable brand names, no one talking to camera. Save it under that exact name in
   `clips\percent\` or `clips\ejoty\`, and write its Pexels page link in `clips\credits.txt`.
   Set each shot's `start` to the best moment in the clip.
3. Music (optional): a calm instrumental from Pixabay Music (check the track page shows the Pixabay
   Content License), saved as the plan's `music` name; or set `"music": null` for none.
4. Voice: `python tts_lines.py stock-percent.json voice\percent` (Indic Parler-TTS, Apache-2.0,
   Indian-English voices; the plan's `voice` names the speaker, e.g. Jatin, Kabir or Raghav for a man,
   Mary, Meera or Priya for a woman). Listen to `line00.wav`; change the voice or seed if it sounds off.
5. Build: `python build_short.py stock-percent.json voice\percent clips\percent out\percent.mp4`
   (same for ejoty). Captions follow each spoken line exactly; a small "AI voice" label sits top-left.
6. Check: open the video, look for any readable text or logo in the footage and any caption that does
   not match the voice. The Canva percent clip shows garbled handwriting, so do not use it.

The two Canva clips can still be finished with `finish_short.py` and the `plan-*.json` files if their
frames show no garbled text.
