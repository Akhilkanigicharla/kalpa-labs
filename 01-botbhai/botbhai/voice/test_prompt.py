# Run: python voice/test_prompt.py  (no network, no API keys)
from datetime import datetime
import prompt as P
for s in ["salon", "realestate", "gym", "examkits"]:
    cfg = P.load_setup(s)
    sp = P.system_prompt(cfg, datetime(2026, 10, 12, 10, 0, tzinfo=P.IST))
    assert cfg["business"] in sp and "Monday 12 October 2026" in sp and "Never:" in sp, s
    for c in cfg["catalog"]:
        assert c["price"] in sp, (s, c)
    t = P.tools(cfg)[0]
    assert "date" in t["properties"] and t["properties"]["date"]["description"] == "date in YYYY-MM-DD", s
    print(f"  ✓ {s}: prompt {len(sp)} chars, book fields {list(t['properties'])}")
cfg = P.load_setup("salon")
vp = P.voice_profile(cfg); assert vp["persona"] == "Meera" and vp["voice"] == "priya"
sp = P.system_prompt(cfg); assert "I'm Meera, Glow Studio Unisex Salon's assistant" in sp and "twelve hundred rupees" in sp
assert P.opening(cfg, datetime(2026, 10, 12, 19, 0, tzinfo=P.IST)).startswith("Good evening! Glow Studio Unisex Salon, this is Meera")
assert P.voice_profile(P.load_setup("realestate"))["voice"] == "rahul"
print("  ✓ personas, human speaking rules, time-aware opening")
assert P.voice_engine({"VOICE_ENGINE": "gemini_live"}) == "groq", "free Gemini trains on calls: never for customers"
assert P.voice_engine({"VOICE_ENGINE": "gemini_live", "GEMINI_PAID_TIER": "1"}) == "gemini_live"
assert P.voice_engine({}) == "groq" and P.voice_engine({"GEMINI_PAID_TIER": "1"}) == "groq"
print("  ✓ A244: Gemini Live only on a paid key (free tier trains on prompts)")
# Found by the first run of the 20 test calls (31 Dec 2026): wrong Saturday across the new year, chat marks in a spoken answer,
# the booking sent twice, English replies to Telugu and Hindi callers. The instructions now carry a rule for each.
import re
year_end = datetime(2026, 12, 28, 10, 0, tzinfo=P.IST)
cal = P.calendar(year_end)
assert cal.startswith("Monday 28 December = 2026-12-28 (today); Tuesday 29 December = 2026-12-29 (tomorrow)") and "Saturday 02 January = 2027-01-02" in cal and cal.count("=") == 14
assert P.spoken("🎉 This week: *Hair spa + haircut ₹1,299* (save ₹150)") == "This week: Hair spa + haircut ₹1,299 (save ₹150)"
for s in ["salon", "realestate", "gym", "examkits"]:
    cfg = P.load_setup(s)
    sp = P.system_prompt(cfg, year_end)
    assert "Saturday 02 January = 2027-01-02" in sp and not re.search("[*\U0001F300-\U0001FAFF]", sp), s
    assert "only after the caller says yes" in sp and "Telugu in Telugu script" in sp and "never more than two short sentences" in sp, s
    book, person = P.tools(cfg)
    assert "only once" in book["description"] and "owner" in person["description"], s
print("  ✓ date list across the new year, no chat marks, rules for language, length, one booking and asking for a person")
print("voice prompt tests passed")
