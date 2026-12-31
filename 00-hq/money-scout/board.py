#!/usr/bin/env python3
"""Money scout board (A583): one white, self-contained page from 00-hq/status/money-scout.json.

The scout job writes it after every run (00-hq/money-scout/board.html). No scripts, no outside files: every value is
escaped, links are shown only when they are http(s) and opened by code (ok=True), the layout works at 390 px and the
tap feedback respects reduced motion. Run: python3 00-hq/money-scout/board.py [dashboard.json] [out.html]"""
import html, json, os, sys
from urllib.parse import urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "status", "money-scout.json")
OUT = os.path.join(HERE, "board.html")
STAGES = [("new", "New"), ("watch", "Watching"), ("planned", "Agents planning"), ("building", "Building"),
          ("launched", "Live"), ("won", "Won"), ("lost", "Lost"), ("skipped", "Skipped"), ("blocked", "Blocked")]
CSS = """*{box-sizing:border-box}body{margin:0;font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;color:#17211b;background:#fff}
main{max-width:1100px;margin:0 auto;padding:16px}h1{font-size:22px;margin:4px 0}h2{font-size:17px;margin:24px 0 8px}
.k{color:#5b6b61;font-size:13px}.funnel{display:grid;grid-template-columns:repeat(auto-fill,minmax(110px,1fr));gap:8px}
.f{border:1px solid #dfe7e1;border-radius:14px;padding:10px 12px;background:#f7faf8}.f b{display:block;font-size:22px}
.cards{display:grid;grid-template-columns:repeat(auto-fill,minmax(min(100%,320px),1fr));gap:12px}
.c{border:1px solid #dfe7e1;border-radius:16px;padding:14px;background:#fff;transition:transform .12s,box-shadow .12s;min-width:0}
.c:active{transform:scale(.985);box-shadow:0 0 0 3px #4a7c5933}.top{display:flex;justify-content:space-between;gap:8px;align-items:flex-start}
.c h3{font-size:16px;margin:0;overflow-wrap:anywhere}.s{font-weight:700;font-size:20px;color:#2f6b45;min-width:44px;text-align:right}
.tag{display:inline-block;border-radius:99px;padding:2px 10px;font-size:12px;background:#eef4f0;margin:6px 6px 0 0}
.tag.blocked{background:#fbecec;color:#8a2323}.tag.planned,.tag.building{background:#fff4df;color:#7a5200}.tag.won{background:#e6f5ea;color:#1d6b35}
.q{margin:8px 0 0;padding:8px 10px;border-left:3px solid #4a7c59;background:#f7faf8;font-size:13px;overflow-wrap:anywhere}
ul{margin:8px 0 0;padding-left:18px;font-size:13px}li{overflow-wrap:anywhere}a{color:#235c3a;min-height:44px}
.why{font-size:13px;color:#8a2323;margin:6px 0 0}.empty{padding:24px;border:1px dashed #cfdad2;border-radius:14px;text-align:center;color:#5b6b61}
@media (prefers-reduced-motion:reduce){.c{transition:none}.c:active{transform:none}}"""


def esc(x):
    return html.escape(str(x if x is not None else ""), quote=True)


def safe(url):
    p = urlparse(str(url or ""))
    return p.scheme in ("http", "https") and bool(p.netloc)


def card(i):
    stage = i.get("stage", "new")
    out = [f'<article class="c"><div class="top"><h3>{esc(i.get("concept") or i.get("id"))}</h3><span class="s">{esc(i.get("score", 0))}</span></div>',
           f'<span class="tag {esc(stage)}">{esc(dict(STAGES).get(stage, stage))}</span><span class="tag">{esc(i.get("world") or "hq")}</span>'
           f'<span class="tag">{esc(i.get("id"))}</span>']
    if i.get("who_pays"):
        out.append(f'<p class="k">Who pays: {esc(i["who_pays"])}</p>')
    if i.get("money_quote"):
        out.append(f'<p class="q">Quoted from the source: “{esc(i["money_quote"])}”</p>')
    if i.get("blocked_why"):
        out.append(f'<p class="why">{esc(i["blocked_why"])}</p>')
    if i.get("licence_note"):
        out.append(f'<p class="k">{esc(i["licence_note"])}</p>')
    links = [s for s in i.get("sources", []) if s.get("ok") and safe(s.get("url"))][:4]
    if links:
        out.append("<ul>" + "".join(f'<li><a href="{esc(s["url"])}" rel="noopener noreferrer" target="_blank">{esc(s.get("source"))}: '
                                    f'{esc((s.get("title") or s["url"])[:90])}</a></li>' for s in links) + "</ul>")
    return "".join(out) + "</article>"


def render(d):
    f = d.get("funnel", {})
    ideas = d.get("ideas", [])
    funnel = "".join(f'<div class="f"><b>{esc(f.get(k, 0))}</b><span class="k">{esc(label)}</span></div>' for k, label in STAGES)
    live = [i for i in ideas if i.get("stage") not in ("blocked", "skipped")][:30]
    blocked = [i for i in ideas if i.get("stage") == "blocked"][:10]
    body = "".join(card(i) for i in live) or '<p class="empty">No ideas yet. The scout reads its sources every 30 minutes.</p>'
    side = "".join(card(i) for i in blocked)
    notes = "".join(f"<li>{esc(n)}</li>" for n in d.get("notes", [])[:10])
    return ("<!doctype html><html lang=\"en\"><head><meta charset=\"utf-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1\">"
            "<meta name=\"robots\" content=\"noindex\"><title>Money scout · Kalpa Labs</title>"
            f"<style>{CSS}</style></head><body><main><p class=\"k\">Kalpa Labs · private</p><h1>Money scout</h1>"
            f"<p class=\"k\">Updated {esc((d.get('at') or '')[:16].replace('T', ' '))} UTC. Ideas come from public sources; every link was opened by code, "
            "and money figures are quoted word for word from the source.</p>"
            f"<h2>Funnel</h2><div class=\"funnel\">{funnel}</div><h2>Best ideas now</h2><div class=\"cards\">{body}</div>"
            + (f"<h2>Blocked by Kalpa rules</h2><div class=\"cards\">{side}</div>" if side else "")
            + (f"<h2>Sources that did not answer</h2><ul>{notes}</ul>" if notes else "")
            + "</main></body></html>\n")


def main(src=SRC, out=OUT):
    page = render(json.load(open(src, encoding="utf-8")))
    open(out, "w", encoding="utf-8").write(page)
    return out


if __name__ == "__main__":
    print(main(*sys.argv[1:3]))
