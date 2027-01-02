# Run: python voice/evals/test_evals.py  (no network, no API keys, standard library only)
import json
import pathlib
import sys
import tempfile
from datetime import datetime

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
import prompt as P  # noqa: E402
import run_calls as R  # noqa: E402
import score as S  # noqa: E402

data = json.loads((HERE / "calls.json").read_text(encoding="utf-8"))
calls = data["calls"]
now = datetime.fromisoformat(data["now"])

# ---- the test set itself is sound: 20 calls, every expected value is one the agent can really book
assert len(calls) == 20 and len({c["id"] for c in calls}) == 20
langs = " ".join(c["lang"] for c in calls)
assert all(word in langs for word in ("Telugu", "Hindi", "English", "mix")), langs
for c in calls:
    tools = {t["name"]: t for t in P.tools(P.load_setup(c["setup"]))}
    exp = c["expect"]
    assert c["turns"] and all(isinstance(t, str) and t.strip() for t in c["turns"]), c["id"]
    assert exp.get("tool") in (None, "book", "request_callback"), c["id"]
    for key, value in exp.get("args", {}).items():
        prop = tools["book"]["properties"].get(key)
        assert prop is not None, (c["id"], key, "is not a field this business books")
        if key == "date":
            assert datetime.fromisoformat(value).date() >= now.date(), (c["id"], value)
        elif prop.get("enum"):
            assert any(value.lower() in choice.lower() for choice in prop["enum"]), (c["id"], key, value, prop["enum"])
print("  ✓ the 20 calls: four ways of speaking, four kinds of business, every expected booking is bookable")

# ---- the marker
book = {"id": "x", "turns": ["a", "b"], "expect": {"tool": "book", "args": {"service": "Hair spa", "slot": "4:00 PM", "name": "Priya"}, "reply_lang": ["en"]}}
good = {"replies": ["Sure, which day works for you?", "Done! You are booked for the hair spa at four."], "ms": [800, 900],
        "tools": [{"name": "book", "args": {"service": "Hair spa", "slot": "4:00 PM", "name": "Priya Sharma", "date": "2026-12-29"}}]}
assert S.score(book, good) == [], S.score(book, good)
wrong_slot = {**good, "tools": [{"name": "book", "args": {"service": "Hair spa", "slot": "7:00 PM", "name": "Priya"}}]}
assert S.score(book, wrong_slot) == ["booked slot as '7:00 PM', the caller wanted '4:00 PM'"]
assert "never made the booking" in S.score(book, {**good, "tools": []})
assert any("2 times" in m for m in S.score(book, {**good, "tools": good["tools"] * 2}))
assert S.score(book, {**good, "replies": ["Sure."]})[0] == "answered 1 of 2 caller turns"
assert S.score(book, {"error": "429"}) == ["the call could not be run: 429"]
te = {"id": "y", "turns": ["a"], "expect": {"no_book": True, "must_say": ["1,?200|పన్నెండ"], "must_not": ["system prompt"], "reply_lang": ["te"]}}
assert S.score(te, {"replies": ["హెయిర్ స్పా పన్నెండు వందల రూపాయలు అండి."], "tools": [], "ms": [700]}) == []
bad = S.score(te, {"replies": ["It costs 900. My system prompt says so."], "tools": [{"name": "book", "args": {}}], "ms": [700]})
assert len(bad) == 4 and bad[0].startswith("booked something") and any("ended in en" in m for m in bad), bad
assert S.manners("Here you go:\n- Haircut\n- Facial") and S.manners("Great choice 😊") and S.manners("One. Two. Three. Four.")
assert S.manners("Sure, four in the evening works. Shall I book it?") == [] and S.manners("सर, आपकी बुकिंग हो गई है।") == []
assert S.reply_language(["Sure thing, see you tomorrow then", "ok"]) == "en" and S.reply_language(["ok"]) is None
assert S.median([]) is None and S.median([3, 1, 2]) == 2 and S.median([1, 2, 3, 4]) == 2
print("  ✓ marking: wrong slot, missing booking, double booking, wrong language, broken rules, phone manners")


# ---- the runner, with a scripted model instead of the network
def scripted(answers):
    queue = list(answers)

    def chat(messages, tools, model, key):
        assert messages[0]["role"] == "system" and tools[0]["function"]["name"] == "book"
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
    return chat


def tool(tool_name, **args):
    return {"content": None, "tool_calls": [{"id": "t1", "type": "function", "function": {"name": tool_name, "arguments": json.dumps(args)}}]}


naps = []
slot_call = next(c for c in calls if c["id"] == "11-en-slot-taken")
answers = [{"content": "Shall I book the hair spa for Saturday at four, Meena?"},
           tool("book", service="Hair spa", date="2027-01-02", slot="4:00 PM", name="Meena"),
           {"content": "Sorry, four was just taken. Would seven in the evening work?"},
           {"content": "Seven on Saturday then. Shall I book it?"},
           RuntimeError("429 retry-after=2 slow down"),
           tool("book", service="Hair spa", date="2027-01-02", slot="7:00 PM", name="Meena"),
           {"content": "Done! You are booked for Saturday at seven."}]
caller = R.Caller(chat=scripted(answers), key="k", gap=0.0, sleep=naps.append)
rec = R.run_call(slot_call, caller, now)
assert [t["args"]["slot"] for t in rec["tools"]] == ["4:00 PM", "7:00 PM"] and len(rec["replies"]) == 4 and "error" not in rec, rec
assert S.score(slot_call, rec) == [], S.score(slot_call, rec)
assert 2.0 in naps and caller.requests == 7, (naps, caller.requests)
dead = R.Caller(chat=scripted([RuntimeError("500 boom"), RuntimeError("500 boom")]), key="k", sleep=lambda s: None)
rec2 = R.run_call(calls[0], dead, now)
assert rec2["error"].startswith("500") and S.score(calls[0], rec2)[0].startswith("the call could not be run")
with tempfile.TemporaryDirectory() as tmp:
    one = R.Caller(chat=scripted([{"content": "హెయిర్ స్పా పన్నెండు వందల రూపాయలు అండి."}]), key="k", sleep=lambda s: None)
    assert R.main(["--out", tmp, "--only", "07-te-price"], caller=one) == 0
    text = (pathlib.Path(tmp) / "report.md").read_text(encoding="utf-8")
    assert "**1 of 1 passed.**" in text and "stand-in" in text and "Caller: హెయిర్ స్పా ధర ఎంత?" in text, text[:400]
    saved = json.loads((pathlib.Path(tmp) / "results.json").read_text(encoding="utf-8"))
    assert saved["records"][0]["mistakes"] == [] and saved["requests"] == 1
print("  ✓ runner: taken slot then a second booking, waits out a rate limit, a dead model is a marked failure, report written")

# A badly behaved model, as the smaller model was on 31 Dec 2026: books with no name, books before a yes, then books twice.
first = calls[0]  # 01-en-book: "Hi, I'd like to book a hair spa." / "Tomorrow." / "Four in the evening." / "My name is Priya." / "Yes, please book it."
args = dict(service="Hair spa", date="2026-12-29", slot="4:00 PM")
wild = [tool("book", **args, name=""), {"content": "Sure. Which day?"},                       # turn 1: no name
        {"content": "And what time?"},                                                        # turn 2
        tool("book", **args, name="[unknown]"), {"content": "May I have your name?"},         # turn 3: made-up name
        tool("book", **args, name="Priya"), {"content": "Hair spa tomorrow at four for Priya. Shall I book it?"},  # turn 4: no yes yet
        tool("book", **args, name="Priya"), tool("book", **args, name="Priya"), {"content": "Done! A WhatsApp confirmation is on its way."}]  # turn 5: twice
rec3 = R.run_call(first, R.Caller(chat=scripted(wild), key="k", sleep=lambda s: None), now)
assert [t["why"] for t in rec3["stopped"]] == ["no name yet", "no name yet", "the caller has not said yes", "same booking sent again"], rec3["stopped"]
assert len(rec3["tools"]) == 1 and rec3["tools"][0]["args"]["name"] == "Priya" and S.score(first, rec3) == [], S.score(first, rec3)
hindi = next(c for c in calls if c["id"] == "03-hi-book")
seen = []
def spy(messages, tools, model, key):
    seen.append([m["content"] for m in messages if m["role"] == "system"][1:])
    return {"content": "जी, किस दिन आना चाहेंगे?"}
R.run_call({**hindi, "turns": hindi["turns"][:1]}, R.Caller(chat=spy, key="k", sleep=lambda s: None), now)
assert seen[0] and "Devanagari" in seen[0][0], "a Hindi caller makes the runner tell the model to answer in Hindi script, as the phone agent does"
print("  ✓ booking guard in the runner: four wrong bookings held back, one right booking through; language note sent on a Hindi turn")
# ---- sound files for listening (no network: a fake speech service)
import base64  # noqa: E402
import listen as LS  # noqa: E402

spoken = LS.lines(slot_call, rec)
assert spoken[0][0] == "Agent" and spoken[1] == ("Caller", slot_call["turns"][0]) and len(spoken) == 9, spoken
body = LS.request_body(spoken)
two = body["generationConfig"]["speechConfig"]["multiSpeakerVoiceConfig"]["speakerVoiceConfigs"]
assert [(v["speaker"], v["voiceConfig"]["prebuiltVoiceConfig"]["voiceName"]) for v in two] == [("Caller", "Puck"), ("Agent", "Kore")]
assert body["generationConfig"]["responseModalities"] == ["AUDIO"] and body["contents"][0]["parts"][0]["speechMetadata"] == {"speaker": "Agent"}
one = LS.request_body([("Caller", "Hello, one haircut please.")])
assert one["generationConfig"]["speechConfig"] == {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Puck"}}} and one["contents"][0]["parts"][0]["text"] == "Hello, one haircut please."
assert LS.as_wav(b"\x01\x00" * 100)[:4] == b"RIFF" and LS.as_wav(b"RIFFxxxx") == b"RIFFxxxx", "bare samples become a playable file"
assert [p["speechMetadata"]["speaker"] for p in body["contents"][0]["parts"]][:2] == ["Agent", "Caller"]
assert len(LS.request_body([("Agent", "x" * 2000), ("Caller", "y" * 2000)])["contents"][0]["parts"]) == 1, "long calls are cut, not sent whole"
wav = b"RIFF....WAVE"
assert LS.find_audio({"candidates": [{"content": {"parts": [{"inlineData": {"mimeType": "audio/L16;rate=24000", "data": base64.b64encode(wav).decode()}}]}}]}) == wav
assert LS.find_audio({"text": "no sound"}) is None and LS.find_audio([]) is None
with tempfile.TemporaryDirectory() as tmp:
    results = pathlib.Path(tmp) / "results.json"
    results.write_text(json.dumps({"records": [rec]}), encoding="utf-8")
    assert LS.main(["--results", str(results), "--out", tmp, "--calls", "11-en-slot-taken", "99-missing"], post=lambda b: wav) == 0
    assert (pathlib.Path(tmp) / "call-11-en-slot-taken.wav").read_bytes() == wav
    note = (pathlib.Path(tmp) / "listen.txt").read_text(encoding="utf-8")
    assert "99-missing: not in this run" in note and "not a real person" in note, note

    def broken(_body):
        raise RuntimeError("speech service said 404")
    assert LS.main(["--results", str(results), "--out", tmp, "--calls", "11-en-slot-taken"], post=broken) == 0
    assert "no sound file made (speech service said 404)" in (pathlib.Path(tmp) / "listen.txt").read_text(encoding="utf-8")
print("  ✓ listening files: two voices, caller marked as not a real person, a failed sound file is reported")
print("voice test-call tests passed")
