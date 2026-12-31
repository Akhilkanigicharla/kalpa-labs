// Runs when Netlify verifies a new contact-form entry (the site form, or a callback asked for in the website chat).
// The file name is what subscribes it to the event. Netlify signs event calls, so an outside request does not reach it.
// Rate limit: one line a minute and 40 a day, in _forms/lead-alert.mjs. Tests: 00-hq/site/tests/lead-alert.test.mjs.
import { leadAlert } from "./_forms/lead-alert.mjs";

export default async (req) => {
  const raw = await req.text().catch(() => "");
  if (!raw || raw.length > 16384) return;
  try { await leadAlert(JSON.parse(raw)); } catch { /* malformed webhook */ }
};
