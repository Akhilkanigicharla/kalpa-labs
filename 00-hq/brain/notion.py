"""The company brain and Akhil's Notion wiki (23 Dec 2026, Akhil: "Use notion and other tools to help company brain").

Reads: the wiki's pages (titles, properties and text), most recently edited first, into a private search file on the
server (notion.sqlite in the brain's state folder, never on GitHub: the wiki is private and the repo is public). Only
pages that changed since the last look are read again, at most `pages_per_step` per step, so the Telegram loop never waits.
Writes: only to one page of its own, "Company brain", under the wiki page: today's plan, the day note and each Yes / Skip
Akhil taps, so he can read them there too. It creates that page once and never touches any other page or row.

Needs NOTION_TOKEN (the wiki's internal integration, already a GitHub secret for notion-sync). Without it, nothing runs.
"""
import re, sqlite3, time

from util import IST, URLISH, http, now_utc, redact

NOTION = "https://api.notion.com/v1"
VERSION = "2022-06-28"
TITLE = "Company brain"
ID = r"[0-9a-f]{8}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{4}-?[0-9a-f]{12}"
TEXT_BLOCKS = ("paragraph", "heading_1", "heading_2", "heading_3", "bulleted_list_item", "numbered_list_item", "to_do",
               "toggle", "quote", "callout", "code")


class NotionError(Exception):
    pass


def bare(i):
    return (i or "").replace("-", "")


def plain(rich):
    return "".join(r.get("plain_text") or (r.get("text") or {}).get("content", "") for r in rich or [])


class Notion:
    def __init__(self, token, cfg, state, call=http, dry=False):
        self.token, self.cfg, self.st, self.call, self.dry = token, cfg, state, call, dry
        self.d = state.d.setdefault("notion", {"seen": {}})

    # ---------- the only door: reads anywhere in the wiki the integration sees, writes only to the brain's own page
    def _check(self, method, path, body):
        if method == "POST" and path == "/search":
            return False
        if method == "GET" and re.fullmatch(rf"/(blocks/{ID}/children(\?[\w=&-]*)?|databases/{ID})", path):
            return False
        page = self.d.get("page")
        if method == "PATCH" and page and re.fullmatch(rf"/blocks/{ID}/children", path) and bare(path.split("/")[2]) == bare(page):
            return True
        if method == "POST" and path == "/pages" and not page:
            parent = bare(((body or {}).get("parent") or {}).get("page_id"))
            title = plain((((body or {}).get("properties") or {}).get("title") or {}).get("title"))
            if parent and parent == bare(self.d.get("parent")) and title == TITLE:
                return True
        raise NotionError(f"Notion {method} {path.split('?')[0]} is not allowed for the brain")

    def req(self, method, path, body=None):
        write = self._check(method, path, body)
        if write and self.dry:
            raise NotionError("dry run: no Notion writes")
        st, out = self.call(method, NOTION + path, {"Authorization": f"Bearer {self.token}", "Notion-Version": VERSION},
                            body=body, timeout=40, tries=2)
        if st != 200:
            raise NotionError(f"Notion HTTP {st} on {path.split('?')[0]}")
        return out

    # ---------- the brain's own page
    def parent(self):
        if not self.d.get("parent"):
            n = self.cfg.get("notion", {})
            self.d["parent"] = n.get("parent_page") or self.req("GET", f"/databases/{n['tasks_db']}")["parent"]["page_id"]
        return self.d["parent"]

    def page(self):
        if self.d.get("page"):
            return self.d["page"]
        parent = self.parent()
        found = self.req("POST", "/search", {"query": TITLE, "filter": {"property": "object", "value": "page"}, "page_size": 20})
        for p in found.get("results", []):
            if bare((p.get("parent") or {}).get("page_id")) == bare(parent) and self.title(p) == TITLE:
                self.d["page"] = p["id"]
                return p["id"]
        made = self.req("POST", "/pages", {"parent": {"page_id": parent},
                                           "properties": {"title": {"title": [{"text": {"content": TITLE}}]}}})
        self.d["page"] = made.get("id")
        return self.d["page"]

    def append(self, heading, text):
        """Adds a dated heading and the text (one paragraph per line, no links or keys) to the brain's page."""
        lines = [URLISH.sub("[link]", redact(x)).strip()[:1900] for x in text.splitlines() if x.strip()][:40]
        when = f"{now_utc().astimezone(IST):%d %b %Y %H:%M} IST"
        kids = [{"object": "block", "type": "heading_3", "heading_3": {"rich_text": [{"text": {"content": f"{heading} · {when}"}}]}}]
        kids += [{"object": "block", "type": "paragraph", "paragraph": {"rich_text": [{"text": {"content": x}}]}} for x in lines]
        if self.dry:  # a dry run reads nothing and writes nothing in Notion
            print(f"[notion append] {heading}: {len(kids)} blocks")
            return len(kids)
        self.req("PATCH", f"/blocks/{self.page()}/children", {"children": kids})
        return len(kids)

    # ---------- reading the wiki into a private search file
    @staticmethod
    def title(p):
        for v in (p.get("properties") or {}).values():
            if v.get("type") == "title":
                return plain(v.get("title")).strip() or "Untitled"
        return "Untitled"

    @staticmethod
    def props(p):
        out = []
        for k, v in (p.get("properties") or {}).items():
            t = v.get("type")
            val = {"rich_text": lambda: plain(v.get("rich_text")), "select": lambda: (v.get("select") or {}).get("name"),
                   "status": lambda: (v.get("status") or {}).get("name"), "number": lambda: v.get("number"),
                   "date": lambda: (v.get("date") or {}).get("start"),
                   "multi_select": lambda: ", ".join(x.get("name", "") for x in v.get("multi_select") or [])}.get(t)
            got = val() if val else None
            if got not in (None, ""):
                out.append(f"{k}: {got}")
        return "; ".join(out)

    def text(self, page_id, limit=100):
        res = self.req("GET", f"/blocks/{page_id}/children?page_size={limit}")
        lines = []
        for b in res.get("results", []):
            t = b.get("type")
            if t in TEXT_BLOCKS:
                s = plain((b.get(t) or {}).get("rich_text"))
                lines.append(("- " if "list" in t or t == "to_do" else "") + s)
        return "\n".join(x for x in lines if x.strip())

    def open_db(self, path):
        db = sqlite3.connect(path)
        db.execute("CREATE VIRTUAL TABLE IF NOT EXISTS kb USING fts5(title, body, src UNINDEXED, kind UNINDEXED, date UNINDEXED, "
                   "tokenize='porter unicode61')")
        db.execute("CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT)")
        return db

    def index_step(self, path, max_pages=None, pause=0.35):
        """Reads up to `pages_per_step` changed pages (newest edits first) into the private search file."""
        n = self.cfg.get("notion", {})
        max_pages = max_pages or n.get("pages_per_step", 25)
        seen, done, cursor, todo = self.d["seen"], 0, None, []
        for _ in range(n.get("search_pages", 3)):  # up to 300 most recently edited pages
            body = {"filter": {"property": "object", "value": "page"}, "page_size": 100,
                    "sort": {"direction": "descending", "timestamp": "last_edited_time"}}
            if cursor:
                body["start_cursor"] = cursor
            res = self.req("POST", "/search", body)
            todo += [p for p in res.get("results", []) if seen.get(p["id"]) != p.get("last_edited_time")
                     and bare(p["id"]) != bare(self.d.get("page")) and not p.get("archived")]
            cursor = res.get("next_cursor")
            if not cursor or len(todo) >= max_pages:
                break
        db = self.open_db(path)
        for p in todo[:max_pages]:
            name = self.title(p)
            try:
                body = "\n".join(x for x in (self.props(p), self.text(p["id"])) if x)
            except NotionError:
                continue
            src = f"Notion: {name[:80]}"
            db.execute("DELETE FROM kb WHERE src = ?", (src,))
            for i in range(0, max(len(body), 1), 1500):
                db.execute("INSERT INTO kb (title, body, src, kind, date) VALUES (?,?,?,?,?)",
                           (name, redact(body[i:i + 1500]), src, "notion", (p.get("last_edited_time") or "")[:10]))
            seen[p["id"]] = p.get("last_edited_time")
            done += 1
            time.sleep(pause)  # Notion allows about 3 requests a second
        db.execute("INSERT OR REPLACE INTO meta VALUES ('built', ?)", (now_utc().strftime("%Y-%m-%dT%H:%M:%SZ"),))
        db.commit()
        db.close()
        return done
