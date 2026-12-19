// Turns a chat message shown on an AI site into Markdown, so the vault keeps headings, lists, links, tables and code.
// Written fresh for Kalpa (no copied code). Runs inside the page (content script) and in tests (happy-dom).

const SKIP = new Set(["SCRIPT", "STYLE", "SVG", "BUTTON", "NOSCRIPT", "TEMPLATE", "IMG", "VIDEO", "AUDIO", "CANVAS", "INPUT", "TEXTAREA", "SELECT"]);
/** Parts of the page that are controls or hidden helper text, never part of the message. */
export const STRIP = [
  ".sr-only", ".cdk-visually-hidden", "[aria-hidden='true']", "[role='toolbar']", "[data-testid='message-actions']",
  "[data-markdown-copy='exclude']", "[data-testid='copy-ai-message-button']", "[data-testid='message-item-reactions']",
].join(",");

/** The language of a code block: its class (language-x / lang-x), a data attribute, or the label in its header. */
export function codeLang(pre: Element): string {
  const code = pre.querySelector("code") ?? pre;
  for (const el of [code, pre]) {
    const cls = (el.getAttribute("class") || "").match(/(?:^|\s)(?:language|lang)-([\w+#.-]+)/);
    if (cls) return cls[1]!.toLowerCase();
    const d = el.getAttribute("data-language") || el.getAttribute("data-lang");
    if (d) return d.toLowerCase();
  }
  // ChatGPT, Grok, Gemini and Copilot show the language as text in the block's header (research/site-selectors)
  const box = pre.closest("code-block, [data-testid='code-block'], .md-code-block, .code-block, [class*='code-block']") ?? pre.parentElement;
  const label = box?.querySelector(".code-block-decoration span, [data-markdown-copy='exclude'] .truncate, .font-mono.text-xs, span.capitalize, .md-code-block-banner span, .code-block__header, [class*='language']");
  const t = (label?.textContent || "").trim().toLowerCase();
  return /^[a-z][\w+#.-]{0,20}$/.test(t) && !/^(copy|code|copied)$/.test(t) ? t : "";
}

function codeText(pre: Element): string {
  // ChatGPT renders code with CodeMirror (.cm-content); every other site uses pre > code
  // (one .cm-line element per line); textContent keeps pre/code text exactly as written
  const lines = pre.querySelectorAll(".cm-content .cm-line");
  const text = lines.length ? Array.from(lines, (l) => l.textContent ?? "").join("\n") : ((pre.querySelector("code") ?? pre).textContent ?? "");
  return text.replace(/\u00a0/g, " ").replace(/\n+$/, "");
}

const inlineText = (s: string) => s.replace(/\u00a0/g, " ").replace(/[ \t\r\n]+/g, " ");

function walk(node: Node, out: string[], ctx: { list: string[]; quote: number }): void {
  if (node.nodeType === 3) { out.push(inlineText(node.nodeValue || "")); return; }
  if (node.nodeType !== 1) return;
  const el = node as Element;
  const tag = el.tagName.toUpperCase();
  if (SKIP.has(tag) || el.matches(STRIP)) return;
  const kids = () => { for (const c of Array.from(el.childNodes)) walk(c, out, ctx); };
  const block = (pre: string, post = "\n\n") => { out.push(`\n\n${pre}`); kids(); out.push(post); };
  switch (tag) {
    case "PRE": {
      const code = codeText(el);
      if (code.trim()) out.push(`\n\n\`\`\`${codeLang(el)}\n${code}\n\`\`\`\n\n`);
      return;
    }
    case "CODE": out.push(`\`${(el.textContent || "").replace(/`/g, "ˋ")}\``); return;
    case "BR": out.push("\n"); return;
    case "HR": out.push("\n\n---\n\n"); return;
    case "H1": case "H2": case "H3": case "H4": case "H5": case "H6": block(`${"#".repeat(Number(tag[1]))} `); return;
    case "P": case "DIV": case "SECTION": case "ARTICLE": case "FIGURE": block(""); return;
    case "STRONG": case "B": out.push("**"); kids(); out.push("**"); return;
    case "EM": case "I": out.push("*"); kids(); out.push("*"); return;
    case "DEL": case "S": out.push("~~"); kids(); out.push("~~"); return;
    case "A": {
      const href = el.getAttribute("href") || "";
      const start = out.length; kids(); const label = out.splice(start).join("").trim();
      out.push(/^https?:\/\//.test(href) && label && label !== href ? `[${label}](${href})` : label || href);
      return;
    }
    case "UL": case "OL": {
      ctx.list.push(tag === "OL" ? "1." : "-");
      out.push("\n"); kids(); out.push("\n");
      ctx.list.pop(); return;
    }
    case "LI": {
      const pad = "  ".repeat(Math.max(0, ctx.list.length - 1));
      const mark = ctx.list.at(-1) ?? "-";
      const start = out.length; kids();
      const body = out.splice(start).join("").trim().replace(/\n{2,}/g, "\n");
      out.push(`\n${pad}${mark} ${body}`); return;
    }
    case "BLOCKQUOTE": {
      const start = out.length; kids();
      const body = out.splice(start).join("").trim();
      out.push(`\n\n${body.split("\n").map((l) => `> ${l}`).join("\n")}\n\n`); return;
    }
    case "TABLE": {
      const rows = Array.from(el.querySelectorAll("tr")).map((tr) => Array.from(tr.querySelectorAll("th,td")).map((c) => inlineText(c.textContent || "").trim().replace(/\|/g, "\\|")));
      if (rows.length) {
        const w = Math.max(...rows.map((r) => r.length));
        const line = (r: string[]) => `| ${Array.from({ length: w }, (_, i) => r[i] ?? "").join(" | ")} |`;
        out.push(`\n\n${line(rows[0]!)}\n| ${Array(w).fill("---").join(" | ")} |\n${rows.slice(1).map(line).join("\n")}\n\n`);
      }
      return;
    }
    default: kids();
  }
}

/** Markdown for one message element. */
export function toMarkdown(el: Element): string {
  const out: string[] = [];
  walk(el, out, { list: [], quote: 0 });
  // tidy spacing outside code blocks only (code keeps its indentation and blank lines)
  return out.join("").split(/(```[^\n]*\n[\s\S]*?\n```)/g)
    .map((part, i) => (i % 2 ? part : part.replace(/[ \t]+\n/g, "\n").replace(/\n[ \t]+(?=\S)(?![-\d])/g, "\n").replace(/\n{3,}/g, "\n\n")))
    .join("")
    .trim();
}
