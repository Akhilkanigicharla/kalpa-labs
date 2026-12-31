# Run: python voice/test_callparts.py  (no network, no API keys, standard library only)
from datetime import datetime, timedelta, timezone

import calllog as C
import handover as H
import langfollow as L

# ---- langfollow: which language a caller turn is in
for text, want in [
    ("నాకు రేపు హెయిర్ స్పా కావాలి", ("te", "script")), ("मुझे कल बाल कटवाने हैं", ("hi", "script")),
    ("Naaku repu hair spa kavali", ("te", "roman")), ("Mujhe kal haircut karwana hai", ("hi", "roman")),
    ("I want to book a haircut for tomorrow", ("en", "plain")), ("ok", (None, "none")), ("Priya", (None, "none")),
    ("hair spa", (None, "none")), ("", (None, "none")), (None, (None, "none")),
    ("hair spa kavali", (None, "none")),  # one hint word is not enough
]:
    assert L.detect(text) == want, (text, L.detect(text), want)
print("  ✓ detect: Telugu and Hindi script, Tenglish, Hinglish, English, and no guess on short turns")

f = L.LanguageFollower("en")
assert f.update("నాకు రేపు హెయిర్ స్పా కావాలి") == "te" and f.lang == "te", "script switches at once"
assert f.update("ok") is None and f.update("four pm") is None and f.lang == "te", "short English words do not switch back"
assert f.update("Can you tell me the price for that please") is None, "one English turn is not enough"
assert f.update("And where exactly is your salon located") == "en", "two clear English turns switch back"
assert f.update("Mujhe kal haircut karwana hai") is None and f.update("Kitne baje aana hai mujhe") == "hi", "Hinglish needs two turns"
assert f.switches == [(1, "en", "te"), (5, "te", "en"), (7, "en", "hi")]
g = L.LanguageFollower("te")
assert g.update("Naaku repu kavali") is None and g.lang == "te", "same language: nothing to do"
assert g.update("Mujhe kal chahiye hai") is None and g.update("Naaku repu kavali andi") is None
assert g.update("Mujhe kal chahiye hai") is None, "a Telugu turn in between resets the Hindi count"
assert L.LanguageFollower("xx").lang == "en"
print("  ✓ follower: script at once, romanised and English after two turns, no flapping")

# ---- calllog: the record of a call
t0 = datetime(2026, 12, 31, 10, 0, tzinfo=timezone.utc)
log = C.CallLog("c-1", "+91 98765 43210", "en", started=t0)
for who, text in [("agent", "Good morning! Glow Studio."), ("caller", "Naaku repu hair spa kavali"), ("agent", "Sare andi.")]:
    log.say(who, text)
for s in (0.8, 1.1, 0.9, 2.4, None, -1, 500):
    log.replied_in(s)
log.event("language", **{"from": "en", "to": "te"})
log.event("booked", service="Hair spa", date="Fri, 01 Jan", slot="4:00 PM", name="Priya")
s = log.summary(t0 + timedelta(seconds=95))
assert s["caller"] == "********3210" and s["seconds"] == 95 and s["outcome"] == "booked", s
assert s["languages"] == ["en", "te"] and s["caller_turns"] == 1 and s["booking"]["slot"] == "4:00 PM", s
assert (s["replies"], s["reply_ms_p50"], s["reply_ms_p95"], s["reply_ms_max"]) == (4, 900, 2400, 2400), s
note = log.owner_note("Glow Studio", t0 + timedelta(seconds=95))
assert note.startswith("Booked on a call · Glow Studio") and "9876543210" not in note and "slot: 4:00 PM" in note, note
row = log.row(t0 + timedelta(seconds=95))
assert row["caller"] == "919876543210" and row["caller_masked"] == "********3210" and len(row["transcript"]) == 3
print("  ✓ call record: masked number, reply-time median and 95th, booking, owner note without the number")

assert C.mask("12") == "hidden" and C.mask("") == "hidden" and C.percentile([], 50) is None
assert C.percentile([5], 95) == 5 and C.percentile([1, 2, 3, 4], 50) == 2
cb = C.CallLog("c-1", "919000000001")
cb.say("caller", "Manishitho matladali")
cb.event("callback", reason="wants a person")
assert cb.outcome() == "callback" and "Why: wants a person" in cb.owner_note("Glow") and "Manishitho" in cb.owner_note("Glow")
assert C.CallLog("c", "").outcome() == "info"
bad = C.CallLog("c", "1")
bad.event("failed", reason="voice service error")
bad.event("callback", reason="x")
assert bad.outcome() == "callback", "a callback that was taken beats a fault"
ctx = [{"role": "system", "content": "rules"}, {"role": "assistant", "content": "Hello"}, {"role": "user", "content": " Hi "},
       {"role": "assistant", "content": None, "tool_calls": [{}]}, {"role": "tool", "content": "{}"},
       {"role": "user", "content": [{"type": "text", "text": "parts"}]}]
assert C.lines_from_context(ctx) == [("agent", "Hello"), ("caller", "Hi"), ("caller", "parts")]
big = C.CallLog("c", "9999999999")
for i in range(300):
    big.say("caller", "x" * 900)
assert len(big.lines) == C.MAX_LINES and len(big.lines[0][1]) == C.MAX_CHARS
print("  ✓ call record: outcomes, transcript from the model's context, caps on long calls")

# ---- handover: reaching a person
for text in ["I want to talk to a real person", "Manishitho matladali", "insaan se baat karni hai", "owner garu unnara",
             "call me back please", "మనిషితో మాట్లాడాలి", "मुझे इंसान से बात करनी है", "can I speak to the manager"]:
    assert H.wants_human(text), text
for text in ["hair spa kavali", "what is the price", "repu 4 ki", "", None, "personal training fee"]:
    assert not H.wants_human(text), text
print("  ✓ asks for a person in five ways of speaking; ordinary questions do not trigger it")

assert H.phone("+91 98765-43210") == "919876543210" and H.phone("12345") is None and H.phone(None) is None
assert H.plan({"transfer_number": "+919876543210"}, "te")["action"] == "transfer"
p = H.plan({}, "hi")
assert p["action"] == "callback" and p["to"] is None and "टीम" in p["say"]
assert H.plan({"transfer_number": "98765"}, "xx")["action"] == "callback", "a bad number never becomes a transfer"
assert H.plan({"transfer_number": "9876543210"}, "en", "fault")["say"].startswith("Sorry")
fo = H.Failover()
assert fo.fault() is False and fo.fault() is True and fo.total == 2
fo.ok()
assert fo.faults == 0 and fo.fault() is False
xml = H.dial_xml("+91 98765 43210", 'One <moment> & "wait"', "914012345678")
assert "<Number>919876543210</Number>" in xml and "&lt;moment&gt; &amp;" in xml and 'callerId="914012345678"' in xml, xml
for bad_no in ["123", "", "abc"]:
    try:
        H.dial_xml(bad_no)
        raise AssertionError(f"dialled {bad_no!r}")
    except ValueError:
        pass
assert H.dial_xml('9876543210"><Hangup/>').count("<") == 7, "only digits of a number ever reach the XML"
assert "<Hangup/>" in H.fallback_xml({}) and "<Number>919876543210</Number>" in H.fallback_xml({"transfer_number": "919876543210"})
url, body = H.transfer_request("MAXXXX", "abc-123", "voice.example.com", "c-1", "k3y")
sig = H.sign("k3y", "c-1", "abc-123")
assert url.endswith("/Account/MAXXXX/Call/abc-123/"), url
assert body["aleg_url"] == f"https://voice.example.com/plivo/transfer?client=c-1&call=abc-123&why=asked&sig={sig}", body
assert H.signed_ok("k3y", "c-1", "abc-123", sig) and not H.signed_ok("k3y", "c-2", "abc-123", sig)
assert not H.signed_ok("", "c-1", "abc-123", sig) and not H.signed_ok("k3y", "c-1", "abc-123", "") and not H.signed_ok("other", "c-1", "abc-123", sig)
for args in [("MA/..", "a", "h.com", "c", "k"), ("MA", "a b", "h.com", "c", "k"), ("MA", "a", "h.com/x?", "c", "k"),
             ("MA", "a", "h.com", "c&x=1", "k"), ("MA", "a", "h.com", "c", "")]:
    try:
        H.transfer_request(*args)
        raise AssertionError(f"accepted {args}")
    except ValueError:
        pass
print("  ✓ hand-over: plan per business, two faults in a row, safe phone XML, transfer request refuses odd input")
# ---- bookguard: found by the 20 test calls, a model sent bookings with no name, before a yes, and twice
from datetime import datetime as _dt
import bookguard as B
import langfollow as _L
g = B.BookGuard(_dt(2026, 12, 28, 10, 0))
ok = {"service": "Hair spa", "date": "2026-12-29", "slot": "4:00 PM", "name": "Priya"}
for bad in ("", "Unknown", "[unknown]", "User", "[name]", "Andi", "garu", " n/a ", "Customer"):
    assert g.check({**ok, "name": bad}, "Yes, book it")["why"] == "no name yet", bad
for good in ("Priya", "లక్ష్మి", "राहुल", "Kiran Rao", "Andi Reddy", "Ji-woo"):
    assert B.real_name(good), good
assert g.check(ok, "Tomorrow at four")["why"] == "the caller has not said yes"
assert g.check({**ok, "date": "next week"}, "yes")["why"] == "date not understood"
assert g.check({**ok, "date": "2026-12-27"}, "yes")["why"] == "date out of range" and g.check({**ok, "date": "2027-06-01"}, "yes")["why"] == "date out of range"
for yes in ("Yes, please book it.", "అవును, బుక్ చేయండి.", "हाँ, बुक कर दीजिए।", "Haan, book kar dijiye.", "Avunu andi, book cheyyandi.", "Okay, seven in the evening then.", "ok", "Sare"):
    assert B.said_yes(yes), yes
for no in ("Tomorrow.", "My name is Priya.", "రేపు సాయంత్రం ఆరు గంటలకు వస్తాను.", "Monthly fee entha andi, cheppandi?", "What time do you close today?", ""):
    assert not B.said_yes(no), no
assert g.check(ok, "Yes, please book it.") is None
g.record(ok, {"status": "booked", "confirmation": "x"})
again = g.check({**ok, "name": "priya "}, "thanks")
assert again["status"] == "booked" and "already booked" in again["note"].lower(), "the same booking again is answered, not booked twice"
g.record(ok, {"status": "slot_taken"})
assert len(g.done) == 1 and [x["why"] for x in g.stopped].count("no name yet") == 9
assert g.check({"goal": "Weight loss", "date": "2026-12-29", "slot": "6:00 AM", "name": "Sandeep"}, "Haan") is None, "a different booking is its own booking"
assert B.last_caller([{"role": "system", "content": "s"}, {"role": "user", "content": "one"}, {"role": "assistant", "content": "a"},
                      {"role": "user", "content": [{"type": "text", "text": "yes"}, {"type": "text", "text": "please"}]}]) == "yes please"
assert B.last_caller([]) == "" and B.last_caller(None) == ""
offered = B.BookGuard(_dt(2026, 12, 28, 10, 0), {"service": ["Hair spa", "Haircut (men)"], "slot": ["11:00 AM", "1:00 PM", "4:00 PM", "7:00 PM"]})
loose = {"service": "hair  spa", "date": "2026-12-29", "slot": "4 pm", "name": "Priya"}
assert offered.check(loose, "yes") is None and loose["slot"] == "4:00 PM" and loose["service"] == "Hair spa", "what the model meant is put in the offered form"
assert offered.check({**loose, "slot": "12:00 PM"}, "yes")["why"] == "slot not offered" and offered.check({**loose, "service": "Tattoo removal"}, "yes")["why"] == "service not offered"
assert B.canon("7.00 p.m.", ["7:00 PM"]) == "7:00 PM" and B.canon("7:30 PM", ["7:00 PM"]) is None and B.canon("", ["7:00 PM"]) is None
assert set(_L.HINT) == {"te", "hi", "en"} and "Telugu script" in _L.HINT["te"] and "Devanagari" in _L.HINT["hi"]
print("  ✓ booking guard: no name, no yes, bad date, a time not offered and a repeat are all held back; a yes in three languages goes through")
print("voice call parts tests passed")
