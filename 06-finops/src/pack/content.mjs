// Ledger Peaks audit pack content (paid; served only by /ledger-peaks/api/pack after the signed unlock is checked).
// The buyer's browser fills {{placeholders}} with numbers from their own X-ray; nothing here is sent anywhere else.
// Wording rules (Akhil, 23 Dec 2026 brief): never "compliant" or "certified"; every page carries NOTICE.
// ISO/IEC 42001:2023 ids and short titles: src/frameworks/iso42001-2023.json (from getprobo/probo, MIT, see NOTICE.md).
// NIST AI RMF 1.0 (Jan 2023) subcategory ids; the short titles here are our own words, not NIST's text.
// EU AI Act dates: as amended by the AI Omnibus (FPF timeline, read 23 Dec 2026); re-check before each sale.
import ISO from "../frameworks/iso42001-2023.json" with { type: "json" };

export const VERSION = "2026-12-23";
export const NOTICE = "This pack is evidence and templates for your own review. It is not a certification, an audit opinion, legal advice or a statement that you comply with any law or standard.";
const iso = (id) => { const c = ISO.controls.find((x) => x.id === id); return c ? c.name : id; };

// evidence: which X-ray fact supports the control (the browser writes the sentence); "you" = needs the buyer's own input.
export const CONTROLS = [
  ["NIST AI RMF", "GOVERN 1.1", "Legal and regulatory duties for AI are known and written down", "aiact"],
  ["NIST AI RMF", "GOVERN 1.6", "There is an inventory of the AI systems and models in use", "inventory"],
  ["NIST AI RMF", "GOVERN 2.1", "Roles and owners for AI risk and AI spend are named", "you"],
  ["NIST AI RMF", "MAP 1.1", "Each AI feature's purpose and context are documented", "features"],
  ["NIST AI RMF", "MAP 4.1", "Third-party model providers and their risks are mapped", "providers"],
  ["NIST AI RMF", "MEASURE 2.10", "Privacy risk in AI inputs and logs is examined", "pii"],
  ["NIST AI RMF", "MEASURE 3.1", "Unexpected changes (cost spikes, new models) are tracked", "anomalies"],
  ["NIST AI RMF", "MANAGE 4.1", "Monitoring after deployment is planned and running", "monitoring"],
  ["ISO/IEC 42001", "5.2", iso("5.2"), "policy"],
  ["ISO/IEC 42001", "6.1.2", iso("6.1.2"), "you"],
  ["ISO/IEC 42001", "9.1", iso("9.1"), "anomalies"],
  ["ISO/IEC 42001", "A.2.2", iso("A.2.2"), "policy"],
  ["ISO/IEC 42001", "A.3.2", iso("A.3.2"), "you"],
  ["ISO/IEC 42001", "A.4.2", iso("A.4.2"), "inventory"],
  ["ISO/IEC 42001", "A.4.3", iso("A.4.3"), "pii"],
  ["ISO/IEC 42001", "A.6.2.6", iso("A.6.2.6"), "monitoring"],
  ["ISO/IEC 42001", "A.6.2.8", iso("A.6.2.8"), "logs"],
  ["ISO/IEC 42001", "A.10.3", iso("A.10.3"), "providers"],
].map(([framework, ref, title, evidence]) => ({ framework, ref, title, evidence }));

export const AI_ACT = [
  ["2 Feb 2025", "Prohibited practices and the AI literacy duty apply (the Omnibus softened literacy to supporting it)."],
  ["2 Aug 2025", "Rules for general-purpose AI model providers apply."],
  ["2 Aug 2026", "The Act applies generally, including Article 50 transparency (tell people they are talking to AI; mark AI-made content)."],
  ["2 Dec 2026", "Article 50(2) marking duty for systems already on the market before 2 Aug 2026."],
  ["2 Dec 2027", "High-risk systems listed in Annex III (moved from 2 Aug 2026 by the AI Omnibus)."],
  ["2 Aug 2028", "High-risk systems under Annex I product law (moved from 2 Aug 2027)."],
].map(([date, what]) => ({ date, what }));

const P = (title, paras, list = []) => ({ title, paras, list });

export const POLICIES = [
  P("AI use policy for {{company}}", [
    "Purpose: set how {{company}} uses AI models in its product and work. Owner: {{owner}}. Review: every 6 months or when a new model or provider is added.",
    "Scope: the features and models listed in the inventory below ({{model_count}} models across {{provider_list}} in the period {{period}}).",
  ], ["Only approved providers and models are used in production; the inventory is the approved list.",
    "Customer data sent to a model is limited to what the feature needs; personal data is masked or removed first where possible.",
    "People are told when they are talking to an AI system or seeing AI-made content (EU AI Act Article 50, from 2 Aug 2026).",
    "Every AI feature has a named owner who answers for its cost, quality and incidents."]),
  P("Model change policy", ["A model or provider change in production needs: a cost estimate from the X-ray what-if, a quality check on the feature's own test set, and the owner's sign-off. Routing research (FrugalGPT, RouteLLM; preprints) shows cheaper models can match quality on some requests, so the test set decides, not the price."],
    ["Record old and new model, date, reason and test result in the change log.", "Keep the old model available for 14 days to roll back."]),
  P("Spend budget and alert policy", ["Monthly AI budget: {{budget}}. Current run rate: {{forecast}} projected for {{forecast_month}} ({{forecast_note}}).",
    "Alerts: a daily cost more than 3.5 robust z-scores from the median (the X-ray's rule) or 120% of the daily budget goes to {{owner}} the same day."],
    ["Provider-side limits are set in every provider console (they count tokens or dollars, not your budget).", "Unattributed spend above 20% is a defect: add customer and feature tags (now {{unattributed_customer}} of cost has no customer)."]),
  P("Prompt and personal data handling", ["The X-ray scan found: {{pii_summary}}.",
    "Logs that hold prompts are kept only as long as needed (set a retention period), access is limited to named staff, and exports for analysis drop prompt text."],
    ["Mask emails, phone numbers, card and ID numbers before prompts reach a model or a log where the feature allows.", "Tell users in the privacy notice which AI providers process their data and where."]),
  P("AI incident response", ["An AI incident is a harmful or wrong output that reached a user, a data leak through a prompt or log, or a cost spike above the alert line."],
    ["Contain: switch the feature off or fall back to a safe answer.", "Record: what happened, who was affected, which model and prompt version.", "Fix and review within 5 working days; update this pack's change log."]),
];

export const MONITORING = [
  "Day 1-2: deploy LiteLLM proxy (MIT, self-hosted, free) or Langfuse (MIT core, self-hosted, free) in front of your model calls. Both log tokens and cost per request.",
  "Day 3: tag every call with feature and customer (LiteLLM: request_tags and end_user; Langfuse: name and userId). Goal: unattributed cost under 20% (now {{unattributed_customer}}).",
  "Day 4: set budgets: LiteLLM max_budget per key or team, plus each provider's console limits.",
  "Day 5: alerts: a daily job exports the spend logs and runs this X-ray, or uses LiteLLM's budget alerts to email {{owner}}.",
  "Day 6-30: collect a 30-day baseline before changing budgets (FinOps Foundation, Oct 2026); re-run the X-ray weekly and keep each export as evidence.",
  "Day 30: management review: compare cost per request ({{per_request}} now), anomalies, and the what-ifs; record decisions in the change log.",
];

export function pack() {
  return { version: VERSION, notice: NOTICE, controls: CONTROLS, ai_act: AI_ACT, policies: POLICIES, monitoring: MONITORING,
    sources: ["NIST AI RMF 1.0 (Jan 2023), nist.gov", "ISO/IEC 42001:2023 ids and titles via getprobo/probo (MIT)",
      "EU AI Act timeline after the AI Omnibus (Future of Privacy Forum, read 23 Dec 2026)", "FinOps Foundation, Managing AI Token Costs (Oct 2026)"] };
}
