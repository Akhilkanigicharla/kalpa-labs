"""Voice auditions on Caramel-2 (Apache-2.0, by Cloudy), asked from its own public Space. usage: space.py <out>"""
import pathlib
import shutil
import sys
import time

from gradio_client import Client

out = pathlib.Path(sys.argv[1])
LINES = [
    ("Thinking", "So... you've got twelve tabs open, and Chrome just closes. <p:200> All of it. Gone."),
    ("Happy", "With Tab Lifeboat, you press Restore, <p:200> and... oh, there they are! Every single one."),
    ("Normal", "Same groups, same colours. It's been saving a copy every five minutes, so you didn't have to do a thing."),
]
client = Client("naklecha/caramel-2")
client.view_api()
for seed in (827, 30, 132, 97):
    for voice in ("Female", "Male"):
        for i, (tone, text) in enumerate(LINES, 1):
            for go in range(3):
                try:
                    r = client.predict(text, voice, tone, seed + i, api_name="/generate")
                    p = r[0] if isinstance(r, (list, tuple)) else r
                    folder = out / f"caramel-{voice.lower()}"
                    folder.mkdir(parents=True, exist_ok=True)
                    shutil.copy(p, folder / f"{i}-{seed}.wav")
                    print("OK", voice, i, seed, str(r)[-80:])
                    break
                except Exception as e:  # the free GPU line is shared: wait, then try again
                    print("WAIT", voice, i, seed, str(e)[:200])
                    time.sleep(30)
