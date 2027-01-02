# BotBhai voice

Two kinds of voice live here.

| Kind | Used for | Engine | Cost |
|---|---|---|---|
| Live calls | Phone receptionist (`agent.py`, Pipecat) | Sarvam STT + streaming TTS | Paid per minute, Pro plan only |
| Recorded voice | Reel voice-overs, course narration, WhatsApp voice notes | `recorded_tts.py`: ai4bharat Indic Parler-TTS (default) or Sarvam (optional) | ₹0 on a CPU (GitHub Actions) |

## Recorded voice (A56)

- Model: [`ai4bharat/indic-parler-tts`](https://huggingface.co/ai4bharat/indic-parler-tts), Apache-2.0, 0.9B parameters. The download is gated: accept the terms on Hugging Face and use a READ token (`HF_TOKEN`). Library: [`huggingface/parler-tts`](https://github.com/huggingface/parler-tts), Apache-2.0, pinned to a commit in `requirements-parler.txt`. Both checked 2026-10-20.
- Voices (from the model card speaker table): Telugu Lalitha (female) and Prakash (male), with Kiran also available; English Mary and Thoma; Hindi Divya and Rohit.
- Switch: `RECORDED_TTS=parler` (default) or `RECORDED_TTS=sarvam` (paid, needs `SARVAM_API_KEY`). The voice server Docker image sets `sarvam` because it has no torch. Free voice notes there need `requirements-parler.txt` installed and a test.
- Text file: one clip per line, `id | lang | speaker | text`, with at most 480 characters. See `samples.txt`.
- Samples: run the manual workflow **Telugu voice samples** (`.github/workflows/telugu-voice.yml`). It renders the 4 lines in `samples.txt` on a CPU and uploads `telugu-voice-samples` (WAV files, kept 14 days). Rendering on a CPU is slow (minutes per clip). That is fine for batch jobs but not for live calls.
- Tests (stdlib only, no download): `python3 voice/test_recorded_tts.py`. They are part of `tools/test-all.sh`.
- AI voice disclosure: label reels and voice notes as AI-generated where the platform asks (YouTube or Instagram "synthetic content").

## Call record, language follow, hand-over and the 20 test calls (31 Dec 2026)

| File | Job | Tested how |
|---|---|---|
| `langfollow.py` | Follows the caller between Telugu, Hindi and English in the middle of a call (script switches at once, Tenglish, Hinglish and English after two turns) | `test_callparts.py`, standard library only |
| `calllog.py` | The record of one call: who said what, reply time of every turn (median, 95th), outcome, masked number, a short note for the owner | `test_callparts.py` |
| `handover.py` | A caller asks for a person, or the assistant fails twice: put the call through to the owner (Plivo) or take a callback; signed transfer link | `test_callparts.py` |
| `callhooks.py` | Wires those three into Pipecat and `agent.py`: a pipeline stage, Pipecat's own reply-time observer, the `/plivo/transfer` route | `test_callhooks.py`, needs `requirements.txt` |
| `evals/` | The 20 test calls (`calls.json`), the runner (`run_calls.py`), the marker (`score.py`) and three listenable calls (`listen.py`) | `evals/test_evals.py`; the real run is the workflow **Voice test calls** |

What is real and what is a stand-in:

- Real: the agent's instructions and tools, the language model (Groq), Pipecat's own timing and turn-taking parts.
- Stand-in in the 20 test calls: the caller types (no phone line, no speech-to-text, no voice), bookings go to a fake. The time shown is the model's thinking time only.
- Stand-in in the listenable calls: both voices are Google computer voices. The paid Indian voice (Sarvam) and a phone line (Plivo or Exotel) have not been bought or used.
- Not done yet: no call on a real phone line, the Plivo transfer XML is untested on a live line, and transcripts are not stored (that needs a line in the privacy notice first).

## Booking guard (31 Dec 2026)

`bookguard.py` checks every booking in code before it reaches the booking system, because the 20 test calls showed that instructions alone do not stop a model from booking early. It holds back a booking with no real name, with a service or time the business does not offer, with a date in the past or more than 90 days ahead, before the caller has said yes (English, Hindi and Telugu), and the same booking sent again. The model is told why and what to ask. `agent.py`, `webcall.py` and the test runner all use the same guard. Tests: `test_callparts.py` and `evals/test_evals.py`.

On a language switch the call pipeline also adds one line to the model's context naming the caller's language and its script (`langfollow.HINT`), since the voice can only read the right script.

## Web practice call (31 Dec 2026)

`webcall.py` serves one private page (`webcall.html`, `webcall.js`, `webcall-worklet.js`) where the owner can speak to the agent from a phone's browser. It uses the phone agent's instructions, tools, turn-taking, language follow and call record. The sound travels over a web socket instead of a phone line.

- The page opens only with `WEBCALL_KEY` in its link. One call at a time, a few calls per start, a time limit per call. Bookings are practice only and stay in memory.
- Speech engines are free stand-ins: `WEBCALL_ENGINE=live` (Google speech-to-speech) or `trio` (Groq speech-to-text, the phone agent's model, Google's voice). The free Google tier may keep what it hears, so the page says so and this is for the owner's own test, never for customers.
- `evals/selfcall.py` is a robot caller: it speaks a test call with a computer voice down the same web socket, records both sides into one sound file and measures the reply gaps from outside. The workflow **Voice test calls** runs it on the job's own machine; nothing is reachable from outside.
- Tests: `test_webcall.py` (key gate, sound format, a whole call through the echo engine, limits), needs `requirements.txt`.
- Not done yet: the page has not been opened on a real phone. That needs a secure public address, which is the owner's decision.
- Set `transfer_number` in a client's config to put callers through to a person; without it the agent takes a callback. `VOICE_SERVER_KEY` signs the transfer link.
