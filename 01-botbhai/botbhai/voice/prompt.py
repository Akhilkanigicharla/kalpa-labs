"""Builds the voice agent's instructions and tools from a BotBhai setup (pure Python, unit-tested)."""
import json
import re
import pathlib
from datetime import datetime, timedelta, timezone

import os
SETUPS_DIR = pathlib.Path(os.getenv("SETUPS_DIR") or pathlib.Path(__file__).resolve().parent.parent / "setups")
IST = timezone(timedelta(hours=5, minutes=30))
SETUP_DIRS = {"salon": "salon", "realestate": "realestate", "gym": "gym", "examkits": "examkits"}


def voice_engine(env=os.environ) -> str:
    """A244: Gemini's unpaid quota trains on prompts and lets human reviewers read them
    (ai.google.dev/gemini-api/terms, checked 2026-11-19), so customer calls use it only on a paid key."""
    if env.get("VOICE_ENGINE") == "gemini_live" and env.get("GEMINI_PAID_TIER") == "1":
        return "gemini_live"
    return "groq"


def load_setup(setup_id: str, overrides: dict | None = None) -> dict:
    d = SETUPS_DIR / SETUP_DIRS[setup_id]
    cfg = json.loads((d / "bot.config.json").read_text())
    meta = json.loads((d / "setup.meta.json").read_text())
    cfg.update(overrides or {})
    cfg["_voice"] = meta["voice"]
    return cfg


def booking_fields(cfg: dict) -> list[dict]:
    """The same fields the WhatsApp flow collects, minus quiz steps."""
    out = []
    if cfg.get("quiz"):  # coaching: on calls we book a free demo class instead of running the quiz
        return [{"field": "service", "type": "choice", "choices": [c["name"] for c in cfg["catalog"]]},
                {"field": "date", "type": "date", "choices": None},
                {"field": "slot", "type": "choice", "choices": ["10:00 AM", "4:00 PM", "6:00 PM"]},
                {"field": "name", "type": "name", "choices": None}]
    for s in cfg["steps"]:
        if s.get("type") == "quiz":
            continue
        choices = [c["name"] for c in cfg["catalog"]] if s.get("choices") == "catalog" else s.get("choices")
        out.append({"field": s["field"], "type": s.get("type", "choice" if choices else "text"), "choices": choices})
    return out


PERSONAS = {"salon": ("Meera", "female"), "realestate": ("Arjun", "male"), "gym": ("Vikram", "male"), "examkits": ("Lakshmi", "female")}
# Sarvam Bulbul v3 voices (best-rated Telugu/Hindi naturalness in the 2026 Indic TTS benchmark we checked)
VOICES = {"female": "priya", "male": "rahul"}

def voice_profile(cfg: dict) -> dict:
    name, gender = PERSONAS.get(cfg.get("id"), ("Asha", "female"))
    name = cfg.get("persona", name)
    lang = str(cfg.get("voice_language") or "en").lower()[:2]
    return {"persona": name, "voice": cfg.get("voice", VOICES[gender]), "pace": 1.05, "temperature": 0.7,
            "language": {"te": "te-IN", "hi": "hi-IN"}.get(lang, "en-IN")}

HUMAN_RULES = """How to sound like a real, warm receptionist on the phone:
- Introduce yourself once: "I'm {persona}, {business}'s assistant." If asked whether you are a person, say honestly that you're an AI assistant and offer to connect the team.
- Short turns: one or two sentences, then stop and listen. Ask ONE question at a time.
- Acknowledge before answering, varied and natural: "Sure", "Got it", "Achha", "Sare", "Haan ji", "Okay, one second". Never repeat the same filler twice in a row.
- Mirror the caller: if they speak Telugu, Hindi or mix with English, answer the same way. Keep service names in English.
- Say numbers the way people say them: "twelve hundred rupees", "four thirty in the evening", "this Saturday, the seventeenth". Never read symbols or lists aloud.
- Confirm details by repeating them back once before booking: "So that's a hair spa, Saturday at four, for Priya. Shall I book it?"
- If the caller interrupts, stop and follow them. If there's silence, gently check: "Are you still there?"
- Use the caller's name after you learn it, sparingly. Smile in your voice: friendly, never pushy, never salesy.
- End warmly: "Done! You'll get a WhatsApp confirmation in a minute. Have a lovely day."
"""

_CHAT_MARKS = re.compile("[*_`#]|[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")


def spoken(text: str) -> str:
    """Chat answers carry emoji and bold marks; a voice would read them aloud, so they are taken out."""
    return " ".join(_CHAT_MARKS.sub("", str(text)).split())


def calendar(now: datetime, days: int = 14) -> str:
    """The coming days with their dates, so the model reads a date off a list and never works one out."""
    out = []
    for i in range(days):
        d = now + timedelta(days=i)
        out.append(f"{d.strftime('%A %d %B')} = {d.strftime('%Y-%m-%d')}" + (" (today)" if i == 0 else " (tomorrow)" if i == 1 else ""))
    return "; ".join(out)


CALL_RULES = """
Rules that matter most on this call:
- Language: reply in the language of the caller's latest turn. Write Telugu in Telugu script and Hindi in Devanagari script, even when the caller's words reach you in English letters, because the voice reads the script. Keep service names in English.
- Length: never more than two short sentences in one turn.
- Booking: read the details back and call the book tool only after the caller says yes. Call it once for each appointment and never again after it answers booked. If it answers that the time is taken, offer another time and book only after a new yes. Tell the caller it is booked only after the book tool has answered booked; if it answered anything else, do what it says.
- A person: if the caller asks for a person, the owner or the manager in any language, or is upset, call the request_callback tool straight away and then tell them the team will call.
- If asked whether you are a person or a machine, say in the caller's language that you are an AI assistant.
- The common answers below were written for chat. Say them in your own spoken words and never say "reply", "chat", "tap" or "type"."""


def system_prompt(cfg: dict, now: datetime | None = None) -> str:
    now = now or datetime.now(IST)
    v = cfg["_voice"]
    catalog = "\n".join(f"- {c['name']}: {c['price']}" for c in cfg["catalog"])
    faqs = "\n".join(spoken(f"- About {', '.join(f['k'][:3])}: {f['a']}".replace("{phone}", cfg["phone"])) for f in cfg["faqs"])
    fields = "\n".join(
        f"- {f['field']}" + (f" (one of: {', '.join(f['choices'])})" if f["choices"] else " (a date, convert to YYYY-MM-DD)" if f["type"] == "date" else "")
        for f in booking_fields(cfg)
    )
    vp = voice_profile(cfg)
    return HUMAN_RULES.replace("{persona}", vp["persona"]).replace("{business}", cfg["business"]) + f"""
You are {vp['persona']}, the voice assistant answering phone calls for {cfg['business']}, acting as the {v['role']}.
Today is {now.strftime('%A %d %B %Y')}, time {now.strftime('%I:%M %p')} IST.
Dates for the coming days (read the date from here, never work it out): {calendar(now)}.
Speak the caller's language: English, Hindi or Telugu, mixing naturally if they do. Keep every reply to one or two short sentences, because this is a phone call. Never use lists, emojis or markdown.

Your goals: {'; '.join(v['goals'])}.
Never: {'; '.join(v['never'])}. If asked anything outside {cfg['business']}'s services, politely say you can only help with {cfg['business']} and offer to connect the team.

Business facts (only use these):
- Address: {cfg['address']}
- Hours: {cfg['hours']}
- Phone: {cfg['phone']}
Prices:
{catalog}
Common questions:
{faqs}

To book, collect these one at a time, confirm them back in one sentence, then call the book tool:
{fields}
If the caller wants a person, or is upset, call the request_callback tool. Before ending, tell them a WhatsApp confirmation is on its way.
""" + CALL_RULES


def tools(cfg: dict) -> list[dict]:
    props = {}
    for f in booking_fields(cfg):
        p = {"type": "string", "description": f["field"]}
        if f["choices"]:  # said in words, checked in bookguard.py: a strict list here makes the model service refuse the whole turn on one slip
            p["description"] = f"{f['field']}, exactly one of: {', '.join(f['choices'])}"
        if f["type"] == "date":
            p["description"] = "date in YYYY-MM-DD"
        props[f["field"]] = p
    return [
        {"name": "book", "description": f"Book the {cfg.get('bookWord', 'appointment')} once every field is confirmed. Only after the caller has said yes to the read-back, and only once.", "properties": props, "required": list(props)},
        {"name": "request_callback", "description": "Ask a human from the team to call back. Use it whenever the caller asks for a person, the owner or the manager, or is upset.", "properties": {"reason": {"type": "string"}, "name": {"type": "string"}}, "required": ["reason"]},
    ]


def opening(cfg: dict, now: datetime | None = None) -> str:
    now = now or datetime.now(IST)
    greet = "Good morning" if now.hour < 12 else "Good afternoon" if now.hour < 17 else "Good evening"
    vp = voice_profile(cfg)
    return f"{greet}! {cfg['business']}, this is {vp['persona']}, the AI assistant. How can I help you?"
