// The AI chat sites the vault can read. Each is in the manifest's host_permissions; nothing else is.
// Checked 19 Dec 2026 against recently updated open-source exporters (research/site-selectors-2026-12-19.md).
export const HOSTS = [
  "chatgpt.com",
  "chat.openai.com",
  "claude.ai",
  "gemini.google.com",
  "chat.deepseek.com",
  "grok.com",
  "www.perplexity.ai",
  "copilot.microsoft.com",
  "www.copilot.com",
] as const;
