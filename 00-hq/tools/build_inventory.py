#!/usr/bin/env python3
"""Reel + screenshot inventory spreadsheet (A622, 25 Dec 2026) — "don't miss any", v2.
Every uploaded file, every named repo, every reel and every unfinished item gets its own row with a real
verdict (no row says only "noted"). One .xlsx openable on a phone. Stdlib + openpyxl."""
import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill

OUT = "/mnt/project-files/reels/reel-screenshot-inventory.xlsx"

# ---- 82 uploaded files: file, date, what it shows, tools/repos named, type, verdict ----
SHOTS = [
("21dcb04e","12-10","Razorpay add-server-IPs / live-key whitelist","Razorpay","our-ui","our account setup"),
("d2fc8fd3","12-10","Notepad with a saved credential","(withheld)","secret","SECRET — Sir to delete from uploads"),
("ab7426fd","12-10","Notepad with a saved credential","(withheld)","secret","SECRET — Sir to delete from uploads"),
("ff04686d","12-10","reel: what to put in your CLAUDE.md","CLAUDE.md, Claude Code","reel","practice in use (per-world CLAUDE.md)"),
("56cf2670","12-10","reel: Order Block Terminal","Order Block Terminal (tredye-noti)","reel","trading research only (see repo rows)"),
("b522dc86","12-10","reel: ego-lite browser for AI agents","ego-lite (citrolabs/ego-lite)","reel","see repo rows (evaluate)"),
("86bbd2e2","12-10","reel: 15 System Design concepts","Redis","reel","concepts, not a tool — no"),
("d1723abd","12-10","reel: 20 Claude GitHub repos","20 repos — see Repos sheet","reel","each repo has its own row (Repos sheet)"),
("4555e1bb","12-11","MetaTrader 5 build update (MCP AI tools)","MetaTrader 5, MQL5, MCP","other","trading research note"),
("306d301b","12-11","reel: Four Horsemen repos","gstack, cursor/plugins, mattpocock/skills","reel","each repo has its own row (Repos sheet)"),
("1a0fcc4f","12-12","reel: 14 hacker tries","braxcode.com","reel","covered by AgentShield/pentest gate"),
("9c1f12f9","12-13","Cuelinks My Channels","Cuelinks","our-ui","our account setup"),
("a83fa03a","12-13","Cuelinks My Channels (verified)","Cuelinks","our-ui","our account setup"),
("0b246b7a","12-13","a payment receipt PDF","(withheld)","secret","SECRET — Sir to delete from uploads"),
("4a3272a9","12-13","Gumroad Products","Gumroad","our-ui","our account"),
("58e819fb","12-13","Gumroad product edit","Gumroad","our-ui","our account"),
("f5db90e8","12-13","Cuelinks API v3 optional scopes","Cuelinks","our-ui","our account setup"),
("eee47232","12-13","Cuelinks API v3 recommended scopes","Cuelinks","our-ui","our account setup"),
("d361e96b","12-13","Netlify env-vars list","Netlify","secret","SECRET-adjacent (our config) — keep private"),
("e4189255","12-13","Cuelinks API Keys page","Cuelinks","our-ui","our account setup"),
("c25ee0e4","12-13","Cuelinks My Channels (pending)","Cuelinks","our-ui","our account setup"),
("5e057c1a","12-13","Cuelinks bonus offer","Cuelinks","our-ui","our account"),
("40ef1f2c","12-13","Cuelinks pending-verify modal","Cuelinks","our-ui","our account"),
("2b4df324","12-13","Gumroad editor","Gumroad","our-ui","our account"),
("aef16a22","12-13","Razorpay account/settings","Razorpay","our-ui","our account"),
("a315ce58","12-13","Razorpay business website approved","Razorpay","our-ui","our account"),
("0a514c7b","12-13","Gumroad publish first product","Gumroad","our-ui","our account"),
("ccd5569d","12-13","Razorpay Home (TEST mode)","Razorpay","our-ui","our account"),
("1926c4c5","12-13","Cuelinks API Key Access (MCP)","Cuelinks, Cuelinks MCP","our-ui","our account; Cuelinks MCP noted"),
("1938d5fc","12-17","Razorpay nav menu","Razorpay","our-ui","our account"),
("2b48b633","12-17","Chrome Web Store dev dashboard","Chrome Web Store","our-ui","our account"),
("4da04ab1","12-17","Tab Lifeboat extension popup","Tab Lifeboat","our-ui","our own product UI"),
("4a4d6685","12-17","Razorpay dashboard","Razorpay","our-ui","our account"),
("274d7754","12-17","Razorpay UPI bank-verify modal","Razorpay, UPI","secret","SECRET (payment QR) — our account, keep private"),
("0e66de03","12-17","MetaTrader 5 build update","MetaTrader 5, MCP","other","trading research note"),
("ea4bf11d","12-17","reel: what to put in your CLAUDE.md","CLAUDE.md","reel","dup of ff04686d"),
("640a0bf5","12-17","reel: OpenJarvis repo","OpenJarvis","reel","see repo rows (no)"),
("5136be73","12-17","reel: Four Horsemen repos","gstack, cursor/plugins, mattpocock/skills","reel","see repo rows"),
("845a5a84","12-17","reel: Order Block Terminal","tredye-noti","reel","dup; trading research"),
("189b230f","12-17","reel: 15 .md project docs","CLAUDE.md","list","RUNNING: project-docs gate"),
("0c6fe087","12-17","reel: ego-lite","ego-lite","reel","dup; see repo rows"),
("13d15468","12-17","reel: 14 hacker tries","braxcode.com","reel","dup; AgentShield"),
("766bafc7","12-17","reel: 19 security holes","CAPTCHA, CORS, HTTPS","list","RUNNING: security gates"),
("9ee0e8f4","12-17","reel: Orderblock Strength Levels","none","reel","trading research note"),
("61009a34","12-17","reel: 14 Candlestick Patterns","Bitsoftrade","reel","trading research note"),
("94d72826","12-17","reel: 10 user breaks","none","reel","RUNNING: form/eng checks"),
("a4514a77","12-17","reel: Solo Startup Cheatsheet","n8n, Supabase, Vercel, Stripe, PostHog, Cloudflare","list","tools mostly already used (see note row)"),
("c8621c34","12-17","reel: 17 Design Polish Tips","Claude","list","RUNNING: polishcheck gate"),
("60ca6d91","12-17","reel: 20 Claude GitHub repos","20 repos — see Repos sheet","reel","dup of d1723abd"),
("9a6f3821","12-18","GitHub README: icm-architect","icm-architect","reel","see repo rows (no)"),
("05a40d92","12-18","reel: 10 user breaks","none","reel","dup; form/eng checks"),
("78fe7c9f","12-18","reel: 20 pentest ways","Spotify Engineering","reel","dup; AgentShield/ReDoS"),
("bd19d984","12-19","reel: 20 Trading Mistakes Quants Never Make","quantfinance.ai","reel","trading — see unfinished row"),
("44f31c39","12-19","reel: 20 launch-exposure checks","none","list","RUNNING: launch20 gate"),
("15f01328","12-22","GitHub fine-grained tokens list","GitHub","secret","SECRET-adjacent (token names) — keep private"),
("186a7caa","12-22","Claude app Notion connector perms","Notion","our-ui","our account"),
("8e494076","12-22","Amazon Associates dashboard","Amazon Associates","our-ui","our account"),
("4bc6b2e3","12-22","IG: Fleetbase README","Fleetbase","reel","see repo rows (no)"),
("d9a65e87","12-22","icm-architect README (dup)","icm-architect","reel","dup of 9a6f3821"),
("c6de1282","12-22","20 Trading Mistakes (dup)","quantfinance.ai","reel","dup of bd19d984"),
("c9122bfa","12-22","reel: company-brain repo","Company Brain (supermemory)","reel","BEING BUILT (thread C65a)"),
("f626a11c","12-22","reel: Dossier repo","Dossier","reel","see repo rows (no)"),
("27fa3631","12-22","reel: Awesome LLM Apps","Awesome LLM Apps","reel","see unfinished row (7 ideas)"),
("b95fa4ce","12-22","reel: 20 launch-exposure checks","none","reel","dup of 44f31c39"),
("78adf2d4","12-22","reel: 20 High Craft Transitions","none","reel","see unfinished row (motion kit)"),
("226e69f1","12-22","reel: 20 pentest ways","Braxton Bruzzy","reel","dup; AgentShield"),
("f018d411","12-22","list: 50 Passive Income Ideas Using AI","KDP, Notion, Canva","list","idea list — see note row"),
("006fcae2","12-22","short: 10 tricks to stop Claude limits","Claude","reel","usage tips — quota_share covers some"),
("b95d3d41","12-22","dup of 006fcae2","Claude","reel","duplicate"),
("1b7d350c","12-22","reel: 20 Psychology Principles","none","reel","in marketing-psychology skill (PR 306)"),
("0266a4fb","12-23","error: Telugudeals2027 SSL error","Telegram","error","our error screen"),
("d2df1750","12-23","Google Apps Script editor","Google Apps Script","our-ui","our account"),
("733ccaff","12-23","Amazon Associates edit website list","Amazon Associates","our-ui","our account"),
("429826b1","12-23","Netlify env-vars (names only)","Netlify","secret","SECRET-adjacent (our config) — keep private"),
("c50a5a9b","12-23","Google Apps Script deploy dialog","Google Apps Script","our-ui","our account"),
("8648b965","12-23","reel: 20 Micro-interactions HTML/CSS","learning.atheros.ai","reel","see unfinished row (PR 240)"),
("cb44b7d0","12-23","reel: pbakaus/impeccable","impeccable","reel","RUNNING: slopcheck (our port)"),
("5a61a1c1","12-23","reel: deepseek-harness","DeepSeek","reel","see repo/DeepSeek row"),
("e24f3170","12-23","reel: multi-timeframe trading checklist","none","reel","trading — see unfinished row"),
("2ad8cf27","12-24","reel: 3 free repos (clipping)","yt-dlp, ClipsAI, whisperX","reel","see repo rows"),
("3027bcbe","12-24","reel: Paid vs Free AI Tools chart","DeepSeek, Ideogram, Google Slides, Bardeen…","reel","see repo rows / chart verdict"),
("7b438c58","12-24","reel: VWAP + RVOL trading strategy","VWAP, RVOL","reel","trading research note"),
]

# ---- last night's 10 Facebook reels (24 Dec): id, what it shows, verdict ----
REELS10 = [
("1ET9DtVZCA","Ben Kimball: Top 5 Claude repos for content creators (Claude Eyes, YouTube Agent, Remotion Skills + 2 gated)","Claude Eyes=reel_frames (have); YouTube Agent vendored+wired (PR 306); Remotion=no (licence); rest gated"),
("1Kuc gTQzm","Nick Saraev: jcode free coding agent","jcode (1jehuang/jcode, MIT) — TRIAL on a free model before adopting"),
("157Qjfy7vWA","Nadeem Khan: antialgorithm anti-generic skill","antialgorithm (MIT) — NO (overlaps humanizer/slopcheck; SVG wobble clashes with white theme)"),
("1JaHqaz6F9","SEO / AEO / GEO optimisation","ALREADY COVERED: seo-geo vendored + wired (PR 306); llms.txt in place"),
("1KUN7D5xJE","Brody: The Company Brain / G-Brain","BEING BUILT: our brain modelled on it (thread C65a)"),
("1Pj9112XkB","Brody: G-Brain knowledge-graph (same repo, gated)","same as 1KUN — being built (C65a)"),
("1Cj54897tp","content-creation skills (sent twice)","ALREADY COVERED: marketingskills + humanizer vendored"),
("1Jy6wAEWWN","Vendeo: 4 shader/AI-effect UI libraries (Libraries.dev, Bloom Widgets)","NO: glowing/shader libraries clash with the white-professional rule; Bloom Widgets maybe for the agent dashboard later"),
("1fBuZfmvZ7","content skills (skill names gated)","ALREADY COVERED: marketingskills + humanizer vendored"),
("1AMDxjhk65","a concept reel (tool name not shown)","COULDN'T READ fully (name gated); nothing to pull"),
]

# ---- named repos, one row each: repo, licence, last update, what it is, verdict ----
REPOS = [
("anthropics/claude-code","?","2026-12-24","agentic coding tool in the terminal","ALREADY COVERED: our agents run on Claude Code"),
("anthropics/claude-cookbooks","MIT","2026-12-22","notebooks/recipes","NO: docs, not a tool"),
("anthropics/claude-quickstarts","MIT","2026-12-21","starter projects","NO: starters, not a tool"),
("anthropics/dxt (desktop extensions)","MIT (public)","2026","Claude desktop extension format","NO: not relevant to our server flow"),
("hesreallyhim/awesome-claude-code","list","2026-12-25","link list of resources","NO: a link list"),
("punkpeye/awesome-mcp-servers","MIT","2026-12-23","link list of MCP servers","NO: a link list (browse if we need an MCP)"),
("SuperClaude-Org/SuperClaude_Framework","MIT","2026-12-18","commands/personas for Claude Code","TRIAL: personas/commands could help agents finish jobs"),
("musistudio/claude-code-router","MIT","2026-12-24","route across models (free incl.)","TRIAL: compare to our ROUTES free-model routing"),
("eyaltoledano/claude-task-master","NOASSERTION","2026-12-15","task-management for agents","ALREADY COVERED: open_work.py is our task list"),
("Doriandarko/claude-engineer","? ","2024-12-12","CLI coding agent","NO: stale since 2024, superseded"),
("parruda/claude-swarm","MIT (public)","2026","run many Claude agents as a swarm","ALREADY COVERED: our agent swarm (runner.py)"),
("continuedev/continue","Apache-2.0","2026-12-24","IDE coding agent","NO: IDE extension, not our unattended flow"),
("cline/cline","Apache-2.0","2026-12-23","autonomous coding agent (SDK/IDE/CLI)","NO: overlaps our free builder; IDE-oriented"),
("OpenInterpreter/open-interpreter","AGPL-3.0 (public)","2026","run code from natural language","NO: AGPL + overlaps our builder"),
("Aider-AI/aider","Apache-2.0","2026-05-22","AI pair programming in terminal","NO: overlaps our builder; not unattended"),
("All-Hands-AI/OpenHands (OpenDevin)","MIT (public)","2026","autonomous software agent","NO for now: heavy; overlaps our builder (could evaluate later)"),
("liuyoshio/mcp-compass","MIT","2025-01-07","MCP discovery/recommendation","NO: niche, stale since Jan 2025"),
("anaisbetts/mcp-installer","MIT","2024-11-26","installs MCP servers","NO: stale since 2024"),
("samanhappy/mcphub","Apache-2.0","2026-12-25","self-hosted MCP gateway","EVALUATE: could manage our connectors later; not needed now"),
("Claude Dev Tools","unverified","?","(could not confirm which repo)","NO: unidentified; revisit only if Sir names it"),
("garrytan/gstack","MIT","2026-12-25","review/QA + destructive-command guard for agent code","TRIAL: strengthen our builder/review loop"),
("mattpocock/skills","MIT","2026-12-23","engineering skills for coding agents","USE: vendor-select a few skills into our agents (like craft.py)"),
("cursor/plugins","unverified","?","Cursor IDE plugins","NO: Cursor-specific, not our stack"),
("open-jarvis/OpenJarvis","Apache-2.0","2026-12-24","personal AI on personal devices","NO: not our domain"),
("citrolabs/ego-lite","MIT","2026-12-24","fastest browser for AI agents","EVALUATE: could speed agent browsing; we have a cloud browser"),
("rohitprasad-code/tredye-noti (Order Block Terminal)","NOASSERTION","2026-12-17","local order-block dashboard","NO for product: non-standard licence; trading research only"),
("1jehuang/jcode","MIT","2026-12-25","Rust multi-agent coding harness","TRIAL/PENDING: prove free-model (OpenRouter) support first"),
("deepseek-ai/deepseek-harness","(reel)","2026-12","DeepSeek agent harness","NEVER RAN A REAL JOB: wired as the builder 2nd model, but OpenRouter free has no DeepSeek today"),
("pbakaus/impeccable","Apache-2.0","2026-12-24","63 rules that flag AI slop","ALREADY USED: our slopcheck gate ports the 63 rules"),
("Fleetbase/fleetbase","AGPL-3.0","2026-12-24","logistics/supply-chain OS","NO: not our domain; AGPL"),
("AienTech/dossier","AGPL-3.0","2026-12-13","self-hosted job-search app","NO: not our domain; AGPL"),
]

# ---- running / built / unfinished tools, one row each with concrete status ----
TOOLS = [
("reel_frames.py (Claude Eyes)","our code (ffmpeg/Tesseract/faster-whisper)","RUNNING","00-hq/tools/reel/reel_frames.py; on demand"),
("YouTube Agent 11 skills","vendored (MIT)","IN PR 306","wired by craft.py; unmerged"),
("SEO/AEO/GEO (seo-geo)","vendored (MIT)","IN PR 306","wired by craft.py; unmerged"),
("marketing-psychology / humanizer","vendored","RUNNING + PR 306","humanizer runs; psychology wired in PR 306"),
("impeccable-63 -> slopcheck","our port (Apache src)","RUNNING","slopcheck gate in quality.yml"),
("pentest-20 -> AgentShield","our gate","RUNNING","AgentShield + ReDoS gate (CI)"),
("15 project docs gate","our gate","RUNNING","test_project_docs.py (CI)"),
("launch-exposure-20 gate","our gate","RUNNING","test_launch20.py (CI)"),
("design-polish-17 gate","our gate","RUNNING","polishcheck/vibecheck (CI)"),
("10-user-breaks checks","our gate","RUNNING","form/eng checks (CI)"),
("Manim + ffmpeg video","MIT","RUNNING","03-kits/explainers/render.sh"),
("craft.py (wire vendored packs)","our code","IN PR 306","Akhil merges"),
("growth-strategy skill","our code","IN PR 306","Akhil merges"),
("shorts.py assembler","our code (ffmpeg)","IN PR 313","Akhil merges"),
("Stirling PDF tools","open source","IN PR 192","own-use; unmerged; not for sale"),
("20 transitions motion kit","our code","MERGED+LIVE","merged 22 Dec 23:01; live 23 Dec deploy"),
("20 micro-interactions (7 of 20)","our code","IN PR 240","7 built, 13 not; PR 240 green, unmerged — Akhil merges"),
("Awesome LLM Apps: 7 ideas","idea list (Apache src)","NOT BUILT","7 ideas written as notes only; none built yet"),
("Company Brain / G-Brain","Apache-2.0 (supermemory)","BEING BUILT","thread C65a"),
("DeepSeek (as builder 2nd model)","MIT + free API","NEVER RAN A REAL JOB","OpenRouter free has no DeepSeek model today; no job built by it in 00-hq/knowledge"),
("Magnitude","open source","SKIP / PENDING","Oracle 1GB too small; free Claude-Code-on-OpenRouter built instead (PR 79); laptop install waits on Sir"),
("icm-architect","open source","NO","overlaps our standards; not adopted"),
("Remotion","company-size-gated","NO","use Manim+ffmpeg (unconditionally free)"),
("ClipsAI","MIT (stale 2024)","NO","needs HF token; reel_frames covers it"),
("whisperX","BSD-2","NO","needs torch/GPU/HF token; reel_frames CPU covers it"),
("yt-dlp","Unlicense","USE","fetch our own videos for shorts.py"),
("antialgorithm","MIT","NO","overlaps humanizer/slopcheck; SVG wobble clashes with white theme"),
("Freefall","n/a","TRIAL","free trial being evaluated for the brain (thread Kvh)"),
("Solo Startup Cheatsheet tools","various","MOSTLY IN USE","n8n, Cloudflare, PostHog in use; Razorpay in place of Stripe; rest noted"),
("50 AI income ideas","idea list","NOTED-IDEAS","aligns with existing streams; not a tool"),
("Trading infographics (VWAP/RVOL, candlesticks, 20 quant mistakes, order-block, multi-timeframe)","trading knowledge","RESEARCH — PARTLY TESTED","gold/ML-brain thread backtested combined strategies (v2.2 demo); these specific checklists not individually A/B'd"),
("DialBridge / bulk marketing","n/a","REFUSED","bulk marketing calls illegal in India"),
]


def _bucket(status):
    s = status.upper()
    if s.startswith("RUNNING") or s.startswith("MERGED") or s.startswith("MOSTLY IN USE"):
        return "running/live"
    if s.startswith("IN PR"):
        return "in an unmerged PR"
    if s.startswith("BEING BUILT"):
        return "being built"
    if s.startswith("USE"):
        return "use it"
    if s.startswith("ALREADY COVERED") or s.startswith("ALREADY USED"):
        return "already covered"
    if s.startswith("TRIAL") or "PENDING" in s or s.startswith("EVALUATE"):
        return "trial / pending"
    if s.startswith("NO") and not s.startswith("NOT BUILT"):
        return "no (with reason)"
    if s.startswith("NOT BUILT") or s.startswith("NEVER RAN"):
        return "not done"
    if s.startswith("REFUSED"):
        return "refused"
    if s.startswith("RESEARCH") or s.startswith("NOTED"):
        return "research / idea note"
    return "other"


def main():
    wb = openpyxl.Workbook()
    hf = Font(bold=True, color="FFFFFF"); fill = PatternFill("solid", fgColor="2E5B9A")
    wrap = Alignment(wrap_text=True, vertical="top")

    # tally every repo + tool row by bucket (so counts add up)
    allrows = [(r[0], r[4]) for r in REPOS] + [(t[0], t[2]) for t in TOOLS]
    buckets = {}
    for _, st in allrows:
        buckets[_bucket(st)] = buckets.get(_bucket(st), 0) + 1

    ws = wb.active; ws.title = "Summary"
    ws.append(["Kalpa Labs — reel + screenshot inventory (v2)", ""])
    ws.append(["Built", "25 Dec 2026 — every file, repo and reel has its own row with a verdict"])
    ws.append(["", ""])
    ws.append(["Uploaded screenshots", len(SHOTS)])
    ws.append(["  reels / lists", sum(1 for s in SHOTS if s[4] in ("reel","list"))])
    ws.append(["  our account / product UI", sum(1 for s in SHOTS if s[4]=="our-ui")])
    ws.append(["  secrets (Sir to delete)", sum(1 for s in SHOTS if s[4]=="secret")])
    ws.append(["  other / error", sum(1 for s in SHOTS if s[4] in ("other","error"))])
    ws.append(["", ""])
    ws.append(["Last-night reels tracked", len(REELS10)])
    ws.append(["Repo + tool rows", len(allrows)])
    for b in ["running/live","in an unmerged PR","being built","use it","already covered","trial / pending","no (with reason)","not done","refused","research / idea note","other"]:
        if buckets.get(b):
            ws.append([f"  {b}", buckets[b]])
    ws.append(["  (sum of buckets)", sum(buckets.values())])
    ws.append(["", ""])
    ws.append(["3 picks to trial on a runner (free model, before/after)", "gstack (review/QA guard) · mattpocock/skills (vendor-select) · claude-code-router (free-model routing). No adoption without a visible gain. Saved to the open-work list."])
    ws.append(["Security", "A few uploads hold credentials/receipts; Sir to delete them. Not copied or named here (this file is in a public repo folder)."])
    ws.append(["Nothing is published", "All drafts/PRs wait for Akhil."])
    ws["A1"].font = Font(bold=True, size=14)
    ws.column_dimensions["A"].width = 46; ws.column_dimensions["B"].width = 78
    for c in ws["B"]:
        c.alignment = wrap

    def sheet(name, cols, rows, widths):
        w = wb.create_sheet(name); w.append(cols)
        for r in rows:
            w.append(list(r))
        for i, wd in enumerate(widths, 1):
            w.column_dimensions[chr(64+i)].width = wd
        for c in w[1]:
            c.font = hf; c.fill = fill
        for row in w.iter_rows(min_row=2):
            for c in row:
                c.alignment = wrap
        w.freeze_panes = "A2"

    sheet("Screenshots", ["file","date","what it shows","tools/repos named","type","verdict"], SHOTS, [12,8,38,34,9,46])
    sheet("Repos", ["repo","licence","last update","what it is","verdict (use / already covered / no)"], REPOS, [40,16,12,36,52])
    sheet("Tools and status", ["tool / item","licence","status","detail"], TOOLS, [42,24,22,60])
    sheet("Last-night reels", ["reel id","what it shows","verdict"], REELS10, [16,52,60])

    wb.save(OUT)
    print("wrote", OUT)
    print("shots", len(SHOTS), "repos", len(REPOS), "tools", len(TOOLS), "reels", len(REELS10))
    print("buckets:", buckets, "sum", sum(buckets.values()))


if __name__ == "__main__":
    main()
