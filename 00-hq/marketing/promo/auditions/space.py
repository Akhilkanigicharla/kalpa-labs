"""Voice auditions on Caramel-2 (Apache-2.0, by Cloudy), asked from its own public Space. usage: space.py <out>"""
import pathlib
import shutil
import sys
import time

from gradio_client import Client

out = pathlib.Path(sys.argv[1])
LINES = {  # line: [(tone, words)...], the most wanted first
    "3": ("Natural", "Same groups, same colors. It's been saving a copy every five minutes, <p:200> so you didn't have to do a thing."),
    "2a": ("Amused", "But with Tab Lifeboat, you press Restore, <p:200> and... oh, there they are! Every single one."),
    "1": ("Thinking", "So... you've got twelve tabs open, and Chrome just closes. <p:200> All of it. Gone."),
    "2": ("Happy", "But with Tab Lifeboat, you press Restore, <p:200> and... oh, there they are! Every single one."),
}
client = Client("naklecha/caramel-2")
client.view_api()
for seed in (827, 30, 132):
    for i, (tone, text) in LINES.items():
        for voice in ("Female", "Male"):
            for go in range(2):
                try:
                    r = client.predict(text, voice, tone, seed, api_name="/generate")
                    folder = out / f"caramel-{voice.lower()}"
                    folder.mkdir(parents=True, exist_ok=True)
                    shutil.copy(r[0], folder / f"{i}-{seed}.wav")
                    print("OK", voice, i, seed, r[1], flush=True)
                    break
                except Exception as e:  # the free GPU line is shared: wait, then try once more
                    print("WAIT", voice, i, seed, str(e)[:240], flush=True)
                    time.sleep(20)
