// Stand-in pages for claims.e2e.mjs: one chat per AI site, shaped like that site's markup in Dec 2026 (lib/sites.ts),
// and a 5,000-chat ChatGPT export to time search on a big history.
export const html = (title, body) =>
	`<!doctype html><html><head><title>${title}</title></head><body><main>${body}</main></body></html>`;

// One stand-in chat per site, each with a word found nowhere else, so the vault search can prove it was saved.
export const SITES = [
	{
		id: "chatgpt",
		url: "https://chatgpt.com/c/claim-gpt-1",
		word: "aardvarkgpt",
		page: (w) =>
			html(
				"Reverse a string - ChatGPT",
				`<div data-turn-key="t1"><div data-content-search-unit-key="m1:user"><span class="sr-only">You said:</span>How do I reverse a string ${w}?</div></div>
     <div data-turn-key="t2"><div data-content-search-unit-key="m2:assistant"><div data-assistant-markdown><p>Use slicing:</p><pre><code class="language-python">s[::-1]</code></pre></div></div></div>`,
			),
	},
	{
		id: "claude",
		url: "https://claude.ai/chat/claim-claude-1",
		word: "aardvarkclaude",
		page: (w) =>
			html(
				"Haiku - Claude",
				`<div data-testid="user-message">Write a haiku about ${w}</div><div data-testid="assistant-message"><div data-cds="TurnStatus">Thought for 3s</div><div class="font-claude-response"><p>Leaves fall slowly down</p></div></div>`,
			),
	},
	{
		id: "gemini",
		url: "https://gemini.google.com/app/45bd2711b4130be8",
		word: "aardvarkgemini",
		page: (w) =>
			html(
				"Gemini",
				`<user-query><div class="query-text">Capital of India ${w}?</div></user-query><model-response><message-content><div class="markdown"><p>New Delhi</p></div></message-content></model-response>`,
			),
	},
	{
		id: "deepseek",
		url: "https://chat.deepseek.com/a/chat/s/claim-ds-1",
		word: "aardvarkdeepseek",
		page: (w) =>
			html(
				"SQL totals - DeepSeek",
				`<div class="ds-message"><div>Monthly totals in SQL ${w}</div></div><div class="ds-message"><div class="ds-think-content"><div class="ds-markdown">thinking…</div></div><div class="ds-markdown"><pre><code class="language-sql">SELECT month, SUM(amount) FROM t GROUP BY month;</code></pre></div></div>`,
			),
	},
	{
		id: "grok",
		url: "https://grok.com/c/0f1e2d3c-aaaa-bbbb-cccc-1234567890ab",
		word: "aardvarkgrok",
		page: (w) =>
			html(
				"Weekend plan - Grok",
				`<div data-testid="user-message">Weekend plan for Hyderabad ${w}</div><div data-testid="assistant-message"><div class="response-content-markdown"><p>Visit Golconda Fort.</p></div></div>`,
			),
	},
	{
		id: "perplexity",
		url: "https://www.perplexity.ai/search/claim-pplx-1",
		word: "aardvarkpplx",
		page: (w) =>
			html(
				"UPI vs NEFT | Perplexity",
				`<div class="group/query"><div class="whitespace-pre-line">UPI vs NEFT ${w}</div></div><div id="markdown-content-0"><div class="prose"><p>UPI is instant.</p></div></div>`,
			),
	},
	{
		id: "copilot",
		url: "https://copilot.microsoft.com/chats/claimcopilot1",
		word: "aardvarkcopilot",
		page: (w) =>
			html(
				"Microsoft Copilot: Translate",
				`<div class="group/user-message"><div data-content="user-message">Translate hello ${w}</div></div><div class="group/ai-message"><div data-content="ai-message"><p>Hola</p></div></div>`,
			),
	},
];

// 5,000 chats in ChatGPT's export format (conversations.json), to test search speed on a big history.
export const BIG = 5000;
export const bigExport = () =>
	JSON.stringify(
		Array.from({ length: BIG }, (_, i) => ({
			conversation_id: `bulk-${i}`,
			title: `Bulk chat ${i}`,
			create_time: 1760000000 + i * 600,
			update_time: 1760000000 + i * 600,
			current_node: "a",
			mapping: {
				root: { id: "root", children: ["q"] },
				q: {
					id: "q",
					parent: "root",
					children: ["a"],
					message: {
						author: { role: "user" },
						content: {
							content_type: "text",
							parts: [
								`Question ${i} about budgets, travel, recipes and code number ${i}`,
							],
						},
					},
				},
				a: {
					id: "a",
					parent: "q",
					children: [],
					message: {
						author: { role: "assistant" },
						content: {
							content_type: "text",
							parts: [
								`Answer ${i}: ${i === 4321 ? "the zanzibarquokka plan" : i === 1234 ? "the pomegranatewolf recipe" : "a long reply about planning, cooking and writing tidy code"} `.repeat(
									6,
								),
							],
						},
					},
				},
			},
		})),
	);
