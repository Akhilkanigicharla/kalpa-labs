# 📣 Kalpa marketing team (every world)

**Since 13 Dec 2026 the agents post to Kalpa's own brand accounts and Akhil only taps Post or Skip in Telegram: see `autopilot/` (README + SETUP).** Products are promoted only after they pass the production-grade check.

The BotBhai Social Team engine (`01-botbhai/botbhai/social/`), run for Kalpa Labs itself and every world, in the Kalpa design system.

| World | Profile | Colour | Notes |
|---|---|---|---|
| HQ · Kalpa Labs | `brands/hq.json` | --l0 | Build-in-public posts |
| b1 · BotBhai | `brands/b1.json` | --l1 | Selling BotBhai to salon owners (client posts use `setups/`) |
| b2 · JobCard | `brands/b2.json` | --l1 | Waitlist until the 2027 AC season |
| b3 · Kits | `brands/b3.json` | --l2 | GATE + tax/SIP kits |
| b4 · Tab Lifeboat | `brands/b4.json` | --l3 | English only |
| b5 · Deals & Tools | `brands/b5.json` | --l4 | Affiliate: every post gets #ad + disclosure (ASCI) |
| b6 · Ledger Peaks | `brands/b6.json` | --l5 | No "compliant/certified/save X%" claims |
| b7 · Trading Lab | `brands/b7.json` | --l7 | **Switched off**: paper-only research, SEBI finfluencer risk |

```bash
python3 00-hq/marketing/run.py --world all --weeks 4 --out out/marketing   # plan, captions, images, approval message per world
python3 00-hq/marketing/run.py --world b6 --out out/marketing --reply "ok"  # Akhil approves
python3 00-hq/marketing/test_marketing.py                                  # tests (also in test-all.sh)
```

Every post stays **held** until: the real product link replaces `[add link]` in the profile, real screenshots/photos/reviews are added where asked, and Akhil says OK. Publishing uses the same official Meta API publisher (dry run by default); accounts and tokens are Akhil's to create and hold.

Fonts: `00-hq/design/fonts/` (Rozha One, Anek Latin, Anek Telugu; OFL, from @fontsource 5.3.0).

## Marketing department pipeline (A129)

`pipeline.py`: brief → plan (Planner) → research (Scout) → write (Kavi) → edit (Lens) → **held for Akhil**. Each step is a fresh free-model call (the agents' Groq/Gemini/OpenRouter/Cloudflare list) that sees only its skill files and the previous step's output. Lens scores every draft with the 10-point rubric in `skills/brand-voice.md`; below 8/10 the writer rewrites only the failed checks (3 rounds max), then it goes to Akhil as "needs a human". Nothing is posted by the pipeline.

Skills (`skills/`): brand-voice (rubric), copywriting, social-post, outreach, seo-audit. Pattern from MIT `obra/superpowers` (vendored).

```bash
python3 00-hq/marketing/pipeline.py --world hq --score 00-hq/marketing/samples/hq-1.md   # 10/10
python3 00-hq/marketing/pipeline.py --world b1 --brief "Reminders that cut no-shows" --out out/marketing/pipeline
python3 00-hq/marketing/test_pipeline.py
```
