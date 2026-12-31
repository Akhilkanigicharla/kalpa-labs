"""Meaning search for the brain, standard library only (23 Dec 2026, after Akhil: "it says I don't know").

The knowledge base file carries static word vectors from minishlab/potion-retrieval-32M (model2vec, MIT licence),
cut to `dims` numbers each and stored as int8, plus one vector per knowledge piece. A question's vector is the
average of its word-piece vectors (the same WordPiece split as the BERT tokenizer the model uses), so the brain
needs no model, no numpy and no network to search by meaning: "revenue" finds pieces about sales.
kb_build.py writes the tables (`write_tables`) when the model2vec package is installed (in GitHub Actions only)."""
import math, sqlite3, unicodedata
from array import array

MODEL = "minishlab/potion-retrieval-32M"


def basic_split(text):
    """BERT basic tokenizer: lower case, accents off, split on spaces and punctuation."""
    text = unicodedata.normalize("NFD", text.lower())
    out, cur = [], []
    for ch in text:
        if unicodedata.category(ch) == "Mn":
            continue
        if ch.isspace():
            if cur:
                out.append("".join(cur))
                cur = []
        elif unicodedata.category(ch).startswith("P") or ch in "$+<=>^`|~":
            if cur:
                out.append("".join(cur))
                cur = []
            out.append(ch)
        else:
            cur.append(ch)
    if cur:
        out.append("".join(cur))
    return out


def wordpieces(word, has):
    """Greedy longest-match-first WordPiece, as in BERT; [UNK] (None) when a word cannot be split."""
    if len(word) > 100:
        return [None]
    pieces, start = [], 0
    while start < len(word):
        end, found = len(word), None
        while start < end:
            sub = ("##" if start else "") + word[start:end]
            if has(sub):
                found = sub
                break
            end -= 1
        if not found:
            return [None]
        pieces.append(found)
        start = end
    return pieces


def pack(vec):
    m = max((abs(x) for x in vec), default=0.0) or 1.0
    return m / 127.0, array("b", (max(-127, min(127, round(x / m * 127))) for x in vec)).tobytes()


def unpack(scale, blob):
    return [x * scale for x in array("b", blob)]


def norm(vec):
    n = math.sqrt(sum(x * x for x in vec)) or 1.0
    return [x / n for x in vec]


class Embedder:
    """Reads the `tok` (word-piece vectors) and `vec` (piece vectors) tables of one knowledge base file."""

    def __init__(self, path, db=None):
        self.path, self._db, self._seen = path, db, {}

    def db(self):
        if self._db is None:
            self._db = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)
        return self._db

    def close(self):
        if self._db is not None and self.path:
            self._db.close()
            self._db = None

    def ok(self):
        try:
            return bool(self.db().execute("SELECT 1 FROM sqlite_master WHERE name = 'vec'").fetchone())
        except sqlite3.Error:
            return False

    def embed(self, text):
        db, seen = self.db(), self._seen
        get = lambda t: seen[t] if t in seen else seen.setdefault(t, db.execute("SELECT s, v FROM tok WHERE t = ?", (t,)).fetchone())
        total, n = None, 0
        for word in basic_split(text[:4000]):
            for p in wordpieces(word, lambda t: get(t) is not None):
                row = get(p) if p else None
                if not row:
                    continue
                v = unpack(*row)
                total = v if total is None else [a + b for a, b in zip(total, v)]
                n += 1
        return norm([x / n for x in total]) if total else None

    def nearest(self, question, k=30):
        """Rowids of the k pieces closest in meaning to the question, best first, with their cosine."""
        q = self.embed(question)
        if not q:
            return []
        best = []
        qi = [round(x * 1000) for x in q]  # ints: about 3x faster than floats in a pure-Python dot product
        for rowid, s, blob in self.db().execute("SELECT rowid, s, v FROM vec"):
            best.append((s * sum(map(int.__mul__, qi, array("b", blob))) / 1000, rowid))
        best.sort(reverse=True)
        return [(rowid, round(score, 4)) for score, rowid in best[:k]]


def write_tables(db, model, dims, pieces):
    """For kb_build.py: word-piece vectors from the model's own vocabulary, then one vector per (rowid, text)."""
    import numpy as np
    emb = np.asarray(model.embedding, dtype=np.float32)
    mapping = getattr(model, "token_mapping", None)  # newer model2vec: token id -> embedding row
    weights = getattr(model, "weights", None)  # newer model2vec: per-token weights applied at encode time
    db.execute("CREATE TABLE tok (t TEXT PRIMARY KEY, s REAL, v BLOB)")
    db.execute("CREATE TABLE vec (rowid INTEGER PRIMARY KEY, s REAL, v BLOB)")
    for t, i in model.tokenizer.get_vocab().items():
        if t.startswith("[") and t.endswith("]"):
            continue
        row = emb[int(mapping[i]) if mapping is not None else i][:dims]
        if weights is not None:
            row = row * float(weights[i])
        db.execute("INSERT OR REPLACE INTO tok VALUES (?,?,?)", (t, *pack([float(x) for x in row])))
    e, done = Embedder(None, db), 0
    for rowid, text in pieces:
        v = e.embed(text)
        if v:
            db.execute("INSERT INTO vec VALUES (?,?,?)", (rowid, *pack(v)))
            done += 1
    db.execute("INSERT OR REPLACE INTO meta VALUES ('vectors', ?)", (f"{done} pieces, {dims} numbers, {MODEL}",))
    return done, e


def build_vectors(path, dims=256):
    """Adds the meaning-search tables to a built knowledge base file; returns a one-line report with a parity check
    (this module's own sentence vectors against model2vec's encode, cosine on the same `dims` numbers)."""
    import numpy as np
    from model2vec import StaticModel
    model = StaticModel.from_pretrained(MODEL)
    db = sqlite3.connect(path)
    pieces = db.execute("SELECT rowid, title || ' ' || body FROM kb").fetchall()
    done, e = write_tables(db, model, dims, pieces)
    db.commit()
    checks = ["How much money have we made from sales?", "Which gold bot version runs on the demo account?",
              "Tab Lifeboat Pro costs $2.99 a month."]
    cos = []
    for text in checks:
        ref = np.asarray(model.encode([text])[0][:dims], dtype=np.float64)
        ref = ref / (np.linalg.norm(ref) or 1.0)
        mine = np.asarray(e.embed(text) or [0.0] * dims)
        cos.append(round(float(ref @ mine), 3))
    db.execute("VACUUM")
    db.close()
    return f"vectors: {done} of {len(pieces)} pieces, {dims} numbers; parity with model2vec (cosine) {cos}"
