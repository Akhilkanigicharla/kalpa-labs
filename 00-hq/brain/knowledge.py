"""The company brain's knowledge base reader (23 Dec 2026, Akhil: "teach the brain everything we build so far").
Built by kb_build.py; searched here with SQLite FTS5 (standard library)."""
import gzip, math, os, re, sqlite3, sys
from datetime import datetime

from emb import Embedder
from util import IST, now_utc


class Knowledge:
    """The company's knowledge base: one SQLite full-text file built by kb_build.py (every doc, standard, decision, open
    task, price and merged pull request, each with its source and date). The brain downloads a new copy from the
    `brain-kb` branch when the nightly or per-merge build changes it, and searches it with almost no memory."""

    WEIGHT = {"owner": 2.2, "owner-queue": 2.2, "notion": 1.5, "products": 1.6, "money": 1.6, "pr": 1.3, "issue": 1.2, "standard": 1.3, "tasks": 1.2, "doc": 1.0,
              "research": 0.9, "log": 0.8, "agent-draft": 0.45}
    STOP = set("a an and are as at be but by can do does for from has have how i if in is it its me my of on or our so "
               "that the their them then there these this to was we what when where which who why will with you your "
               "about any all also did get got just know more much now please should tell than us want many made make today right "
               "currently current yet still been doing going".split())
    IDS = re.compile(r"\b(?:pr|pull request|pull)\s*#?\s*(\d{1,4})\b|#(\d{1,4})\b", re.I)
    PENDING = re.compile(r"\b(pending|waiting|wait(s)? on|to ?do|my (tasks?|list|jobs?|part|turn)|for me|need(s)? me|"
                         r"what should i|what do i|left for me|on me)\b", re.I)

    MIN_PIECES = 500  # the real base has about 10,000; a much smaller download is a broken build

    def __init__(self, path, extra=()):
        self.path, self.extra = path, list(extra)  # extra: more search files (the private Notion index)

    def ok(self):
        return os.path.exists(self.path) and os.path.getsize(self.path) > 0

    def meta(self):
        if not self.ok():
            return {}
        try:
            with sqlite3.connect(f"file:{self.path}?mode=ro", uri=True) as db:
                return dict(db.execute("SELECT k, v FROM meta").fetchall())
        except sqlite3.Error:
            return {}

    def terms(self, question):
        words = [w for w in re.findall(r"[A-Za-z0-9][A-Za-z0-9.+_-]{1,40}", question.lower()) if w not in self.STOP]
        words = [w.strip(".-_") for w in words if len(w.strip(".-_")) >= 2]
        if self.PENDING.search(question):
            words += ["akhil", "waiting", "needs", "yes", "laptop", "decide"]
        return list(dict.fromkeys(words))[:24]

    def _rows(self, path, terms, kinds):
        q = " OR ".join('"' + t.replace('"', "") + '"' for t in terms)
        rows = []
        with sqlite3.connect(f"file:{path}?mode=ro", uri=True) as db:
            if terms:
                rows = db.execute("SELECT title, body, src, kind, date, bm25(kb, 2.0, 1.0) FROM kb WHERE kb MATCH ? "
                                  "ORDER BY bm25(kb, 2.0, 1.0) LIMIT 80", (q,)).fetchall()
            if kinds:
                marks = ",".join("?" * len(kinds))
                rows += [r + (-5.0,) for r in db.execute(
                    f"SELECT title, body, src, kind, date FROM kb WHERE kind IN ({marks}) LIMIT 40", list(kinds)).fetchall()]
        return rows

    def search(self, question, k=8, kinds=None, follow=3, extra=(), prefer=()):
        """Best pieces for a question, from three searches fused by rank (reciprocal rank fusion, as in hybrid search):
        keywords (BM25, titles count double) in the knowledge base and in the private Notion index, and meaning (the
        piece vectors in emb.py), plus any pull request named by number. Then weighted by kind and freshness, 2 pieces
        per source, and one hop along the docs map from the two best pages. `extra` are added search words (the
        question rewritten), `prefer` kinds of piece to lift (rules for a rules question, products for a price one)."""
        terms = list(dict.fromkeys(self.terms(question) + [t.lower() for t in extra if t and t.lower() not in self.STOP]))[:32]
        if not self.ok() or not (terms or kinds):
            return []
        today, lists = now_utc().astimezone(IST).date(), []
        for path in [self.path] + [p for p in self.extra if os.path.exists(p)]:
            try:
                lists.append(self._order(self._rows(path, terms, kinds), today, kinds))
            except sqlite3.Error as e:
                print(f"knowledge search {os.path.basename(path)}: {e}", file=sys.stderr)
        try:
            lists.append(self._named(question))
            lists.append(self._meaning(question + " " + " ".join(extra)))
        except sqlite3.Error as e:
            print(f"knowledge search: {e}", file=sys.stderr)
        fused = {}
        for rows in lists:
            for rank, row in enumerate(rows[:60]):
                key = (row[2], row[1][:120])
                fused.setdefault(key, [0.0, row])[0] += 1.0 / (60 + rank)
        scored, words = [], set(self.terms(question))
        for score, (title, body, src, kind, date) in fused.values():
            lift = (2.0 if kinds and kind in kinds else 1.0) * (1.6 if kind in prefer else 1.0)
            if words:  # re-rank: a piece that holds more of the question's own words comes first
                low = (title + " " + body).lower()
                lift *= 1 + 0.6 * sum(w in low for w in words) / len(words)
            scored.append((score * math.sqrt(self.WEIGHT.get(kind, 1.0) * self._fresh(date, today)) * lift, title, body, src, kind, date))
        scored.sort(key=lambda x: -x[0])
        out, per = [], {}
        for score, title, body, src, kind, date in scored:
            if per.get(src, 0) >= (8 if kinds and kind in kinds else 2) or any(o["body"] == body for o in out):
                continue
            per[src] = per.get(src, 0) + 1
            out.append({"title": title, "body": body, "src": src, "kind": kind, "date": date})
            if len(out) >= k:
                break
        return out + self.linked(out[:2], terms, set(per), follow) if follow and terms else out

    def pinned(self, src, limit=6):
        """Every piece of one source, in order (company basics, the shop catalogue): given with answers as they are."""
        if not self.ok():
            return []
        with sqlite3.connect(f"file:{self.path}?mode=ro", uri=True) as db:
            rows = db.execute("SELECT title, body, src, kind, date FROM kb WHERE src = ? ORDER BY rowid LIMIT ?", (src, limit)).fetchall()
        return [{"title": r[0], "body": r[1], "src": r[2], "kind": r[3], "date": r[4]} for r in rows]

    @staticmethod
    def _fresh(date, today):
        try:
            age = max(0, (today - datetime.strptime(date[:10], "%Y-%m-%d").date()).days)
        except ValueError:
            age = 365
        return 0.55 + 0.45 * math.exp(-age / 30)

    def _order(self, rows, today, kinds):
        """One file's keyword hits, best first (BM25 x kind weight x freshness), as plain rows."""
        scored = sorted(rows, key=lambda r: r[5] * self.WEIGHT.get(r[3], 1.0) * self._fresh(r[4], today)
                        * (2.0 if kinds and r[3] in kinds else 1.0))
        return [r[:5] for r in scored]

    def _named(self, question):
        """Pull requests named by number ("PR 204", "#214"): their own pieces come first."""
        nums = [a or b for a, b in self.IDS.findall(question)][:4]
        if not nums:
            return []
        with sqlite3.connect(f"file:{self.path}?mode=ro", uri=True) as db:
            return [r for n in nums for r in db.execute(
                "SELECT title, body, src, kind, date FROM kb WHERE src = ? LIMIT 2", (f"PR {int(n)}",)).fetchall()]

    def _meaning(self, text):
        """Pieces closest in meaning (emb.py); empty when this knowledge file has no vectors yet."""
        e = Embedder(self.path)
        try:
            near = e.nearest(text, k=40) if e.ok() else []
        finally:
            e.close()
        if not near:
            return []
        marks = ",".join("?" * len(near))
        with sqlite3.connect(f"file:{self.path}?mode=ro", uri=True) as db:
            got = {r[0]: r[1:] for r in db.execute(f"SELECT rowid, title, body, src, kind, date FROM kb WHERE rowid IN ({marks})",
                                                    [rid for rid, _ in near])}
        return [got[rid] for rid, _ in near if rid in got]

    def linked(self, best, terms, have, n):
        """Docs map (00-hq/tools/docs_map.py, built into the links table): one hop from the best pages."""
        srcs = [h["src"] for h in best if h["kind"] not in ("owner-queue", "pr", "notion")]
        if not srcs or n <= 0:
            return []
        q = " OR ".join('"' + t.replace('"', "") + '"' for t in terms)
        try:
            with sqlite3.connect(f"file:{self.path}?mode=ro", uri=True) as db:
                if not db.execute("SELECT 1 FROM sqlite_master WHERE name = 'links'").fetchone():
                    return []
                marks = ",".join("?" * len(srcs))
                near = [r[0] for r in db.execute(f"SELECT dst FROM links WHERE src IN ({marks}) UNION "
                                                 f"SELECT src FROM links WHERE dst IN ({marks})", srcs + srcs)]
                near = [x for x in dict.fromkeys(near) if x not in have][:30]
                out = []
                for src in near:
                    r = db.execute("SELECT title, body, src, kind, date FROM kb WHERE kb MATCH ? AND src = ? "
                                   "ORDER BY bm25(kb, 2.0, 1.0) LIMIT 1", (q, src)).fetchone()
                    if r:
                        out.append({"title": r[0], "body": r[1], "src": r[2], "kind": r[3], "date": r[4], "via": "link"})
                    if len(out) >= n:
                        break
                return out
        except sqlite3.Error as e:
            print(f"knowledge links: {e}", file=sys.stderr)
            return []

    def install(self, gz_bytes):
        """Check a downloaded copy and swap it in; a bad copy never replaces a good one."""
        tmp = self.path + ".new"
        with open(tmp, "wb") as f:
            f.write(gzip.decompress(gz_bytes))
        try:
            with sqlite3.connect(f"file:{tmp}?mode=ro", uri=True) as db:
                n = db.execute("SELECT count(*) FROM kb").fetchone()[0]
                db.execute("SELECT k FROM meta").fetchall()
        except sqlite3.Error as e:
            os.remove(tmp)
            raise RuntimeError(f"bad knowledge file: {e}")
        if n < self.MIN_PIECES:
            os.remove(tmp)
            raise RuntimeError(f"knowledge file too small ({n} pieces)")
        os.replace(tmp, self.path)
        return n
