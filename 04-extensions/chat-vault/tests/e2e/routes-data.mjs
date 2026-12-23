// Chat pages as each site titles its tab (ChatGPT, Claude, DeepSeek, Grok name the chat; Gemini and Copilot don't).
export const GPT_REAL = "683cda50-6d38-8009-ad96-01bbdadff1c7"; // also a chat in chatgpt-real.json: the import must fill it in
export const VISITS = [
	{
		url: `https://chatgpt.com/c/${GPT_REAL}`,
		title: "Sample Conversation 1 - ChatGPT",
		want: "Sample Conversation 1",
	},
	{
		url: "https://chatgpt.com/c/6a1b2c3d-1111-4222-8333-444455556666",
		title: "Plan a quokka safari - ChatGPT",
		want: "Plan a quokka safari",
	},
	{
		url: "https://claude.ai/chat/0b3f2c1e-aaaa-4bbb-8ccc-0123456789ab",
		title: "Haiku about monsoon - Claude",
		want: "Haiku about monsoon",
	},
	{
		url: "https://gemini.google.com/app/45bd2711b4130be8",
		title: "Gemini",
		want: /^Gemini chat, /,
	},
	{
		url: "https://chat.deepseek.com/a/chat/s/ab12cd34-ef56",
		title: "Fix my SQL joins - DeepSeek",
		want: "Fix my SQL joins",
	},
	{
		url: "https://grok.com/c/0f6e4c3a-1b2c-4d5e-8f90-123456789abc",
		title: "Mars trip budget - Grok",
		want: "Mars trip budget",
	},
	{
		url: "https://www.perplexity.ai/search/how-to-boil-an-egg-Ab3dE9xQRz",
		title: "Perplexity",
		want: "How to boil an egg",
	},
	{
		url: "https://copilot.microsoft.com/chats/AbCdEf12345",
		title: "Microsoft Copilot: Your AI companion",
		want: /^Copilot chat, /,
	},
];
export const NOT_CHATS = [
	"https://chatgpt.com/",
	"https://claude.ai/new",
	"https://gemini.google.com/app",
];
export const page = (title) =>
	`<!doctype html><html><head><title>${title}</title></head><body><main><p>stand-in page</p></main></body></html>`;

/** What a link back to each site must look like after an import. */
export const LINK = {
	chatgpt: /^https:\/\/chatgpt\.com\/c\/[\w-]+$/,
	claude: /^https:\/\/claude\.ai\/chat\/[\w-]+$/,
	deepseek: /^https:\/\/chat\.deepseek\.com\/a\/chat\/s\/[\w-]+$/,
	grok: /^https:\/\/grok\.com\/c\/[\w-]+$/,
	gemini: /^https:\/\/gemini\.google\.com\/app(\/[\w-]+)?$/,
	perplexity: /^https:\/\/www\.perplexity\.ai\/search\/[\w-]+$/,
	copilot: /^https:\/\/copilot\.microsoft\.com\/$/,
};
