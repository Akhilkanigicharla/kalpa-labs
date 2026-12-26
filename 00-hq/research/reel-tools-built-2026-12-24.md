# The six reels of 23 and 24 Dec 2026: where each tool went

Akhil, 24 Dec: use them wherever they add value. Each source was read at its own repo or help page on 24 Dec 2026.

| Tool | Licence | Where it is used now | Tested by |
|---|---|---|---|
| Form checklist (Instagram reel) | idea only | `design/FORM-CHECKS.md` and every customer form (A610, PR 258) | form_check, browser tests in CI |
| Vincentwei1021/video-shotcraft | Apache-2.0 | marker underline, scan and focus, card stack in `01-botbhai/botbhai/social/shots.py` (A612) | test_hfvideo, rendered samples |
| iart-ai/motion-skills | MIT | pacing rules in the product video; steady digits in `design/motion.js` (A612, A614) | same, and test_motion |
| greensock/gsap-skills | MIT | the `layout-motion` row of `design/polishcheck.mjs` (A614, PR 264). The library itself is not loaded: our pages need none of it | polishcheck.test |
| msitarzewski/agency-agents | MIT | six roles we did not have (A613) | test_team, agent trial |
| MetaTrader 5's own AI connection | part of MT5 | not switched on; findings below for the gold bot | read only |
| humanizer, grill-me, impeccable | MIT, MIT, Apache-2.0 | already in use | their own checks |

## Left out after a second look

- **context-mode:** the free agents run through our own runner, which has no plugin hooks, and `agents/context_read.py` already trims their files. Its Elastic licence also bars offering it inside anything we host.
- **claude-mem:** needs a paid model key to summarise; the brain on our server already keeps memory.
- **claude-video-vision:** our `video-watch` does the same frame reading for free.
- **rea:** built to copy other companies' apps.
- **Remotion skills:** Remotion needs a paid licence above 3 people; we render with HyperFrames, which is free.
- **ElevenLabs:** the free plan gives no commercial licence; `social/sfx.py` makes our sounds.

## MetaTrader 5: can an AI read it without trading?

Yes, but not from the bot's own terminal.

1. **Trading switch:** Tools > Options > AI Assistant has Trading = Disabled. In RoboForex's test, order commands sent through the connection were then refused. The order tools stay listed, so the switch is the control, not the tool list.
2. **The gap:** the connection can still start a script or an Expert Advisor, and that program could trade when Algo Trading is on. Our bot needs Algo Trading on. So its terminal must never have the connection.
3. **Safe shape, if ever wanted:** a second terminal, signed in to the demo with the investor password (MetaTrader's help calls it "read-only access to the account"), Algo Trading off, Trading Disabled, shell operations off, web off. Akhil would enter that password himself.
4. **What it would add today:** little. `gold-demo-daily.yml` already copies the bot's own log every day without touching MT5, and the gold thread lists every demo trade from it.

**Advice for the gold bot:** leave it off. Turn to it only if someone needs live chart or tester data that the log does not have, and then only as in point 3.

Sources (24 Dec 2026): metatrader5.com/en/terminal/help/startworking/settings, mql5.com/en/articles/23708, roboforex.com/blog/education/mt5-mcp, roboxpert.ai/en/guides/mt5-mcp-server.
