"""A622/A625: skills surfaced into an agent's prompt so they load on their own, the way runner.style_rules() surfaces humanizer.

Two sources:
- CRAFT: developer-session skills in .claude/skills (UI guidelines to design roles, security-audit to security, domain-modeling
  to the coder, prompt-master/logo-design/line-art to image/video jobs, video-edit to the video job).
- VENDOR: packs in 00-hq/vendor the agents did not load before (youtube-agent, claude-seo incl. GEO, marketingskills incl. the
  reel-pack copy skills, agent-skills, ecc, kalpa-strategy, and our own kalpa-own checklists). Surfaced by department and task
  kind so every one of the 101 agents uses what fits its job.
A missing skill file just drops out. Free models have small limits, so a job loads only the few packs its (dept, kind) needs,
capped at CAP, and each pack is sent as a short working version of its REAL rules (not just section titles)."""
import os, re

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

CAP = 5           # most skills surfaced into one prompt, so a free model's context stays small
RULE_CAP = 300    # characters of real rules kept per skill (a short working version, not the whole file)

CRAFT = {  # dept -> .claude/skills names (surfaced to every role in that department)
    "design": ["frontend-design", "web-interface-guidelines", "make-interfaces-feel-better", "mobile-native"],
    "security": ["security-audit"],
}
CRAFT_KIND = {  # task kind -> .claude/skills names, whatever the department (the reel-pack build tools)
    "code": ["domain-modeling"],
    "mkt_image": ["prompt-master", "logo-design", "line-art-animation"],
    "mkt_reel": ["prompt-master", "video-edit"],
    "mkt_script": ["prompt-master", "video-edit"],
}

MKT_SEO_KINDS = {"mkt_seo", "mkt_research", "mkt_plan", "mkt_check"}
VENDOR_COPY = [("marketingskills", "marketing-psychology"), ("kalpa-strategy", "growth-strategy"), ("youtube-agent", "yt-viral")]
VENDOR_SEO = [("claude-seo", "seo-geo"), ("claude-seo", "seo-technical"), ("claude-seo", "seo-schema"), ("youtube-agent", "yt-seo")]
VENDOR_CONTENT = [("youtube-agent", "yt-script"), ("youtube-agent", "yt-shorts"), ("youtube-agent", "yt-retention")]
COPY_PACKS = [("marketingskills", "copywriting"), ("marketingskills", "copy-editing")]
WRITING_KINDS = {"copy", "mkt_copy", "mkt_hooks", "mkt_outreach", "long"}
VIDEO_KINDS = {"mkt_reel", "mkt_script"}
# packs whose prices/offers/claims are Akhil's to approve; when one is surfaced, a one-line Kalpa limit is appended
PROPOSAL_PACKS = {"offers", "pricing", "copywriting", "copy-editing", "marketing-psychology", "growth-strategy"}


def _vendor_for(dept, kind):
    """The small set of vendored (pack, skill) pairs that fit this (dept, kind)."""
    v = []
    if dept == "marketing":
        v += VENDOR_SEO if kind in MKT_SEO_KINDS else VENDOR_COPY
    elif dept == "content":
        if kind in VIDEO_KINDS:        # A625 fix: the YouTube packs only reach content VIDEO jobs,
            v += VENDOR_CONTENT        # not the fact-checker, syllabus-checker or translator
        elif kind == "review":
            v += [("ecc", "verification-loop")]
    elif dept == "exec":
        v += [("kalpa-strategy", "growth-strategy")]
    elif dept in ("eng", "quality"):
        if kind == "code":
            v += [("agent-skills", "test-driven-development"), ("agent-skills", "code-review-and-quality"), ("agent-skills", "debugging-and-error-recovery")]
        elif kind == "review":
            v += [("agent-skills", "code-review-and-quality"), ("ecc", "verification-loop")]
    elif dept == "product":
        v += [("ecc", "verification-loop")] if kind == "review" else [("agent-skills", "spec-driven-development"), ("agent-skills", "planning-and-task-breakdown")]
    elif dept == "rnd":
        if kind == "code":
            v += [("agent-skills", "test-driven-development"), ("agent-skills", "code-review-and-quality")]
        v += [("ecc", "eval-harness"), ("ecc", "cost-aware-llm-pipeline")]
    elif dept == "sales":
        v += [("marketingskills", "offers"), ("marketingskills", "pricing"), ("kalpa-strategy", "growth-strategy")]
        if kind in ("mkt_research", "advice"):
            v += [("ecc", "search-first")]
    elif dept == "finance":
        v += [("kalpa-own", "finance-hygiene")]
    elif dept == "legal":
        v += [("kalpa-own", "legal-pages")]
    elif dept == "customer":
        v += [("kalpa-own", "cs-quality")]
    if dept == "security":
        v += [("ecc", "security-scan"), ("ecc", "agent-security-hardening"), ("ecc", "safety-guard")]
    if kind in WRITING_KINDS:
        v += COPY_PACKS
    return v


def _gist(path, cap=RULE_CAP):
    """A short working version of the skill: its real rule lines (not just the section titles), markdown stripped. '' if missing."""
    if not os.path.exists(path):
        return ""
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().splitlines()
    # skip a leading YAML frontmatter block (--- ... ---) whole, so version/license/metadata keys never read as rules
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                lines = lines[i + 1:]
                break
    out, total = [], 0
    for raw in lines:
        s = raw.strip()
        if not s or s.startswith(("#", "---", "|", "```", "![", ">", "<")):
            continue
        if re.match(r"^[A-Za-z][\w .-]{0,24}:\s*\S?\S?\S?$", s) and len(s) < 30:
            continue  # a stray metadata key:value line (version:, license:, origin:), not a rule
        s = re.sub(r"^[-*+]\s+|^\d+[.)]\s+", "", s)                 # drop bullet / number markers
        s = re.sub(r"\(https?://[^)]*\)|https?://\S+", "", s)       # drop links (keep the rule words)
        s = re.sub(r"[*`_#\[\]]", "", s).strip()
        if len(s) < 8:
            continue
        out.append(s)
        total += len(s)
        if total >= cap:
            break
    return " · ".join(out)[:cap + 60]


def skill_gist(name, root=ROOT, cap=RULE_CAP):
    return _gist(os.path.join(root, ".claude/skills", name, "SKILL.md"), cap)


def vendor_gist(pack, skill, root=ROOT, cap=RULE_CAP):
    return _gist(os.path.join(root, "00-hq/vendor", pack, "skills", skill, "SKILL.md"), cap)


def craft_rules(kind, role, root=ROOT):
    """A compact block of the REAL rules of the craft + vendored skills that fit this agent's (dept, kind), or '' when none fit.
    Kind-specific skills come first (so an image job keeps prompt-master/logo over the generic UI set), capped at CAP."""
    dept = role.get("dept") if role else None
    names = []
    if kind in CRAFT_KIND:
        names += CRAFT_KIND[kind]      # A625 fix: kind-specific first, so the cap doesn't drop the image/video tools
    if dept in CRAFT:
        names += CRAFT[dept]
    names = list(dict.fromkeys(names))
    blocks = [f"- {n}: {g}" for n in names if (g := skill_gist(n, root))]
    seen, vblocks, packs = set(), [], set()
    for (pk, sk) in _vendor_for(dept, kind):
        if sk in seen:
            continue
        seen.add(sk)
        if (g := vendor_gist(pk, sk, root)):
            vblocks.append(f"- {sk}: {g}")
            packs.add(sk)
    out = (blocks + vblocks)[:CAP]
    if not out:
        return ""
    block = "CRAFT SKILLS (follow these when you build or check):\n" + "\n".join(out)
    if packs & PROPOSAL_PACKS:  # A625 fix (fault 5): the outside packs' Kalpa limits travel with them
        block += "\n- Kalpa limit: prices, offers, refunds and claims are proposals for Akhil to approve; free tools only; post nothing without his yes."
    return block
