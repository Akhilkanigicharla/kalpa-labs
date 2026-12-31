// One model name for price lookups: the same function runs in the browser (price.js) and in the price feed
// (06-finops/src/feed/normalise.mjs), so a model from a usage export and a model from a price list meet on one key.
// "bedrock/us.anthropic.claude-3-5-sonnet-20240620-v1:0", "anthropic/claude-3.5-sonnet" and "claude-3-5-sonnet@20240620"
// all become "claude-3-5-sonnet-20240620"; base() also drops the date ("claude-3-5-sonnet"). Dated snapshots can have their
// own price (gpt-4o-2024-05-13 costs twice gpt-4o), so lookups try the dated key first.
const VENDOR = /^(?:(?:us|eu|apac|global|jp|au|ca)\.)?(?:anthropic|meta|amazon|mistral|cohere|ai21|deepseek|openai|qwen|writer|google)\./;

export function canon(model) {
  let m = String(model == null ? "" : model).trim().toLowerCase();
  if (!m || m.length > 200) return "";
  m = m.split("/").pop();                      // provider/route prefixes
  m = m.replace(VENDOR, "");                   // Bedrock region + vendor prefixes
  m = m.replace(/@(\d{8})$/, "-$1").replace(/@.*$/, "");   // Vertex "@20240620" is a date; "@001" is not
  m = m.replace(/-v\d+(?::\d+)?$/, "").replace(/:\d+$/, "");   // Bedrock "-v1:0", ":0"
  m = m.replace(/:free$/, "-free").replace(/:(?:beta|extended|thinking|nitro|floor|online)$/, "");   // OpenRouter variants (free ones are their own model)
  m = m.replace(/(\d)\.(\d)/g, "$1-$2");       // "3.5" and "3-5" are the same model
  m = m.replace(/-latest$/, "");
  return m.replace(/[^a-z0-9._-]/g, "");
}

export function base(model) {
  return canon(model).replace(/-(?:\d{8}|\d{4}-\d{2}-\d{2})$/, "");
}

// Providers as the app names them; anything else stays as given (lower case, letters and dashes only).
const ALIAS = { azure: "azure", azure_openai: "azure", azure_ai: "azure", bedrock: "aws", bedrock_converse: "aws", aws: "aws",
  vertex_ai: "google", "vertex_ai-language-models": "google", gemini: "google", google: "google", openai: "openai",
  anthropic: "anthropic", claude: "anthropic", openrouter: "openrouter", mistral: "mistral", groq: "groq", deepseek: "deepseek",
  xai: "x-ai", "x-ai": "x-ai", together_ai: "together", fireworks_ai: "fireworks", cohere: "cohere", perplexity: "perplexity" };

export function provider(p) {
  const k = String(p == null ? "" : p).trim().toLowerCase();
  return ALIAS[k] || k.replace(/[^a-z-]/g, "").slice(0, 30);
}
