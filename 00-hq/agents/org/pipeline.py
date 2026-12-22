"""A530: every piece of work moves through stage gates, the way banks and product companies ship (Akhil, 22 Dec 2026:
"every work will be moved like real world banks and product based production level components and companies").

Stages (Cooper Stage-Gate, stage-gate.com; ITIL 4 change enablement; RBI Master Direction on IT governance 2023 §9(b), §12(h),
§13, §15, §26; Google SRE book; semver.org):
  G0 idea      RICE score, not a duplicate                         signed by product-gate or rnd-gate
  G1 research  3+ independent sources with links                   content-fact-checker (never the researcher)
  G2 spec      acceptance criteria, risks, legal/privacy, metric    product-gate
  G3 build     change on a branch; builder has no production access (maker)
  G4 review    diff review against the checklist, version bump     eng-code-reviewer (checker)
  G5 qa        tests, phone check, WCAG 2.2 AA, speed budget        qa-regression-gate
  G6 security  dependency + secret scan, 19 holes, pentest list     sec-appsec
  G7 staging   preview deploy, smoke test, rollback rehearsed       eng-release
  G8 approval  demo + evidence bundle                               Sir only ("sir"); code can never sign this gate
  G9 release   tag vX.Y.Z, changelog, monitoring on                 eng-release
Rules: one owner (DRI) per item; the maker never signs its own gate (four eyes); a gate needs evidence; a kill or hold stops the
item; every change is a line in audit.jsonl whose hash covers the line before it, so an edited history is detected (verify()).
Incidents: sev1/sev2 need a blameless postmortem before the item can release again. Each stage has an SLA in hours; overdue()
lists late items for the chief of staff.

  python3 00-hq/agents/org/pipeline.py --report      stage board + overdue + audit check (markdown)
"""
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone, timedelta

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import org  # noqa: E402

STAGES = ["G0 idea", "G1 research", "G2 spec", "G3 build", "G4 review", "G5 qa", "G6 security", "G7 staging", "G8 approval", "G9 release"]
SIGNER = {"G0 idea": {"product-gate", "rnd-gate"}, "G1 research": {"content-fact-checker"}, "G2 spec": {"product-gate"},
          "G3 build": None, "G4 review": {"eng-code-reviewer"}, "G5 qa": {"qa-regression-gate"}, "G6 security": {"sec-appsec"},
          "G7 staging": {"eng-release"}, "G8 approval": {"sir"}, "G9 release": {"eng-release"}}
SLA_HOURS = {"G0 idea": 72, "G1 research": 48, "G2 spec": 48, "G3 build": 120, "G4 review": 24, "G5 qa": 24, "G6 security": 24,
             "G7 staging": 24, "G8 approval": 168, "G9 release": 24}
VERDICTS = {"go", "kill", "hold", "recycle"}
SEMVER = re.compile(r"^v?(\d+)\.(\d+)\.(\d+)(?:-[0-9A-Za-z.-]+)?$")


class GateError(ValueError):
    pass


def now():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


class Pipeline:
    def __init__(self, folder=HERE):
        self.path = os.path.join(folder, "pipeline.json")
        self.audit_path = os.path.join(folder, "audit.jsonl")
        self.data = json.load(open(self.path, encoding="utf-8")) if os.path.exists(self.path) else {"items": {}, "incidents": [], "releases": {}}

    def save(self):
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, ensure_ascii=False, indent=1)
            f.write("\n")

    # ------------------------------------------------------------ audit trail (append-only, hash-chained)
    def _last_hash(self):
        if not os.path.exists(self.audit_path):
            return "0" * 64
        last = ""
        with open(self.audit_path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    last = line
        return json.loads(last)["hash"] if last else "0" * 64

    def log(self, **entry):
        entry = {"at": entry.pop("at", now()), **entry, "prev": self._last_hash()}
        body = json.dumps(entry, sort_keys=True, ensure_ascii=False)
        entry["hash"] = hashlib.sha256(body.encode("utf-8")).hexdigest()
        with open(self.audit_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False, sort_keys=True) + "\n")
        return entry

    def verify(self):
        """True if no audit line was changed, removed or reordered."""
        prev = "0" * 64
        if not os.path.exists(self.audit_path):
            return True
        for line in open(self.audit_path, encoding="utf-8"):
            if not line.strip():
                continue
            e = json.loads(line)
            h = e.pop("hash")
            if e.get("prev") != prev or hashlib.sha256(json.dumps(e, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest() != h:
                return False
            prev = h
        return True

    # ------------------------------------------------------------ items
    def open_item(self, item_id, title, owner, component, actor, rice=None, sources=None, at=None):
        if item_id in self.data["items"]:
            raise GateError(f"{item_id} already exists")
        if owner not in org.roles() and owner != "sir":
            raise GateError(f"unknown owner role {owner}")
        at = at or now()
        self.data["items"][item_id] = {"title": title, "owner": owner, "component": component, "stage": "G0 idea", "state": "open",
                                       "since": at, "rice": rice, "sources": sources or [], "history": []}
        self.log(at=at, item=item_id, action="open", actor=actor, owner=owner, title=title)
        return self.data["items"][item_id]

    def sign(self, item_id, actor, verdict, evidence, version=None, at=None):
        """The signer of the item's current gate gives go/kill/hold/recycle with evidence. go moves it to the next stage."""
        it = self.data["items"].get(item_id)
        if not it:
            raise GateError(f"no item {item_id}")
        if it["state"] != "open":
            raise GateError(f"{item_id} is {it['state']}")
        stage = it["stage"]
        if verdict not in VERDICTS:
            raise GateError(f"verdict must be one of {sorted(VERDICTS)}")
        allowed = SIGNER[stage]
        if allowed is None:
            if actor != it["owner"]:
                raise GateError(f"{stage}: only the owner ({it['owner']}) builds")
        else:
            if actor not in allowed:
                raise GateError(f"{stage}: {actor} cannot sign; needs {' or '.join(sorted(allowed))}")
            if actor == it["owner"]:
                raise GateError(f"{stage}: the maker cannot check its own work (four eyes)")
        if not evidence or not str(evidence).strip():
            raise GateError(f"{stage}: a gate needs evidence")
        if stage == "G1 research" and verdict == "go" and len(set(re.findall(r"https?://\S+", " ".join(map(str, evidence if isinstance(evidence, list) else [evidence]))))) < 3:
            raise GateError("G1 research: needs 3 independent source links")
        if stage == "G9 release" and verdict == "go":
            self._check_release(it, version)
        if verdict == "go" and stage != "G9 release" and self._blocked_by_incident(it["component"]) and STAGES.index(stage) >= STAGES.index("G7 staging"):
            raise GateError(f"{it['component']}: an open sev1/sev2 incident needs its postmortem before release")
        at = at or now()
        it["history"].append({"stage": stage, "by": actor, "verdict": verdict, "at": at})
        if verdict == "go":
            if stage == "G9 release":
                it["state"] = "released"
                self.data["releases"].setdefault(it["component"], []).append({"version": version, "item": item_id, "at": at})
            else:
                it["stage"] = STAGES[STAGES.index(stage) + 1]
            it["since"] = at
        elif verdict == "kill":
            it["state"] = "killed"
        elif verdict == "hold":
            it["state"] = "held"
        elif verdict == "recycle":
            it["stage"] = STAGES[max(0, STAGES.index(stage) - 1)]
            it["since"] = at
        self.log(at=at, item=item_id, action="sign", stage=stage, actor=actor, verdict=verdict,
                 evidence=evidence if isinstance(evidence, str) else " | ".join(map(str, evidence)), version=version)
        return it

    def _check_release(self, it, version):
        m = SEMVER.match(version or "")
        if not m:
            raise GateError("G9 release: needs a version like v1.2.3 (semver.org)")
        past = self.data["releases"].get(it["component"], [])
        if past:
            last = tuple(int(x) for x in SEMVER.match(past[-1]["version"]).groups())
            if tuple(int(x) for x in m.groups()) <= last:
                raise GateError(f"G9 release: {version} is not above {past[-1]['version']}")

    # ------------------------------------------------------------ incidents (Google SRE: severity, blameless postmortem)
    def incident(self, component, sev, title, actor, at=None):
        if sev not in (1, 2, 3, 4):
            raise GateError("sev is 1 (worst) to 4")
        inc = {"id": f"INC{len(self.data['incidents']) + 1:03d}", "component": component, "sev": sev, "title": title,
               "opened": at or now(), "postmortem": None}
        self.data["incidents"].append(inc)
        self.log(at=inc["opened"], action="incident", actor=actor, component=component, sev=sev, title=title, incident=inc["id"])
        return inc

    def postmortem(self, incident_id, actor, link, at=None):
        inc = next((i for i in self.data["incidents"] if i["id"] == incident_id), None)
        if not inc:
            raise GateError(f"no incident {incident_id}")
        if not link:
            raise GateError("a postmortem needs its document")
        inc["postmortem"] = link
        self.log(at=at or now(), action="postmortem", actor=actor, incident=incident_id, link=link)

    def _blocked_by_incident(self, component):
        return any(i["component"] == component and i["sev"] <= 2 and not i["postmortem"] for i in self.data["incidents"])

    # ------------------------------------------------------------ SLA
    def overdue(self, at=None):
        t = datetime.strptime(at, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc) if at else datetime.now(timezone.utc)
        late = []
        for iid, it in self.data["items"].items():
            if it["state"] != "open":
                continue
            since = datetime.strptime(it["since"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
            if t - since > timedelta(hours=SLA_HOURS[it["stage"]]):
                late.append((iid, it["stage"], round((t - since).total_seconds() / 3600)))
        return late

    def report(self):
        lines = ["# Work pipeline (stage gates)", "", "| Stage | Items |", "|---|---|"]
        for s in STAGES:
            ids = [i for i, it in self.data["items"].items() if it["stage"] == s and it["state"] == "open"]
            lines.append(f"| {s} | {', '.join(ids) or '-'} |")
        late = self.overdue()
        lines += ["", "Overdue: " + (", ".join(f"{i} ({s}, {h} h)" for i, s, h in late) or "none"),
                  "Open sev1/sev2 incidents without postmortem: " + (", ".join(i["id"] for i in self.data["incidents"] if i["sev"] <= 2 and not i["postmortem"]) or "none"),
                  "Audit trail intact: " + ("yes" if self.verify() else "NO, the history was changed")]
        return "\n".join(lines) + "\n"


if __name__ == "__main__":
    p = Pipeline()
    print(p.report())
    sys.exit(0 if p.verify() else 1)
