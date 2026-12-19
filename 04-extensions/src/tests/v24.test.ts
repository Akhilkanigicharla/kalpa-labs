// v2.4: the browser bookmarks file export (Netscape format) and its round trip through our own bookmarks import.
import { DOMParser as LinkeDOM } from "linkedom";
import { describe, expect, it } from "vitest";
import { htmlText, toBookmarksHtml } from "../lib/export";
import { prepareImport } from "../lib/html-import";
import { detectAndParse, sessionsOf } from "../lib/importers";
import type { Session } from "../lib/model";

const parse = (t: string) => new LinkeDOM().parseFromString(t, "text/html") as unknown as Document;
const s = (name: string, tabs: Session["windows"][0]["tabs"], groups: Session["windows"][0]["groups"] = []): Session =>
  ({ id: name, name, createdAt: Date.UTC(2026, 11, 17), kind: "manual", windows: [{ tabs, groups }] });

describe("bookmarks file export", () => {
  const work = s("Work <b>&</b> \"plans\"", [
    { url: "https://a.example.org/1", title: "One" },
    { url: "https://b.example.org/2?x=1&y=\"2\"", title: "Two <script>alert(1)</script>", groupKey: "g" },
    { url: "https://c.example.org/3", title: "Three", groupKey: "g" },
    { url: "chrome://settings", title: "Settings" },
    { url: "javascript:alert(1)", title: "bad" },
  ], [{ key: "g", title: "Research", color: "blue", collapsed: false }]);
  const html = toBookmarksHtml([work, s("Empty", [{ url: "about:blank", title: "" }])], Date.UTC(2026, 11, 17));

  it("is a Netscape bookmarks file with a Tab Lifeboat folder", () => {
    expect(html.startsWith("<!DOCTYPE NETSCAPE-Bookmark-file-1>")).toBe(true);
    expect(html).toContain(">Tab Lifeboat</H3>");
    expect(html).toContain('ADD_DATE="1797465600"');
  });
  it("escapes names, titles and addresses; never a live tag or a non-web link", () => {
    expect(html).toContain("Work &lt;b&gt;&amp;&lt;/b&gt; &quot;plans&quot;");
    expect(html).toContain("Two &lt;script&gt;alert(1)&lt;/script&gt;");
    expect(html).toContain('HREF="https://b.example.org/2?x=1&amp;y=&quot;2&quot;"');
    expect(html).not.toMatch(/<script|javascript:|chrome:\/\/|about:blank/);
    expect(html).not.toContain(">Empty</H3>");   // a session with no web page is left out
  });
  it("a tab group becomes a subfolder, in tab order, once", () => {
    expect(html.match(/>Research<\/H3>/g)?.length).toBe(1);
    expect(html.indexOf(">One</A>")).toBeLessThan(html.indexOf(">Research</H3>"));
    expect(html.indexOf("https://c.example.org/3")).toBeGreaterThan(html.indexOf(">Research</H3>"));
  });
  it("imports back into Tab Lifeboat with every web page", () => {
    const p = detectAndParse(prepareImport(html, parse));
    const all = sessionsOf(p).flatMap((x) => x.windows.flatMap((w) => w.tabs.map((t) => t.url)));
    expect(all.sort()).toEqual(["https://a.example.org/1", "https://b.example.org/2?x=1&y=\"2\"", "https://c.example.org/3"]);
  });
  it("htmlText flattens line breaks and escapes quotes", () => {
    expect(htmlText("a\nb 'c'")).toBe("a b &#39;c&#39;");
  });
});
