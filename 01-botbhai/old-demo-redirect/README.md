# Old BotBhai demo site: redirect (not deployed)

Replacement for the old public demo at kalpa-botbhai.netlify.app (Netlify site `kalpa-botbhai`), which still shows the dark
demo, sells a WhatsApp bot before WhatsApp is live, and names internal tools. Every path answers with a 301 to
https://kalpalabs.dpdns.org/botbhai/ (`_redirects`, forced with `!`); `index.html` is a white fallback page with a link, for
any host that ignores `_redirects`.

**Needs Akhil's yes to deploy.** Deploy this folder as it is (no build step) to the `kalpa-botbhai` site only. It replaces
everything on that site, including the old `widget.js` and chat functions; no business uses them yet (00-hq/status/worlds.json),
so check that is still true first. Roll back by publishing the previous deploy (00-hq/launch/ROLLBACK.md section 2).
